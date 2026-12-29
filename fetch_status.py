"""서비스가 스스로 공개한 고장 글을 읽어 data/incidents.json에 이어 붙인다.

    python3 fetch_status.py              # 모두
    python3 fetch_status.py notion zoom  # 몇 곳만

읽는 차례: robots.txt를 먼저 본다 → 구독용 피드(/history.atom) → 없으면 공개 JSON(/api/v2/incidents.json).
robots.txt가 막은 주소는 읽지 않는다. 옮겨 가는 주소도 그 집의 robots.txt를 다시 본다.
글 본문은 저장하지 않는다. 남기는 것은 시작과 끝 시각, 제목, 원문 주소뿐이다.
"""
import concurrent.futures as cf
import csv
import datetime as dt
import email.utils
import html
import json
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "data" / "incidents.json"
AGENT = "gojang"
UA = f"{AGENT}/1.0 (+https://github.com/sah3579-netizen/gojang)"
KEEP = 62           # 며칠 치를 남길지: 지난 30일과 그 앞 30일
REST = 6            # 읽은 지 이 시간이 안 된 곳은 다시 읽지 않는다
UTC, KST = dt.timezone.utc, dt.timezone(dt.timedelta(hours=9))
CARE = {"scheduled", "in progress", "verifying", "completed", "예정됨", "진행 중", "확인 중", "완료됨", "완료"}   # 미리 알린 점검
DONE = {"resolved", "해결됨", "해결"}


class Closed(Exception):
    """robots.txt가 막았거나 열리지 않은 주소."""


# ---------- 주소 읽기 ----------
class Robots:
    """robots.txt (RFC 9309). 가장 길게 맞는 규칙이 이기고, 길이가 같으면 Allow가 이긴다.
    파이썬에 든 urllib.robotparser는 'Disallow: /?'를 '/'로 읽어 온 집을 막아 버려서 직접 읽는다."""
    def __init__(self, text):
        groups, names, fresh = {}, [], True
        for line in text.lstrip("\ufeff").splitlines():
            key, _, val = line.split("#", 1)[0].partition(":")
            key, val = key.strip().lower(), val.strip()
            if key == "user-agent":
                names = names if fresh else []
                names.append(val.lower())
                groups.setdefault(val.lower(), [])
                fresh = True
            elif key in ("allow", "disallow"):
                fresh = False
                for n in names:
                    groups[n] += [(val, key == "allow")] if val else []
        self.rules = groups.get(AGENT, groups.get("*", []))

    def look(self, url):
        """(읽어도 되나, 정한 규칙)"""
        p = urllib.parse.urlsplit(url)
        path, best = (p.path or "/") + ("?" + p.query if p.query else ""), (0, True, "")
        for rule, ok in self.rules:
            pat = re.escape(rule).replace(r"\*", ".*")
            pat = pat[:-2] + "$" if pat.endswith(r"\$") else pat
            if re.match(pat, path) and (len(rule), ok) > best[:2]:
                best = (len(rule), ok, rule)
        return best[1], best[2]


_rules = {}


class _Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.endswith("/robots.txt") and not look(newurl)[0]:
            raise Closed("robots.txt가 막은 곳으로 옮겨 감")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/atom+xml, application/json, */*;q=0.5"})
    with urllib.request.build_opener(_Redirect).open(req, timeout=timeout) as r:
        return r.geturl(), r.read(8_000_000).decode("utf-8", "replace")


def look(url):
    p = urllib.parse.urlsplit(url)
    home = f"{p.scheme}://{p.netloc}"
    if home not in _rules:
        try:
            _rules[home] = Robots(_open(home + "/robots.txt")[1])
        except urllib.error.HTTPError as e:          # 없으면 다 읽어도 되고, 못 보여 주면 읽지 않는다
            _rules[home] = Robots("User-agent: *\nDisallow: /" if e.code in (401, 403, 429) or e.code >= 500 else "")
        except (urllib.error.URLError, TimeoutError, OSError):
            _rules[home] = Robots("User-agent: *\nDisallow: /")
    return _rules[home].look(url)


def read(url):
    ok, rule = look(url)
    if not ok:
        raise Closed(f"robots.txt가 막음({rule})")
    return _open(url)


# ---------- 글을 시각으로 ----------
def iso(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(UTC)


def z(t):
    return t.strftime("%Y-%m-%dT%H:%MZ") if t else None


MON = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
STAMP = re.compile(r"<small>\s*([A-Za-z]{3})[a-z]*\s*<var[^>]*>\s*(\d{1,2})\s*</var>,\s*<var[^>]*>\s*(\d{1,2}):(\d{2})\s*</var>[^<]*</small>\s*(?:<br\s*/?>)?\s*<strong>(.*?)</strong>", re.S)


