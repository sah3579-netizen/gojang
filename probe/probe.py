"""두 번째로 재 보기: 새 읽기 코드(robots.txt 먼저)로 아직 못 읽은 곳의 모양만 본다."""
import collections
import json
import pathlib
import re
import sys
import urllib.error

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import fetch_status as fs  # noqa: E402

out = {}


def get(url):
    ok, rule = fs.look(url)
    if not ok:
        return {"closed": rule}, None
    try:
        final, t = fs._open(url)
        return {"rule": rule, "url": final, "len": len(t)}, t
    except urllib.error.HTTPError as e:
        return {"rule": rule, "code": e.code}, None
    except Exception as e:
        return {"rule": rule, "err": type(e).__name__}, None


def put(k, url, f=lambda t: t[:500]):
    r, t = get(url)
    if t is not None:
        try:
            r["look"] = f(t)
        except Exception as e:
            r["look"] = f"!{type(e).__name__}: {e} | {t[:200]}"
    out.setdefault(k, []).append({"q": url, **r})
    print(k, url, {a: (b if a != "look" else str(b)[:80]) for a, b in r.items()})


words = lambda t: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", t, flags=re.S))).strip()[:1500]
ent = lambda t: [len(re.findall("<entry>", t)), len(re.findall("<item>", t)), t[:300], [m[:160] for m in re.findall(r"<(?:entry|item)>.*?</(?:entry|item)>", t, re.S)[:1]]]


def better(t):
    d = json.loads(t)
    inc = d.get("included") or []
    c = collections.Counter(i["type"] for i in inc)
    short = lambda a: {k: (v[:70] if isinstance(v, str) else v if not isinstance(v, (list, dict)) else str(v)[:160]) for k, v in a.items()}
    return [c, [[i["id"], short(i["attributes"]), str(i.get("relationships"))[:300]] for i in inc if i["type"] == "status_report"][:4], [[i["id"], short(i["attributes"]), str(i.get("relationships"))[:200]] for i in inc if i["type"] == "status_update"][:12]]


def nxt(t):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S)
    return ["next" if m else "no", (m.group(1)[:3000] if m else ""), words(t)]


put("framer", "https://www.framerstatus.com/index.json", better)
put("dooray", "https://status.dooray.com/history/1", nxt)
put("xai", "https://status.x.ai/feed.xml", ent)
for h in ("status.clickup.com", "status.synthesia.io", "status.character.ai", "status.glideapps.com", "status.miro.com", "status.airtable.com", "www.shopifystatus.com", "updates.freshdesk.com", "status.n8n.cloud", "status.flutterflow.io", "status.zendesk.com", "status.dooray.com"):
    for p in ("/history.atom", "/history.rss", "/feed.atom", "/feed.xml", "/rss", "/api/v2/incidents.json"):
        put(h, f"https://{h}{p}", ent if "json" not in p else (lambda t: [len(json.loads(t)["incidents"]), [(i["created_at"][:10], i["name"][:60]) for i in json.loads(t)["incidents"][:3]]]))


def google(t):
    c = collections.Counter()
    for i in json.loads(t):
        if i["begin"] > "2026-09-20":
            for p in i.get("affected_products") or []:
                c[p["title"]] += 1
    return c.most_common(40)


put("google", "https://www.google.com/appsstatus/dashboard/incidents.json", google)
put("adobe", "https://status.adobe.com/", words)
put("adobe", "https://data.status.adobe.com/adobestatus/StatusEvents", lambda t: t[:1500])
put("cafe24", "https://status.cafe24.com/", words)
put("webex", "https://status.webex.com/index.json", lambda t: t[:600])
put("webex", "https://status.webex.com/history.json", lambda t: t[:600])
(ROOT / "probe/second.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