def updates(content, last):
    """피드 본문의 '언제, 어떤 상태' 줄들. 시간대는 맨 위 줄과 피드의 마지막 시각(last)을 견줘 맞춘다."""
    out, year, prev = [], last.year, None
    for mon, day, h, m, state in STAMP.findall(content):
        if mon.lower() not in MON:
            continue
        t = dt.datetime(year, MON[mon.lower()], int(day), int(h), int(m), tzinfo=UTC)
        ref = prev or last + dt.timedelta(days=2)
        if t > ref + dt.timedelta(days=1):          # 해를 넘긴 글: 위에서 아래로 갈수록 옛날이다
            year -= 1
            t = t.replace(year=year)
        out.append([t, html.unescape(re.sub(r"<[^>]+>", "", state)).strip().lower()])
        prev = t
    if out:
        gap = round((last - out[0][0]).total_seconds() / 900) * 900
        if abs(gap) <= 15 * 3600:
            for u in out:
                u[0] += dt.timedelta(seconds=gap)
    return out


def from_atom(text):
    items, blank = [], 0
    for e in re.findall(r"<entry>(.*?)</entry>", text, re.S):
        def tag(n):
            m = re.search(rf"<{n}[^>]*>(.*?)</{n}>", e, re.S)
            return html.unescape(m.group(1)).strip() if m else ""
        link = re.search(r'<link[^>]*href="([^"]+)"', e)
        over = re.search(r'<category term="event:end" label="([^"]+)"', e)
        if over:                                     # 시작과 끝을 따로 적어 주는 피드
            items.append({"id": tag("id").rsplit("/", 1)[-1], "start": iso(tag("published")), "end": iso(over[1]), "title": tag("title"), "url": link[1] if link else "", "skip": False})
            continue
        last = iso(tag("updated") or tag("published"))
        up = updates(tag("content"), last)
        blank += not up
        states = {s for _, s in up}
        care = bool(up) and states & CARE and not states & {"investigating", "identified", "조사 중", "원인 확인됨"} or "THIS IS A SCHEDULED EVENT" in tag("content")
        start = min((t for t, _ in up), default=last)
        ends = [t for t, s in up if s in DONE]
        end = min(ends) if ends else None
        if end is None and dt.datetime.now(UTC) - last > dt.timedelta(days=14):
            end = last                               # '해결' 글 없이 오래된 것은 마지막 글까지로
        items.append({"id": tag("id").rsplit("/", 1)[-1], "start": start, "end": end, "title": tag("title"), "url": html.unescape(link.group(1)) if link else "", "skip": bool(care)})
    if not items or blank > len(items) * .2:
        raise ValueError("글이 없거나 시각이 적힌 모양이 다름")
    return items


def from_json(text, home=""):
    items = []
    for i in json.loads(text)["incidents"]:
        start = iso(i.get("started_at") or i["created_at"])
        end = iso(i["resolved_at"]) if i.get("resolved_at") else None
        if end and end < start:
            start = end
        items.append({"id": str(i["id"]), "start": start, "end": end, "title": i.get("name") or "", "url": i.get("shortlink") or f"{home}/incidents/{i['id']}",
                      "skip": i.get("impact") == "maintenance" or i.get("status") in ("scheduled", "in_progress", "verifying", "completed")})
    return items


def from_google(text, product):
    """구글 워크스페이스 상태판: 제품 이름이 들어 있는 것만."""
    items, every = [], json.loads(text)
    if not any(product == p.get("title") for i in every for p in i.get("affected_products") or []):
        raise Closed(f"상태판에 {product} 이름이 없음")          # 이름이 바뀐 것을 '고장 없음'으로 세지 않는다
    for i in every:
        if product not in [p.get("title") for p in i.get("affected_products") or []]:
            continue
        title = re.sub(r"\s+", " ", re.sub(r"\*\*[^*]+\*\*", "", i.get("external_desc") or "")).strip()
        items.append({"id": str(i["id"]), "start": iso(i["begin"]), "end": iso(i["end"]) if i.get("end") else None, "title": title.split(". ")[0][:110],
                      "url": "https://www.google.com/appsstatus/dashboard/" + (i.get("uri") or ""), "skip": False})
    return items


def from_parts(text, part):
    """여러 서비스를 함께 싣는 피드. 제목이 [part…]로 시작하는 것만. 같은 고장이 부품마다 되풀이되므로 번호로 하나로."""
    items, oldest = {}, None
    for e in re.findall(r"<item>(.*?)</item>", text, re.S):
        tag = lambda n: html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", (re.search(rf"<{n}[^>]*>(.*?)</{n}>", e, re.S) or ["", ""])[1])).strip()
        start = email.utils.parsedate_to_datetime(tag("pubDate")).astimezone(UTC)
        oldest = min(oldest or start, start)
        if not tag("title").startswith("[" + part):
            continue
        done = re.search(r"Resolved:\s*([^<]+)<", tag("description"))
        end = email.utils.parsedate_to_datetime(done[1].strip()).astimezone(UTC) if done else None
        items.setdefault(tag("guid"), {"id": tag("guid"), "start": start, "end": max(start, end) if end else None, "title": tag("title").split("] ", 1)[-1], "url": tag("link"), "skip": "maintenance" in tag("category").lower()})
    return list(items.values()), oldest


def from_slack(text):
    items = []
    for i in json.loads(text):
        notes = [(iso(n["date_created"]), n.get("body") or "") for n in i.get("notes") or []]
        live = [t for t, b in notes if "issue summary" not in b[:60].lower()] or [iso(i["date_updated"])]
        items.append({"id": str(i["id"]), "start": iso(i["date_created"]), "end": max(live) if i.get("status") == "resolved" else None, "title": i.get("title") or "", "url": i.get("url") or "",
                      "skip": i.get("type") != "incident" and i.get("type") != "outage"})
    return items


def from_better(text, home):
    """끝난 때(ends_at)를 비워 두는 곳이 있어서, '해결'이면 마지막 글의 시각을 끝으로 본다."""
    inc = json.loads(text).get("included") or []
    said = {i["id"]: iso(i["attributes"]["published_at"]) for i in inc if i.get("type") == "status_update"}
    items = []
    for i in inc:
        a = i.get("attributes") or {}
        if i.get("type") != "status_report" or not a.get("starts_at"):
            continue
        ups = [said[u["id"]] for u in (((i.get("relationships") or {}).get("status_updates") or {}).get("data") or []) if u["id"] in said]
        end = iso(a["ends_at"]) if a.get("ends_at") else max(ups) if ups and a.get("aggregate_state") == "resolved" else None
        items.append({"id": str(i["id"]), "start": iso(a["starts_at"]), "end": end, "title": a.get("title") or "", "url": home + "/", "skip": a.get("report_type") == "maintenance"})
    return sorted(items, key=lambda i: i["start"], reverse=True)


# ---------- 한 곳 읽기 ----------
def fetch(rec):
    """(어디서 읽었나, 주소, 글 목록, 목록이 끝까지 온 것인지)"""
    home, kind = "https://" + rec["host"], rec["kind"]
    if kind.startswith("google:"):
        url = home + "/appsstatus/dashboard/incidents.json"
        return "공개 JSON", url, from_google(read(url)[1], kind[7:]), True
    if kind.startswith("parts:"):
        url = home + "/feed.xml"
        got, oldest = from_parts(read(url)[1], kind[6:])
        return "구독용 피드", url, got, False, oldest
    if kind == "better":
        url = home + "/index.json"
        got = from_better(read(url)[1], home)
        return "공개 JSON", url, got, True
    if kind == "slack":
        url = home + "/api/v2.0.0/history"
        got = from_slack(read(url)[1])
        return "공개 JSON", url, got, len(got) < 40
    why = []
    for path, how, parse in (("/history.atom", "구독용 피드", from_atom), ("/api/v2/incidents.json", "공개 JSON", from_json), ("/feed.atom", "구독용 피드", from_atom)):
        url = home + path
        try:
            text = read(url)[1]
            if parse is from_atom and "<feed" not in text[:600]:
                raise ValueError("피드가 아님")
            got = parse(text, home) if parse is from_json else parse(text)
            return how, url, got, len(got) < 25
        except Closed as e:
            why.append(f"{path} {e}")
        except urllib.error.HTTPError as e:
            why.append(f"{path} {e.code}")
        except (urllib.error.URLError, TimeoutError, OSError):
            why.append(f"{path} 연결 안 됨")
        except (ValueError, KeyError, TypeError):
            why.append(f"{path} 읽을 수 없는 모양")
    raise Closed(", ".join(why))


def merge(old, new, whole, now, edge=None):
    """지난 기록에 새로 읽은 것을 이어 붙인다. since는 빠짐없이 아는 첫 시각."""
    floor = now - dt.timedelta(days=KEEP)
    keep = {i[0]: i for i in (old or {}).get("items", [])}
    for i in new:
        if i["skip"]:
            keep.pop(i["id"], None)
        else:
            keep[i["id"]] = [i["id"], z(i["start"]), z(i["end"]), i["title"][:120], i["url"]]
    seen = floor if whole else edge or (new[-1]["start"] if new else now)
    if old and old.get("since") and old.get("read") and seen <= iso(old["read"]):
        seen = min(seen, iso(old["since"]))
    items = sorted((i for i in keep.values() if not i[2] or iso(i[2]) >= floor), key=lambda i: i[1], reverse=True)
    return {"since": z(max(seen, floor)), "read": z(now), "items": items}


def main(only):
    now = dt.datetime.now(UTC)
    recs = list(csv.DictReader((ROOT / "data/records.csv").read_text(encoding="utf-8").splitlines()))
    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"records": {}}

    def due(r):
        old = data["records"].get(r["id"])
        return r["id"] in only or not (old and old["ok"] and old["read"] and now - iso(old["read"]) < dt.timedelta(hours=REST))

    def one(r):
        old = data["records"].get(r["id"])
        try:
            how, url, items, whole, *edge = fetch(r)
            if not items:
                raise Closed("목록이 비어 있음")
            newest = max(i["start"] for i in items)
            if now - newest > dt.timedelta(days=300):
                raise Closed(f"마지막 글이 {z(newest)[:10]}, 오래 안 쓰는 목록")
            return r["id"], {**merge(old, items, whole, now, *edge), "ok": True, "how": how, "from": url, "why": "", "list": [len(items), z(max((i["start"] for i in items if not i["skip"]), default=newest))[:10]]}
        except Exception as e:                       # 한 곳이 안 열려도 나머지는 계속
            why = str(e) if isinstance(e, Closed) else type(e).__name__
            return r["id"], {**(old or {"since": None, "read": None, "items": []}), "ok": False, "why": why[:200]}
    todo = [r for r in recs if (not only or r["id"] in only) and due(r)]
    if not todo:
        print(f"읽은 지 {REST}시간이 안 됐어요:", data.get("at"))
        return
    with cf.ThreadPoolExecutor(8) as ex:
        for k, v in ex.map(one, todo):
            data["records"][k] = v
            print(k, "읽음" if v["ok"] else "못 읽음: " + v["why"], len(v["items"]), "건", v["since"])
    data["records"] = {r["id"]: data["records"][r["id"]] for r in recs if r["id"] in data["records"]}
    data["at"] = now.astimezone(KST).strftime("%Y-%m-%d %H:%M")
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    main(set(sys.argv[1:]))
