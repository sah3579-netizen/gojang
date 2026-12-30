"""받아 둔 AI 추천(data/week.json)과 서비스가 공개한 고장 글(data/incidents.json)을 이어 dist/에 사이트를 만든다.

    python3 build.py
    python3 build.py --origin https://아이디.github.io/gojang
"""
import csv
import datetime as dt
import hashlib
import html
import json
import math
import pathlib
import re
import shutil
import sys
import urllib.parse

import month
from read_answers import talks

ROOT = pathlib.Path(__file__).parent
DIST = ROOT / "dist"
GR = "https://www.genrank.com/ko-kr"
REPO = "https://github.com/sah3579-netizen/gojang"
NAME = "나만 안 돼요?"
DAYS, HOURS = 30, 720
LEAST, FULL = 10 * 24, 26 * 24   # 이만큼도 모르면 세지 않는다 / 이만큼은 알아야 다른 서비스와 견준다
SHOW, WAIT, FEW = 8, 3, .08       # 품목마다 기록 있는 것과 없는 것을 몇 개까지, 답의 몇 할부터 보일지
KST = dt.timezone(dt.timedelta(hours=9))
HOLIDAY = {"2026-12-25", "2027-01-01"}
NOUN = {"projects": "프로젝트 관리 도구", "ai-coding": "AI 코딩 도구", "website": "홈페이지 만드는 곳", "ai-video": "영상 도구", "automation": "자동화 도구", "support": "고객 상담 도구", "meeting": "화상회의 앱",
        "앱 만들기": "앱 만드는 곳", "자동화": "자동화 도구", "그래픽": "그래픽 도구", "화면 디자인": "화면 디자인 도구", "문서": "문서 도구", "아바타 영상": "아바타 영상 도구", "할 일 관리": "할 일 관리 도구", "영상 만들기": "영상 만드는 곳", "영상 편집": "영상 편집 도구", "목소리": "목소리 도구"}      # "지금 되는 ○○"
STAY = {"projects", "website", "support", "앱 만들기", "자동화", "화면 디자인", "문서"}      # 내 자료가 그 안에 있어서 잠깐 다른 곳을 여는 것으로는 안 되는 일. 이때는 알림을 먼저 놓고, 다른 곳은 "자주 이러면 옮겨 볼 곳"으로 보여 준다
TIPS = ("새로고침하거나 앱을 껐다 켜 보세요.", "와이파이를 끄고 휴대폰 데이터로 열어 보세요.", "로그아웃했다가 다시 로그인해 보세요.")      # 누르기 전의 첫 글. 누르면 only.js가 까닭에 맞는 것으로 바꾼다
e = html.escape

KINDS = [(k, re.compile(p, re.I)) for k, p in (      # 제목에 먼저 맞는 것 하나. 위에서 아래로
    ("로그인", r"log ?-?in|logging in|sign ?-?in|sign ?-?up|\bauth|\bsso\b|password|로그인|인증"),
    ("결제", r"purchas|billing|payment|checkout|\bcredits?\b|subscription|결제|정산"),
    ("그림과 영상 만들기", r"(video|image)s? (and (video|image) )?generation|avatar|video export"),
    ("통화와 회의", r"calling|(in|out)bound calls?|call (drops|quality)|calls are not|phone|webinar|meeting|\baudio|\bvoice|통화|회의"),
    ("메일과 알림", r"e-?mail|notification|\bsms\b|알림|메일|문자"),
    ("검색", r"search|검색"),
    ("파일", r"\bfiles?\b|\bimages?\b|upload|download|attachment|\bmedia\b|\blfs\b|파일|이미지|업로드"),
    ("자동화와 연동", r"automation|integration|connector|webhook|\bimports?\b|\bsync|trigger|\bzaps?\b|workflow|\bmcp\b|outlook|연동|자동화"),
    ("개발자 기능", r"\bapis?\b|\bsdk\b|deploy|\bbuilds?\b|github actions|with actions|runner|pull request|\bprs?\b|codespace|database|\bgit\b|clones|code scanning"),
    ("AI 답변", r"\bmodels?\b|gpt|codex|claude|fable|mythos|gemini|copilot|grok|composer|\bai\b|\bagents?\b|completion"),
    ("느려짐", r"slow|latenc|delay|degrad|degred|performance|지연|느림"),
    ("급한 점검", r"maintenance|security release|vulnerab"),
    ("접속과 오류", r"outage|unavailab|\bdown\b|unable|load|error|access|connecti|disruption|availab|incident with|services|platform|접속|장애|오류"),
)]


NOTICE = re.compile(r"security release|scheduled maintenance", re.I)      # 고장이 아니라 알림인 글

# ---------- 작은 도구 ----------
def norm(s):
    return re.sub(r"[^0-9a-z가-힣]", "", s.lower())


def md(d):
    return f"{d.month}월 {d.day}일"


def day(s):
    return dt.date.fromisoformat(s)


def when(t):
    return dt.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(KST)


def jo(word, a, b):
    """받침이 있으면 a, 없으면 b."""
    c = word.rstrip(")")[-1]
    if "가" <= c <= "힣":
        return a if (ord(c) - 0xAC00) % 28 else b
    return a if c.lower() in "lmnr136780" else b


def rows_of(name):
    return list(csv.DictReader((ROOT / "data" / name).read_text(encoding="utf-8").splitlines()))


def kind(title):
    return next((k for k, p in KINDS if p.search(title)), "그 밖")


# ---------- 고장 글 → 시간 ----------
class Window:
    """마지막으로 읽은 날의 앞 30일(한국 시각 0시부터 0시까지)."""
    def __init__(self, at):
        self.at = dt.datetime.strptime(at, "%Y-%m-%d %H:%M").replace(tzinfo=KST)
        self.end = self.at.replace(hour=0, minute=0)
        self.start = self.end - dt.timedelta(days=DAYS)
        self.days = [(self.start + dt.timedelta(days=i)).date() for i in range(DAYS)]
        self.off = [d.weekday() > 4 or d.isoformat() in HOLIDAY for d in self.days]
        self.workdays = [i for i, x in enumerate(self.off) if not x]      # 30일 가운데 일하는 날
        self.label = f"{md(self.days[0])}~{md(self.days[-1])}"

    def span(self, a, b):
        """시작과 끝이 걸친 칸 [i, j). 1분이라도 걸치면 한 칸."""
        i = math.floor((a - self.start).total_seconds() / 3600)
        j = max(i + 1, math.ceil((b - self.start).total_seconds() / 3600))
        i, j = max(i, 0), min(j, HOURS)
        return (i, j) if i < j else None

    def work(self, h, s=9, z=18):
        return not self.off[h // 24] and s <= h % 24 < z


def read_record(raw, w):
    """한 상태 페이지의 지난 30일. 아는 날이 너무 적으면 None."""
    if not raw or not raw.get("since"):
        return None
    known = max(0, math.ceil((when(raw["since"]) - w.start).total_seconds() / 3600))
    last = min(HOURS, math.floor((when(raw["read"]) - w.start).total_seconds() / 3600))     # 며칠째 못 읽었으면 그 뒤는 모른다
    if last - known < LEAST or HOURS - last > 72:
        return None
    hits, cells = [], set()
    for _, a, b, title, url in raw["items"]:
        if NOTICE.search(title):
            continue
        s = w.span(when(a), when(b) if b else when(raw["read"]))
        if s:
            hits.append({"a": s[0], "b": s[1], "k": kind(title), "t": title, "u": url, "from": when(a), "to": when(b) if b else None})
            cells |= set(range(*s))
    hits.sort(key=lambda h: h["a"])
    before = None                                    # 그 앞 30일. 빠짐없이 아는 곳만
    if when(raw["since"]) <= w.start - dt.timedelta(days=DAYS - 4):
        z = w.start - dt.timedelta(days=DAYS)
        hour = lambda t: (t - z).total_seconds() / 3600
        before = len({h for _, a, b, t, _ in raw["items"] if not NOTICE.search(t) for h in range(max(0, math.floor(hour(when(a)))), min(HOURS, max(math.floor(hour(when(a))) + 1, math.ceil(hour(when(b) if b else when(raw["read"]))))))})
    big = max(hits, key=lambda h: h["b"] - h["a"], default=None)
    top = big["b"] - big["a"] if big else 0
    rest = len({c for h in hits if h is not big for c in range(h["a"], h["b"])})
    return {"hits": hits, "min": month.minutes(hits, w, when(raw["read"])), "cells": cells, "hours": len(cells), "top": top, "rest": rest, "full": last - known >= FULL, "before": before, "span": round((last - known) / 24), "work": sum(w.work(h) for h in cells), "known": known, "last": last, "how": raw["how"], "from": raw["from"], "read": when(raw["read"]), "ok": raw["ok"], "listed": (raw.get("list") or [0, ""])[0], "newest": (raw.get("list") or [0, ""])[1]}


def ours(s, title):
    """제목이 이 제품을 말하거나, 같은 회사의 다른 제품을 말하지 않으면 이 제품의 글로 친다."""
    return bool(re.search(s["own"], title, re.I)) or not re.search(s["other"], title, re.I)


def job(c, s):
    """한 품목에 다른 일을 하는 것이 섞여 있으면(재피어는 자동화, 글라이드는 앱 만들기) 무슨 일을 하는 곳인지. 대신 쓸 곳은 같은 일을 하는 곳에서만 고른다."""
    return c.get("jobs", {}).get(s["id"], "")


def spare_of(g, i):
    """예비 하나: 같이 고장 난 시간을 아는 곳 먼저, 그 시간이 적은 차례, 같으면 AI가 나란히 많이 적은 차례(아직 모르면 AI 답에 많이 나온 차례)."""
    return min((j for j in range(len(g["u"])) if j != i), key=lambda j: (g["b"][i][j] < 0, g["b"][i][j], -g["t"][i][j], j))


def order(r):
    """많이 불린 차례. 같으면 고장 시간이 짧은 쪽을 먼저 놓아, 합친 시간을 부풀리지 않는다."""
    return -r["n"], r["s"]["rec"]["hours"] if r["s"]["rec"] else HOURS + 1, r["s"]["name"]


def merge(cats, week, services, records, incidents, w):
    """품목마다: AI가 부른 차례로 서비스를 놓고 고장 기록을 잇는다."""
    recs = {r["id"]: r for r in records}
    done = {k: read_record(incidents["records"].get(k), w) for k in recs}
    by = {}
    for s in services:
        s["key"], s["rec"], s["src"] = s["record"], done.get(s["record"]), recs.get(s["record"])
        raw = incidents["records"].get(s["record"])
        if raw and s.get("other"):                    # 한 회사가 여러 제품의 글을 한곳에 올릴 때: 다른 제품 이야기라고 적힌 글은 뺀다
            s["key"], s["rec"] = s["id"], read_record({**raw, "items": [i for i in raw["items"] if ours(s, i[3])]}, w)
        for m in s["match"].split("|"):
            by[norm(m)] = s
    out = []
    for c in cats:
        qs = [q for q in week["categories"].get(c["key"], {"questions": []})["questions"] if q["answers"]]
        found = {}
        for q in qs:
            q["rows"], top = [], {}
            for x in q["names"]:
                s = by.get(norm(x["name"]))
                if s and x["n"] > top.get(s["id"], (0,))[0]:
                    top[s["id"]] = (x["n"], x["slug"], s)
            q["rows"] = sorted(({"s": s, "n": n, "slug": slug} for n, slug, s in top.values() if n >= FEW * q["answers"]), key=order)
            for k, (n, slug, s) in top.items():
                r = found.setdefault(k, {"s": s, "n": 0, "best": 0, "slug": slug})
                r["n"] += n
                if n > r["best"]:
                    r["best"], r["slug"] = n, slug
        ranked = sorted((r for r in found.values() if r["n"] >= FEW * sum(q["answers"] for q in qs)), key=order)
        rows = sorted([r for r in ranked if r["s"]["rec"]][:SHOW] + [r for r in ranked if not r["s"]["rec"]][:WAIT], key=order)
        asked = {x["s"]["id"] for q in qs for x in q["rows"]}
        out.append({**c, "qs": qs, "answers": sum(q["answers"] for q in qs), "rows": rows, "all": [r for r in found.values() if r in rows or r["s"]["id"] in asked]})
    return out


# ---------- 글 ----------
def facts(c):
    """이 품목에서 두 자료를 이어야 보이는 것. [{k: 종류, t: 문장, s: 서비스, w: 얼마나 눈에 띄나}]"""
    rows = c["rows"]
    have = [r for r in rows if r["s"]["rec"] and r["s"]["rec"]["full"]]
    if not have:
        return []
    out, a, t = [], rows[0], have[0]
    R = lambda r: r["s"]["rec"]
    H = lambda r: R(r)["hours"]
    nm = lambda r: r["s"]["name"]
    eun = lambda r: nm(r) + jo(nm(r), "은", "는")
    say = lambda k, r, text, size: out.append({"k": k, "s": nm(r), "t": nice(text), "w": size * r["n"] / c["answers"], "r": r})
    lead = f"AI 답에 가장 많이 나온 {nm(a)}(답 {c['answers']}개 중 {a['n']}개)"
    if a is t:
        say("top", a, f"{lead}{jo(nm(a), '은', '는')} 30일 동안 고장 글이 " + (f"{H(a)}시간 걸려 있었어요." if H(a) else "하나도 없었어요."), H(a))
    else:
        say("top", t, f"{lead}의 고장 기록은 아직 {str(a['s']['rec']['span']) + '일 치뿐이에요' if a['s']['rec'] else '못 붙였어요'}. 30일 치가 있는 것 가운데 가장 많이 나온 {eun(t)} {H(t)}시간이었어요.", 0)
    own = have
    lone = lambda r: H(r) >= 24 and R(r)["top"] / H(r) >= .6    # 글 한 건이 거의 다
    less = sorted((r for r in own if r is not t and H(r) < H(t) and job(c, r["s"]) == job(c, t["s"])), key=lambda r: (H(r), -r["n"])) if t in own else []
    kin = f"같은 일({job(c, t['s'])})을 하는 " if job(c, t["s"]) else ""
    if less:
        zero = [r for r in less if H(r) == 0]
        say("less", t, f"{nm(t)}보다 AI 답에 덜 나왔는데 고장 시간은 더 짧은 {kin}서비스가 {len(less)}개 있어요. " + (
            f"{', '.join(nm(r) for r in zero[:3])}{jo(nm(zero[:3][-1]), '은', '는')} 30일 동안 고장 글이 하나도 없었어요." if zero else f"가장 짧은 것은 {nm(less[0])}({H(less[0])}시간)예요."), H(t))
    elif t in own and len(own) > 2 and H(t) < min(H(r) for r in own if r is not t):
        say("best", t, f"30일 치가 있는 {len(own)}개 가운데 AI 답에 가장 많이 나온 {nm(t)}의 고장 시간이 가장 짧았어요.", 1)
    pick = lambda rs, size: max(rs, key=lambda r: size(r) * r["n"], default=None)
    r = pick([r for r in own if lone(r)], lambda r: R(r)["top"])
    if r:
        say("one", r, f"{eun(r)} {H(r)}시간 가운데 {R(r)['top']}시간이 글 한 건에서 나왔어요. 그 글을 빼면 {R(r)['rest']}시간이에요." if R(r)["rest"] else f"{nm(r)}의 {H(r)}시간은 모두 글 한 건에서 나왔어요.", R(r)["top"])
    r = pick([r for r in have if H(r) >= 10 and R(r)["work"] / H(r) < .16], H)
    if r:
        say("night", r, f"{eun(r)} {H(r)}시간 가운데 우리 평일 낮(9~18시)에 걸린 것이 " + (f"{R(r)['work']}시간뿐이에요." if R(r)["work"] else "하나도 없어요.") + " 나머지는 밤과 쉬는 날이에요.", H(r))
    gap = lambda r: abs(H(r) - R(r)["before"])
    r = pick([r for r in own if R(r)["before"] is not None and gap(r) >= 12 and max(H(r), R(r)["before"]) > 2 * min(H(r), R(r)["before"]) and not lone(r)], gap)
    if r:
        say("moved", r, f"{eun(r)} 그 앞 30일에 {R(r)['before']}시간이었는데 이번에는 {H(r)}시간이에요. {'길어졌어요.' if H(r) > R(r)['before'] else '짧아졌어요.'}", gap(r))
    r = max(own, key=H, default=None)
    if r and r is not t and H(r) >= 12 and r["s"]["name"] not in {o["s"] for o in out if o["k"] == "one"}:
        say("worst", r, f"고장 시간이 가장 긴 것은 {nm(r)}({H(r)}시간)인데, 이것도 AI 답 {r['n']}개에 나왔어요.", H(r))
    return out


def nice(x):
    """줄이 어색하게 갈리지 않게."""
    return re.sub(r"(?<=[A-Za-z0-9])-(?=[A-Za-z0-9])", "-\u2060", re.sub(r"\)(?=[가-힣])", ")\u2060", x))


def read_said(raw, weeks):
    """AI 답에서 찾은 두 가지 말. 서비스마다 '안정적'이라고 한 답의 수와, 그대로 옮겨도 뜻이 통하는 한 문장."""
    out = {"n": 0, "outage": 0, "stable": 0, "q": {}, "by": {}, "talk": {}}
    for w, v in raw.get("weeks", {}).items():
        bad = {(l["q"], l["ai"]) for l in v["lines"] if talks(l["t"])}       # 남겨 둔 문장으로 다시 센다
        for q, x in v["q"].items():
            t = out["q"].setdefault(q, [0, 0, 0])
            for i, n in enumerate((x[0], sum(b[0] == q for b in bad), x[2])):
                t[i] += n
        for l in v["lines"]:
            if talks(l["t"]):
                for i in l["ids"]:
                    out["talk"].setdefault(i, set()).add((l["q"], w, l["ai"]))
            if l["k"] == "stable" and len(l["ids"]) == 1 and re.search("안정적|안정성|안정된", l["t"]):
                b = out["by"].setdefault(l["ids"][0], {"answers": set(), "lines": []})
                b["answers"].add((l["q"], w, l["ai"]))
                if 14 <= len(l["t"]) <= 64 and not re.search(r"[|$→➔👉]|\d{3}", l["t"]):
                    b["lines"].append(l)
    out["n"], out["outage"], out["stable"] = (sum(t[i] for t in out["q"].values()) for i in range(3))
    for b in out["by"].values():
        b["lines"].sort(key=lambda l: (l["w"], -len(l["t"])), reverse=True)
    return out


def overall(data):
    """품목을 다 합쳐서: 많이 부른 절반과 덜 부른 절반의 고장 시간 가운데값."""
    best = {}
    for c in data:
        for r in c["rows"]:
            if r["s"]["rec"] and r["s"]["rec"]["full"]:
                share = r["n"] / c["answers"]
                k = r["s"]["key"]
                if share > best.get(k, (0,))[0]:
                    best[k] = (share, r["s"]["rec"]["hours"], r["s"], c)
    pts = sorted(best.values(), key=lambda x: -x[0])
    if len(pts) < 10:
        return None
    mid = lambda v: sorted(v)[len(v) // 2] if len(v) % 2 else sum(sorted(v)[len(v) // 2 - 1:len(v) // 2 + 1]) / 2
    h = len(pts) // 2
    up, down = mid([p[1] for p in pts[:h]]), mid([p[1] for p in pts[-h:]])
    num = lambda v: f"{v:.0f}" if v == int(v) else f"{v:.1f}"
    head = pts[:h]
    far, near = max(head, key=lambda p: p[1]), min(head, key=lambda p: (p[1], -p[0]))
    end = "많이 나온다고 덜 고장 나는 것은 아니었어요." if up > down else "많이 나온 쪽이 조금 더 짧았어요." if up < down else "둘이 같았어요."
    more = f" 하지만 많이 나온 절반 안에서도 {near[2]['name']} {near[1]}시간부터 {far[2]['name']} {far[1]}시간까지 갈려요." if far[1] - near[1] >= 24 else ""
    return {"pts": pts, "text": f"기록이 있는 {len(pts)}개를 AI 답에 많이 나온 절반과 덜 나온 절반으로 나누면, 고장 시간의 가운데값은 {num(up)}시간과 {num(down)}시간이에요. {end}{more}"}


def range_text(h, w):
    a, b = h["from"], h["to"]
    if not b:
        return f"{md(a)} {a.hour}시부터 아직"
    same = a.date() == b.date()
    return f"{md(a)} {a.hour}:{a.minute:02d}~" + ("" if same else md(b) + " ") + f"{b.hour}:{b.minute:02d}"


def beside(c, r):
    """많이 불린 것과 고장 시간을 나란히 본 한 줄. 둘 가운데 하나라도 없으면 나올 수 없는 문장."""
    H = r["s"]["rec"]["hours"]
    if not r["s"]["rec"]["full"]:
        return ""
    others = [x for x in c["rows"] if x["s"]["rec"] and x["s"]["rec"]["full"] and x["s"]["key"] != r["s"]["key"]]
    under = [x for x in others if x["n"] < r["n"] and x["s"]["rec"]["hours"] < H]
    if under:
        return f"AI 답에 이보다 덜 나온 {c['name']} 서비스 가운데 {len(under)}개는 고장 시간이 더 짧았어요."
    over = [x for x in others if x["n"] > r["n"] and x["s"]["rec"]["hours"] > H]
    if over:
        return f"AI 답에 이보다 많이 나온 서비스 {len(over)}개보다 고장 시간이 짧았어요."
    return ""


# ---------- 조각 ----------
X0, Y0, DX, DY = 26, 4, 10, 8


def live(src):
    """브라우저가 상태 페이지에 지금을 바로 물을 수 있는 길. 다른 사이트에서 읽는 것을 막아 둔 곳은 비운다."""
    kind = src["kind"]
    return "" if src["id"] in ("cursor", "glide") else "google:" + kind.split(":")[1] if kind.startswith("google") else {"slack": "slack", "better": "better"}.get(kind, "page")


def ro(w):
    """'제미나이로', '슬랙으로', '리니어로'"""
    k = ord(w[-1]) - 0xAC00
    return "으로" if 0 <= k < 11172 and k % 28 not in (0, 8) else "로"


def ticks(n, total):
    if not total:
        return ""
    k = min(total, 24)
    on = round(n / total * k)
    return '<span class="ticks" aria-hidden="true">' + "".join(f'<i{" class=on" if i < on else ""}></i>' for i in range(k)) + "</span>"


def scatter(pts, link):
    """점 하나가 서비스 하나. 가로는 AI가 부른 비율, 세로는 30일 고장 시간(위로 갈수록 촘촘한 눈금)."""
    W, H, L, B = 350, 312, 30, 42
    top = max(100, max(p[1] for p in pts))
    X = lambda v: L + v * (W - L - 8)
    Y = lambda h: H - B - math.sqrt(h / top) * (H - B - 12)
    out = "".join(f'<path class="ax" d="M{L} {Y(t):.1f}H{W}"/><text x="{L - 5}" y="{Y(t) + 4:.1f}" text-anchor="end">{t}</text>' for t in (0, 10, 50, 100, 200, 400) if t <= top)
    out += "".join(f'<text x="{X(v):.0f}" y="{H - 6}" text-anchor="{a}">{t}</text>' for v, t, a in ((0, "0%", "start"), (.5, "답의 절반", "middle"), (1, "100%", "end")))
    boxes = [(0, H - 18, W, H)] + [(X(p[0]) - 5, Y(p[1]) - 5, X(p[0]) + 5, Y(p[1]) + 5) for p in pts]
    clash = lambda b: any(b[0] < o[2] and b[2] > o[0] and b[1] < o[3] and b[3] > o[1] for o in boxes) or b[2] > W or b[0] < L
    for share, h, s, c in sorted(pts, key=lambda p: -(p[0] + math.sqrt(p[1] / top))):
        x, y, wd = X(share), Y(h), len(s["name"].replace(" ", "")) * 11 + 4
        dot = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4"/>'
        for dx, dy, anchor in ((7, 4, "start"), (-7, 4, "end"), (0, -8, "middle"), (0, 16, "middle")):
            x0 = x + dx - (0 if anchor == "start" else wd if anchor == "end" else wd / 2)
            b = (x0, y + dy - 10, x0 + wd, y + dy + 2)
            if not clash(b):
                boxes.append(b)
                dot += f'<text class="nm" x="{x + dx:.1f}" y="{y + dy:.1f}" text-anchor="{anchor}">{e(s["name"])}</text>'
                break
        out += f'<a href="{link(s)}" aria-label="{e(s["name"])}, AI 답의 {share * 100:.0f}%, 고장 {h}시간">{dot}<title>{e(s["name"])}: AI 답의 {share * 100:.0f}%, 고장 {h}시간</title></a>'
    return f'<svg class="scatter" viewBox="0 0 {W} {H}" role="group" aria-label="서비스마다 AI 답에 나온 비율과 고장 시간">{out}</svg>'


def grid(w, cells=(), known=0, last=HOURS):
    """점 하나가 한 시간. 가로는 날짜, 세로는 0시부터 23시. 켜진 점과 모르는 날까지 처음 받은 글에 들어 있다."""
    t = "".join(f'<text x="21" y="{Y0 + h * DY + 9}" text-anchor="end">{h}시</text>' for h in (0, 9, 18))
    t += "".join(f'<text x="{X0 + i * DX + (0 if i == 0 else 300 if i == 29 else 150) - (0 if i == 0 else i * DX)}" y="{Y0 + 24 * DY + 14}" text-anchor="{a}">{w.days[i].month}/{w.days[i].day}</text>' for i, a in ((0, "start"), (15, "middle"), (29, "end")))
    lit = "".join(f"M{X0 + h // 24 * DX + DX // 2} {Y0 + h % 24 * DY + DY // 2}h0" for h in sorted(cells))
    left, right = math.ceil(known / 24) * DX, math.ceil((HOURS - last) / 24) * DX
    return (f'<svg class="grid" id="grid" viewBox="0 0 330 214" role="img" aria-label="지난 30일의 720시간을 점으로 깐 그림. 가로는 날짜, 세로는 0시부터 24시. 고장 글이 걸려 있던 {len(cells)}시간이 빨간 점">'
            f'<defs><pattern id="b" x="{X0}" y="{Y0}" width="{DX}" height="{DY}" patternUnits="userSpaceOnUse"><circle cx="5" cy="4" r="1.35"/></pattern></defs>'
            f'<rect class="band" x="{X0}" y="{Y0 + 9 * DY}" width="300" height="{9 * DY}"/><rect class="base" x="{X0}" y="{Y0}" width="300" height="{24 * DY}" fill="url(#b)"/>'
            f'<path id="off"/><path id="lit" d="{lit}"/><rect class="unk" x="{X0}" y="{Y0}" width="{left}" height="{24 * DY}"/><rect class="unk" x="{X0 + 300 - right}" y="{Y0}" width="{right}" height="{24 * DY}"/><circle id="sel" r="0"/>{t}</svg>')


def strip(rec, label):
    """같은 720시간을 가로로 길게. 한 칸 너비가 6시간."""
    k = math.ceil(rec["known"] / 6)
    d = "".join(f"M{h // 6}.5 {h % 6}.5h0" for h in sorted(rec["cells"]) if h // 6 >= k)
    return f'<svg class="strip" viewBox="0 0 120 6" role="img" aria-label="{e(label)}"><rect x="{k}" width="{math.ceil(rec["last"] / 6) - k}" height="6" fill="url(#s)"/><path d="{d}"/></svg>'


def lanes(a, b, label=""):
    """두 곳의 30일을 두 줄로 포갠 띠. 위가 쓰는 것, 아래가 예비. 빨간 곳이 고장 글이 걸려 있던 시간이라, 위아래가 겹치지 않으면 둘 가운데 하나는 늘 괜찮았다는 뜻이다."""
    run = lambda r: "".join(f"M{h['a']} 0h{h['b'] - h['a']}v7h-{h['b'] - h['a']}z" for h in r["hits"])
    bed = lambda r, y: f'<rect x="{r["known"]}" y="{y}" width="{r["last"] - r["known"]}" height="7"/>'      # 기록을 모르는 날은 비워 둔다
    say = f' role="img" aria-label="{e(label)}"' if label else ' aria-hidden="true"'
    return f'<svg class="lanes" viewBox="0 0 {HOURS} 15" preserveAspectRatio="none"{say}>{bed(a, 0)}{bed(b, 8)}<path d="{run(a)}"/><path transform="translate(0 8)" d="{run(b)}"/></svg>'


# 이 기기에서 그 서비스까지의 길. 어디가 끊겼는지 빨갛게 보인다. 글자는 static/only.js가 넣는다
ROAD = '<span class="ph"><svg viewBox="0 0 30 48"><rect x="2" y="2" width="26" height="44" rx="5"/><path d="M11 39h8"/></svg><i>!</i></span><span class="ln"><b></b><u></u><i></i><em></em></span><span class="sv"><b></b> <i></i></span>'


# 질문이 적힌 채로 열 수 있는 곳(12월 29일에 하나씩 열어 확인). 나머지는 복사해 준다
CARRY = {"chatgpt": "https://chatgpt.com/?prompt=", "claude": "https://claude.ai/new?q=", "perplexity": "https://www.perplexity.ai/search?q="}
CASES = [("down", "인터넷은 멀쩡해요", "고장", "아니요, 다 안 돼요.", "지금 되는 곳을 열어요"), ("net", "여기서 막혔어요", "정상", "네, 나만 안 돼요.", "인터넷을 바꿔 봐요"), ("app", "인터넷은 멀쩡해요", "정상", "네, 나만 안 돼요.", "앱을 다시 켜 봐요")]


def shared(a, b):
    """두 기록이 함께 있는 시간의 수. 한쪽이라도 모르는 때는 견주지 않는다."""
    return max(0, min(a["last"], b["last"]) - max(a["known"], b["known"]))


def always(a, b, both):
    """둘을 함께 두면 하나는 괜찮았던 시간. static/spare.js와 같은 글."""
    n, H = a["name"], shared(a["rec"], b["rec"])
    return (f"지난 30일 {H}시간 " if H == HOURS else f"기록이 있는 {H}시간 ") + ("내내" if not both else f"가운데 {H - both}시간은") + f' {n}{jo(n, "과", "와")} {b["name"]} 가운데 하나는 고장 글이 없었어요.'


DEFS = '<svg width="0" height="0" aria-hidden="true" style="position:absolute"><defs><pattern id="s" width="1" height="1" patternUnits="userSpaceOnUse"><circle cx=".5" cy=".5" r=".19" fill="#aab2ba"/></pattern></defs></svg>'


# 화면 규칙은 첫 글에도 둔다. 나머지는 static/style.css
RULES = ("<style>/* 흰 바탕에 먹, 빨강은 고장에만. 그라데이션, 그림자, 이모지 없음 */:root{--ink:#14171a;--sub:#525b64;--line:#d9dde1;--red:#d92b1a}"
         "body{margin:0;background:#fff;color:var(--ink);font:400 17px/1.6 G,sans-serif;word-break:keep-all}main{width:min(390px,100%);margin:0 auto;padding:0 20px}"
         "h1{font-size:40px;line-height:1.14;font-weight:800}h1 b{color:var(--red)}.go{min-height:54px;background:var(--ink);color:#fff}</style>")


def head(title, desc, path, og, origin, base=""):
    url = origin + path
    return (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{e(title)}</title><meta name=\"description\" content=\"{e(desc)}\"><link rel=\"canonical\" href=\"{e(url)}\">"
            f'<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">'
            f'<meta property="og:url" content="{e(url)}"><meta property="og:image" content="{e(origin)}/og/{og}.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#ffffff">'
            f'<link rel="icon" href="{base}/icon-192.png"><link rel="apple-touch-icon" href="{base}/icon-192.png"><link rel="manifest" href="{base}/manifest.webmanifest">{RULES}')


class Site:
    def __init__(self, week, data, w, origin, base, said=None, pairs=None):
        self.beside = (pairs or {}).get("categories", {})      # AI가 같은 답에 나란히 적은 이름들 (fetch_pairs.py)
        self.week, self.data, self.w, self.origin, self.base = week, data, w, origin.rstrip("/"), base.rstrip("/")
        self.said = said or read_said({}, [])
        self.pages = []
        self.all = overall(data)
        self.services = {}          # 서비스마다 가장 많이 불린 품목 하나를 집으로
        for c in data:
            for r in c["all"]:
                k = r["s"]["id"]
                if r["s"]["rec"] and (k not in self.services or r["n"] / c["answers"] > self.services[k][1]["n"] / self.services[k][0]["answers"]):
                    self.services[k] = (c, r)

    def u(self, p):
        return self.base + p

    def file(self, name):
        """화면 파일의 주소. 내용이 바뀌면 주소도 바뀌어, 옛 파일과 새 쪽이 섞이지 않는다."""
        return self.u(f"/static/{name}?v={hashlib.sha1((ROOT / 'static' / name).read_bytes()).hexdigest()[:8]}")

    def link(self, s):
        return self.u(f'/s/{s["id"]}/')

    def period(self):
        return f"{md(day(self.week['from']))}~{md(day(self.week['to']))} 네 주" if self.week.get("from") else ""

    def weeks(self):
        a, b = day(self.week["from"]), day(self.week["to"])
        return f"{a.month}/{a.day}~{b.month}/{b.day} 네 주"

    def sources(self):
        """품목마다 AI가 부른 횟수가 나온 GenRank.com 쪽."""
        return '<p class="src">AI 답에 나온 횟수의 출처: GenRank.com의 ' + ", ".join(f'<a href="{GR}/c/{c["genrank"][0]}" rel="noopener">{e(c["name"])}</a>' for c in self.data) + f'. {self.period()}</p>'

    def praised(self, c, s):
        """이 품목의 답 가운데 이 서비스를 콕 집어 '안정적'이라고 한 답의 수."""
        asked = {q["slug"] for q in c["qs"]}
        return sum(a[0] in asked for a in self.said["by"].get(s["id"], {"answers": ()})["answers"])

    def covers(self, s):
        return s["src"]["covers"] + (f" 가운데 {s['name']} 글과 어느 제품인지 안 적은 글" if s.get("other") else "")

    def gr(self, r, text="GenRank"):
        return f'<a class="gr" href="{GR}/e/{urllib.parse.quote(r["slug"])}" rel="noopener" aria-label="{e(r["s"]["name"])}, GenRank.com에서 AI 답 보기">{text}</a>'

    def src(self, c):
        q = "".join(f'<li><a href="{self.u("/q/" + x["slug"] + "/")}">{e(x["text"])}</a> <a class="gr" href="{GR}/q/{urllib.parse.quote(x["slug"])}" rel="noopener" aria-label="{e(x["text"])}, GenRank.com에서 답 원문 보기">답 {x["answers"]}개</a></li>' for x in c["qs"])
        g = ", ".join(f'<a href="{GR}/c/{k}" rel="noopener">GenRank.com{"" if i == 0 else " " + str(i + 1)}</a>' for i, k in enumerate(c["genrank"]))
        return f'<section><h2>AI에게 물은 말</h2><ul class="asks">{q}</ul><p class="src">AI 여섯 곳, {self.period()}, 답 {c["answers"]}개. 출처: {g}</p></section>'

    def page(self, path, title, desc, body, og="home", data=None, cls=""):
        cal = "month" in (data or {})
        nav = f'<header class="top"><a class="logo" href="{self.u("/")}">{NAME}</a> <nav><a href="{self.u("/now/")}">모두 보기</a> <a href="{self.u("/mine/")}">내 것만</a> <a href="{self.u("/facts/")}">발견</a> <a href="{self.u("/how/")}">세는 법</a></nav></header>'
        foot = (f'<footer><p>고장 기록은 회사가 자기 상태 페이지에 스스로 올린 글이에요. 한 기능만 고장 난 것도 들어 있고, 솔직하게 자주 올리는 곳이 많아 보일 수 있어요. 품질 순위가 아니에요. 광고와 제휴 링크는 없어요.</p>'
                f'<p>추천 이름과 횟수 출처: <a href="{GR}" rel="noopener">GenRank.com</a>, {self.period()}. 고장 기록은 각 회사의 상태 페이지, {self.w.label}. 매일 아침 저절로 다시 읽어요(마지막 {md(self.w.at)}).</p>'
                f'<p>숫자가 다르면 <a href="{REPO}/issues/new?title={urllib.parse.quote("숫자 고쳐 주세요: ")}" rel="noopener">알려 주세요</a>. 다시 보고 고친 날을 적을게요. <a href="{self.u("/how/")}" style="white-space:nowrap">세는 법</a></p></footer>')
        blob = f'<script type="application/json" id="d">{json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}</script>' if data else ""
        # 그림은 맨 뒤에 둔다. 글만 읽는 사람과 검색엔진이 제목과 숫자부터 만나게
        doc = (head(title, desc, path, og, self.origin, self.base) + f'<link rel="stylesheet" href="{self.file("style.css")}"></head>'
               f'<body class="{cls}" data-at="{self.w.at.isoformat()}">{nav}<main>{body}</main>{foot}{DEFS}{blob}<script src="{self.file("only.js")}" defer></script><script src="{self.file("app.js")}" defer></script>{f'<script src="{self.file("now.js")}" defer></script>' if (data or {}).get("now") else ""}{"".join(f'<script src="{self.file(x)}" defer></script>' for x in ("spare.js", "month.js")) if cal else ""}</body></html>')
        f = DIST / path.strip("/") / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(doc, encoding="utf-8")
        self.pages.append(path)

    def raw(self, s):
        """고장 기록 하나를 화면이 읽을 모양으로."""
        rec = s["rec"]
        return {"k": rec["known"], "z": rec["last"], "m": list(rec["min"].items()), "b": rec["before"], "url": self.stat(s), "l": live(s["src"]), "p": s["parts"], "w": f'{day(rec["newest"]).year}년 {md(day(rec["newest"]))}' if rec["newest"] else "", "c": self.covers(s),
                "h": [[h["a"], h["b"], h["k"], h["t"], h["u"], range_text(h, self.w)] for h in rec["hits"]]}

    # 화면에서 쓰는 자료 한 벌. 상태 페이지 하나를 여럿이 나눠 쓰므로 기록은 따로 둔다
    def pack(self, groups, one=False):
        recs, cats = {}, []
        for c, rows in groups:
            items = []
            for r in rows:
                s = r["s"]
                rec = s["rec"]
                if not rec:
                    continue
                recs[s["key"]] = self.raw(s)
                items.append({"id": s["id"], "name": s["name"], "en": s["en"], "n": r["n"], "r": s["key"], "gr": f'{GR}/e/{urllib.parse.quote(r["slug"])}', "side": beside(c, r), "page": self.link(s), "pr": s.get("price") or "", "st": self.praised(c, s), "j": job(c, s)})
            cats.append({"name": c["name"], "total": c["answers"], "url": self.u(f'/{c["key"]}/'), "items": items})
        return {"start": self.w.days[0].isoformat(), "off": [int(x) for x in self.w.off], "recs": recs, "cats": cats, "one": one, "my": self.u("/mine/")}

    def stat(self, s):
        return "https://" + s["src"]["host"] + ("/appsstatus/dashboard/" if s["src"]["kind"].startswith("google") else "/")

    def play(self, c, r, less):
        """답이 먼저 보이고, 그다음 할 일이 바로 밑에 온다. 단추는 app.js가 살린다."""
        s, w = r["s"], self.w
        rec, nm = s["rec"], s["name"]
        H, hits, say = rec["hours"], rec["hits"], []
        if H >= 24:
            say.append(f"모으면 꼬박 {H // 24}일{f' {H % 24}시간' if H % 24 else ''}이에요.")
        say.append((f'일하는 {len(w.workdays)}일 가운데 {month.days(rec)}일이 고장 난 날이에요(평일 9~18시에 한 시간 넘게).' if month.days(rec) else "평일 낮(9~18시)에 한 시간 넘게 고장 난 날은 하루도 없어요.") if H else f'{"30일" if rec["full"] else str(rec["span"]) + "일"} 동안 고장 글이 하나도 없었어요.')
        if rec["before"] is not None and rec["full"]:
            say.append(f'그 앞 30일에는 {rec["before"]}시간이었어요.')
        side = beside(c, r)
        by = {}
        for h in hits:
            by.setdefault(h["k"], set()).update(range(h["a"], h["b"]))
        kinds = sorted(((k, len(v)) for k, v in by.items()), key=lambda x: (-x[1], x[0]))
        tools = ""
        if H:
            tools = ('<div class="mine"><button id="mine" aria-pressed="false">내가 일하는 시간만</button>' + ('<button id="brief" aria-pressed="false">하루 넘은 글은 빼기</button>' if any(h["b"] - h["a"] > 24 for h in hits) else "") + '<p id="hrs" hidden></p></div>')
            if len(kinds) > 1:
                tools += '<div class="kinds" role="group" aria-label="고장 종류"><button aria-pressed="true" data-k="">모두</button>' + "".join(f'<button aria-pressed="false" data-k="{e(k)}">{e(k)} <i>{n}</i></button>' for k, n in kinds[:6]) + "</div>"
        tip = "점 하나가 한 시간이에요." + (" 빨간 점을 누르면 무슨 일이었는지 보여요." if H else "") + (" 흐린 날은 기록을 못 읽은 날이에요." if rec["known"] or rec["last"] < HOURS else "")
        best = f'<a href="#less">고장 시간이 더 짧은 {e(job(c, s) or c["name"])} <span>{e(less[0]["s"]["name"])} {less[0]["s"]["rec"]["hours"]}시간</span></a>' if less else ""
        return (f'<section class="play" id="play">'
                f'<p class="ai" id="ai">{ticks(r["n"], c["answers"])}<span>AI 답 {c["answers"]}개 중 <b>{r["n"]}개</b>에 나온 서비스 {self.gr(r)}</span></p>'
                f'<figure class="field">{grid(w, rec["cells"], rec["known"], rec["last"])}<figcaption id="tip">{tip}</figcaption></figure>'
                f'<div id="answer"><div class="res"><strong><span id="n">{H}</span><i>시간</i></strong> <p>{"30일 720시간 가운데" if rec["full"] else f"기록이 있는 {rec["span"]}일 가운데"}<br><span id="what" aria-live="polite">고장 글이 걸려 있던 시간</span></p></div>'
                f'<p class="say">{" ".join(say)}{" " + e(side) if side else ""}</p>{tools}'
                f'<div class="do"><h2>아직 안 냈다면</h2><div class="next">{best} <button id="b2">값과 기능까지 AI에게 다시 묻기<span></span></button> <a href="{e(s["price"])}" rel="noopener">{e(nm)} 요금 보러 가기 <span>공식</span></a></div>'
                f'<h2>이미 냈다면</h2><div class="next">{'<button id="b1">보상 물어볼 말 복사<span></span></button> ' if H else ""}<a href="#care">다시 내기 2주 전에 알림 받기 <span>달력</span></a> <a href="{self.u("/mine/")}">내가 쓰는 것 모두 모아 보기 <span>보기</span></a></div>'
                f'<div id="said" class="said" hidden></div></div></div></section>')

    # ---------- 화면 ----------
    def together(self, c, a, b):
        """a를 적은 AI 답 가운데 b도 나란히 적은 답의 비율(백분율). 아직 못 받았으면 None."""
        n = both = 0
        for k in c["genrank"]:
            g = self.beside.get(k, {"n": {}, "e": []})
            if a in g["n"]:
                n += g["n"][a]
                both += sum(x for p, q, x in g["e"] if {p, q} == {a, b})
        return month.pct(both, n) if n else None

    def near(self, c, a, r):
        """대신 쓸 곳을 놓는 차례. 나란히 적힌 비율이 높은 곳부터, 아직 모르면 AI 답에 나온 비율로."""
        t = self.together(c, a["id"], r["s"]["id"])
        return (t is None, -(t if t is not None else month.pct(r["n"], c["answers"])), -r["n"])

    def asking(self):
        """'나만 안 돼요?'가 묻는 곳: 상태 페이지, 여는 주소, 같은 일을 하는 곳들(AI가 많이 추천한 차례, 같이 고장 난 시간)."""
        out, spare = {}, {}
        for sid, (c, r) in self.services.items():
            s, rec = r["s"], r["s"]["rec"]
            others = [x for x in sorted(c["all"], key=lambda x: self.near(c, s, x)) if x["s"] is not s and x["s"]["open"] and job(c, x["s"]) == job(c, s) and x["s"]["key"] != s["key"]]
            spare.update({x["s"]["id"]: x["s"] for x in others})
            out[sid] = {"name": s["name"], "url": self.stat(s), "l": live(s["src"]), "p": s["parts"], "open": s["open"], "q": CARRY.get(sid, ""), "ping": self.ping(s), "gr": f'{GR}/c/{c["genrank"][0]}', "r": s["key"], "h": rec["hours"], "job": (lambda j: NOUN.get(j, j) if j else NOUN.get(c["key"], c["name"]))(job(c, s)), "write": int(c["key"] in ("ai-chat", "ai-coding")), "stay": int(c["key"] in STAY or job(c, s) in STAY), "to": {x["s"]["id"]: urllib.parse.quote(x["slug"]) for x in others[:7]},
                        "alts": [[x["s"]["id"], month.pct(x["n"], c["answers"]), len(rec["cells"] & x["s"]["rec"]["cells"]) if x["s"]["rec"] else -1, (lambda t: -1 if t is None else t)(self.together(c, sid, x["s"]["id"])), round(shared(rec, x["s"]["rec"]) / 24) if x["s"]["rec"] else 0] for x in others[:7]]}
        for sid, s in spare.items():                      # 고장 기록은 없지만 대신 쓸 수는 있는 곳
            out.setdefault(sid, {"name": s["name"], "url": s["page"] or s["open"], "l": "", "p": "", "open": s["open"], "q": "", "ping": self.ping(s), "r": "", "h": 0, "job": "", "write": 0, "stay": 0, "to": {}, "alts": []})
        return out

    def ping(self, s):
        """이 기기에서 그 서비스까지 닿는지 볼 때 불러 보는 작은 파일."""
        return s["ping"] or "/".join(s["open"].split("/")[:3]) + "/favicon.ico"

    def around(self, sid):
        """한 서비스의 쪽에 필요한 만큼만: 그 서비스와 대신 쓸 곳들."""
        self.every = getattr(self, "every", None) or self.asking()
        return {k: self.every[k] for k in [sid] + [a[0] for a in self.every[sid]["alts"]]}

    def spares(self):
        """'안 되면 여기로': 잠깐 다른 곳을 열어도 일이 이어지는 일마다, 할 수 있는 곳들(AI 답에 열에 한 번은 나온 곳)과 둘이 지난 30일에 같이 고장 난 시간(기록이 없으면 -1)."""
        out = []
        for key in ("ai-chat", "meeting", "groupware", "ai-coding", "design", "ai-video"):
            c = next((c for c in self.data if c["key"] == key), None)
            by = {}
            for r in sorted(c["all"], key=order) if c else []:
                j = job(c, r["s"])
                if r["s"]["open"] and key not in STAY and j not in STAY and r["n"] * 10 >= c["answers"]:
                    by.setdefault(j, []).append(r)
            for j, l in by.items():
                if len(l) < 2:
                    continue
                rec = [r["s"]["rec"] for r in l]
                out.append({"job": j or c["name"], "gr": f'{GR}/c/{c["genrank"][0]}', "i": next((k for k, x in enumerate(rec) if x), 0),
                            "u": [{"id": r["s"]["id"], "name": r["s"]["name"], "open": r["s"]["open"], "pct": month.pct(r["n"], c["answers"]), "gr": f'{GR}/e/{urllib.parse.quote(r["slug"])}'} for r in l],
                            "t": [[(lambda t: month.pct(y["n"], c["answers"]) if t is None else t)(self.together(c, x["s"]["id"], y["s"]["id"])) for y in l] for x in l],
                            "b": [[len(x["cells"] & y["cells"]) if x and y else -1 for y in rec] for x in rec], "d": [[round(shared(x, y) / 24) if x and y else 0 for y in rec] for x in rec]})
        return out

    def named(self):
        """서비스마다 AI 답에 이름이 나온 수(품목을 모두 더해서)."""
        out = {}
        for c in self.data:
            for r in c["all"]:
                out[r["s"]["id"]] = out.get(r["s"]["id"], 0) + r["n"]
        return out

    def home(self):
        """위는 지금: 안 되는 것을 누르면 그 회사에 묻고 대신 쓸 곳을 연다. 아래는 지난 한 달: 이런 날이 며칠이었나."""
        cats = [c for c in self.data if any(r["s"]["rec"] for r in c["rows"])]
        have = lambda c: [r for r in c["rows"] if r["s"]["rec"]]
        groups = [(c, have(c)) for c in cats]
        first = [h[0]["s"] for _, h in groups]
        red, days, S = month.reds(first), len(self.w.workdays), self.said
        n = len(red)
        c0, a, b, m = self.fewer(groups)
        named, FIRST = self.named(), 14
        order = sorted((r["s"] for _, r in self.services.values()), key=lambda s: (-named[s["id"]], s["name"]))
        tiles = "".join(f'<a class="tile{"" if i < FIRST else " rest"}" data-i="{s["id"]}" href="{self.link(s)}"><b>{e(s["name"])}</b> <i></i></a>' + (f'<button class="tile plus" id="more"><b>{len(order) - FIRST}곳 더</b></button>' if i == FIRST - 1 else "") for i, s in enumerate(order))
        said = lambda x: next(f'<a href="{GR}/e/{urllib.parse.quote(r["slug"])}" rel="noopener">{e(x["name"])} {month.pct(r["n"], c0["answers"])}%</a>' for r in c0["rows"] if r["s"] is x)
        one = (f'<button class="line" id="one">{e(a["name"])} 안 될 때 {e(b["name"])}{jo(b["name"], "을", "를")} 쓰면 <i>{n}→{m}일</i></button><p class="onewhy" id="onewhy">AI 답에 {said(a)}, {said(b)} 나왔어요. <i>GenRank.com, {self.weeks()}</i></p>' if a
               else '<button class="line" id="one" hidden></button><p class="onewhy" id="onewhy" hidden></p>')
        ten = "".join(month.row(h[0]["s"]["name"], c, month.pct(h[0]["n"], c["answers"]), f'{GR}/e/{urllib.parse.quote(h[0]["slug"])}', self.link(h[0]["s"]), h[0]["s"]["rec"], days) for c, h in groups)
        body = (f'<section class="only" id="only"><div class="head"><h1>나만 <b>안 돼요</b>?</h1><p class="lead">어디가 끊겼는지 바로 찾고, AI가 많이 추천한 곳 가운데 지금 되는 곳을 열어 드려요.</p><button class="again" id="others" hidden>다른 것 고르기</button></div>'
                f'<div id="hero"><p class="how">누르면 셋 가운데 하나로 답해요</p>{"".join(self.case(*x) for x in CASES)}</div>'
                f'<div class="pickup"><h2 class="press">안 되는 걸 누르세요</h2><p class="src1">AI에게 물으면 많이 추천하는 차례예요. 출처: <a href="{GR}" rel="noopener">GenRank.com</a>, {self.weeks()}</p>'
                f'<p class="sum" id="sum" role="status"></p>{self.example()}<div class="tiles">{tiles}</div></div>{self.answer()}</section>'
                f'<section class="month" id="month"><div class="front"><h2><span id="kick">AI가 가장 많이 추천한 {len(first)}곳으로 한 달을 일했더니</span> 빨간 날이 <b><span id="n">{n}</span>일</b></h2>'
                f'<p class="lead">쉬는 날이 아니라 고장 난 날이에요. ' + (f'그런데 AI 답 {S["n"]:,}개 가운데 고장 이야기를 한 답은 <b>{S["outage"]}개</b>. <i>출처: <a href="{GR}" rel="noopener">GenRank.com</a>, {self.weeks()}</i>' if S["n"] else "") + f'</p></div><div class="stage">{month.calendar(self.w, red)}</div>'
                f'<div class="panel"><p class="now" id="now" aria-live="polite">빨간 날을 누르면 무슨 일이었는지 보여요.</p>'
                f'{one}<p class="give"><button class="again" id="back" hidden>처음대로</button></p></div>'
                f'<div class="after"><p class="small">회사가 스스로 올린 고장 글이 평일 9~18시에 한 시간 넘게 걸려 있던 날을 빨간 날로 셌어요. 한 기능만 고장 난 날도 들어 있고, 솔직하게 자주 올리는 곳일수록 많아 보여요. 품질 순위가 아니에요. <a href="{self.u("/how/")}">세는 법</a></p>'
                f'<h2>AI가 추천한 {len(first)}곳</h2><p>이름을 누르면 내가 쓰는 것으로 바꿔 볼 수 있어요. 품목마다 고장 기록을 공개한 곳 가운데 AI 답에 가장 많이 나온 곳이에요.</p>'
                f'<p class="cols" aria-hidden="true"><span>추천받은 곳</span> <span>AI 답에 나온 비율 <i>{self.weeks()}</i></span> <span>빨간 날 <i>일하는 {days}일</i></span></p><ol class="ten" id="ten">{ten}</ol></div></section>')
        body = body.replace('<section class="month"', self.spare_card() + '<section class="month"', 1) + self.pairs()
        body += '<section><h2>품목마다 보기</h2><ul class="index">'
        for c in cats:
            got = sorted(month.days(r["s"]["rec"]) for r in have(c))
            body += (f'<li><a class="nm" href="{self.u("/" + c["key"] + "/")}">{e(c["name"])}</a> <a class="gr" href="{GR}/c/{c["genrank"][0]}" rel="noopener" aria-label="{e(c["name"])}, GenRank.com에서 보기">AI 답 {c["answers"]}개</a> '
                     f'<span>{len(got)}곳, 빨간 날 ' + (f'<b>{got[0]}</b>일부터 <b>{got[-1]}</b>일까지' if got[0] < got[-1] else f'모두 <b>{got[0]}</b>일') + "</span></li>")
        body += '</ul></section><div class="two"><section><h2>이번에 알게 된 것</h2>' + (f'<p>{e(self.all["text"])}</p>' if self.all else "") + '<ul class="facts">'
        body += "".join(f'<li><span class="k">{e(c["name"])}</span> {e(f["t"])} {self.gr(f["r"])}</li>' for c, f in self.best(cats, 3)) + f'</ul><p class="more"><a href="{self.u("/facts/")}">근거까지 보기</a></p></section>' + self.queue() + "</div>"
        self.page("/", f"{NAME} 챗GPT, 노션, 줌이 갑자기 안 될 때",
                  f"챗GPT, 노션, 피그마, 줌이 안 되면 누르세요. 지금 고장인지 {len(order)}곳의 상태 페이지에 바로 물어보고, 같은 일을 하는 곳 가운데 지금 되는 곳을 AI가 많이 추천한 차례로 열어 드려요.", body, "home",
                  (lambda d: d | {"recs": {r["s"]["key"]: self.raw(r["s"]) for _, r in self.services.values()} | d["recs"]})(self.pack(groups)) | {"only": {"items": self.asking()}, "spare": self.spares(), "month": {"days": self.w.workdays, "seats": [{"c": i, "pick": 0, "id": h[0]["s"]["id"]} for i, (c, h) in enumerate(groups)], "weeks": self.weeks()}}, "home")

    def spare_card(self):
        """안 되기 전에 정해 두는 한 장. static/spare.js가 바꾸고 보내고 저장하는 일을 맡는다."""
        G, li, sure = self.spares(), "", ""
        for k, g in enumerate(G):
            i = g["i"]
            j = spare_of(g, i)
            h = g["b"][i][j]
            a, b = (self.services[g["u"][x]["id"]][1]["s"] if g["u"][x]["id"] in self.services else None for x in (i, j))
            day_ = "지난 30일" if g["d"][i][j] >= 26 else f'기록이 있는 {g["d"][i][j]}일'
            if a and b and h >= 0 and not sure and shared(a["rec"], b["rec"]) >= FULL:
                sure = always(a, b, h)
            li += (f'<li{"" if k < 3 else ' class="later"'}><span class="k">{e(g["job"])} <a class="gr" href="{g["u"][j]["gr"]}" rel="noopener" aria-label="{e(g["u"][j]["name"])}, AI 답의 {g["u"][j]["pct"]}%. GenRank.com에서 보기">AI 답 {g["u"][j]["pct"]}%</a></span> <i class="t">{"고장 기록을 공개하지 않는 곳" if h < 0 else f"{day_} 같이 고장 {h}시간" if h else f"{day_} 같이 고장 난 적 없음"}</i> '
                   f'<span class="who"><b>{e(g["u"][i]["name"])}</b></span> <span class="to" aria-label="안 되면">→</span> <span class="who"><b>{e(g["u"][j]["name"])}</b></span>{lanes(a["rec"], b["rec"]) if a and b and h >= 0 else ""}</li>')
        return (f'<section class="spare" id="spare" data-weeks="{self.weeks()}"><div class="front"><h2>안 되면 <b>여기로</b></h2><p class="lead">안 되기 전에 예비를 하나씩 정해 두세요. 같은 일을 하면서 같이 고장 난 시간이 가장 적은 곳이에요. 이름을 누르면 바꿀 수 있어요.</p></div>'
                f'<ol class="duos" id="duos">{li}</ol><div class="panel">{f'<button class="again" id="add">{", ".join(e(g["job"]) for g in G[3:])}도 쓰면 더 넣기</button>' if len(G) > 3 else ""}<p class="sure" id="sure">{e(sure)}</p><p class="src1">띠의 위 칸은 쓰는 것, 아래 칸은 예비예요. 빨간 곳이 고장 글이 걸려 있던 시간이에요. 이름 출처: <a href="{GR}" rel="noopener">GenRank.com</a>, {self.weeks()}. 고장 글은 각 회사 상태 페이지, {self.w.label}</p>'
                f'<button class="go" id="pass">단톡방에 보내기</button><button class="line" id="card">그림 한 장으로 저장하기</button>'
                f'<p class="small">노션, 피그마처럼 내 자료가 그 안에 있는 곳은 다른 곳을 열어도 일이 이어지지 않아요. 자주 쓰는 문서는 미리 내려받아 두세요.</p></div></section>')

    @staticmethod
    def case(kind, say, state, big, do):
        """첫 화면의 보기 한 줄. 지금의 진짜 상태로 읽히지 않게 이름은 '쓰던 곳'으로 둔다."""
        road = ROAD.replace("<em></em>", f"<em>{say}</em>").replace('<span class="sv"><b></b> <i></i>', f'<span class="sv"><b>쓰던 곳</b> <i>{state}</i>')
        return f'<div class="case{" on" if kind == "down" else ""}"><div class="road {kind}" aria-hidden="true">{road}</div><p><b>{big}</b> {do}</p></div>'

    def answer(self):
        """답이 놓이는 자리. static/only.js가 채운다."""
        return ('<div id="ans" hidden aria-live="polite"><p id="when" hidden></p>'
                f'<div id="path" class="road" aria-hidden="true">{ROAD}</div>'
                '<p id="big"></p><p id="why"></p>'
                '<ol id="tips" hidden>' + "".join(f"<li>{t}</li>" for t in TIPS) + '</ol>'
                '<h3 id="altsay" hidden></h3><ol id="alts" hidden></ol>' + f'<p id="from" class="src1" hidden>{"AI가 같은 답에 나란히 많이 적은" if self.beside else "AI가 많이 추천한"} 차례예요. 비율을 누르면 답 원문이 있는 <a href="{GR}" rel="noopener">GenRank.com</a>으로 가요. {self.weeks()}</p>' + '<p id="none" class="small" hidden></p>'
                '<div id="carry" hidden><label for="words">하던 말도 옮길까요? 붙여 넣고 위에서 여세요. <span id="with"></span></label><textarea id="words" rows="2"></textarea><p id="copied" class="small" role="status"></p></div>'
                '<p class="duo" id="duo"><button class="line thin" id="watch" aria-pressed="false" hidden>고쳐지면 소리로 알려 주기</button> <button class="line thin" id="tell" hidden>단톡방에 알리기</button></p>'
                '<p id="keep" class="small" hidden>또 안 될 때 바로 열게 <button class="again" id="put">홈 화면에 두기</button> 인터넷이 끊겨도 열려요.</p></div>')

    def example(self):
        """모두 멀쩡한 날 처음 온 사람에게: 진짜로 고장 났던 때로 돌아가 보는 길. 고장 난 날이 가장 많은 곳에서, 답이나 접속처럼 큰 줄기가 고장 난 빨간 날 가운데 가장 오래 걸린 날의 첫 근무 시간."""
        named = self.named()
        s = max((r["s"] for _, r in self.services.values() if r["s"]["rec"]["min"]), key=lambda s: (month.days(s["rec"]), named[s["id"]]), default=None)
        best = None
        for k, d in enumerate(self.w.workdays) if s else ():
            m = s["rec"]["min"].get(k, 0)
            if m >= month.RED:
                h = next(h for h in range(d * 24 + month.OPEN, d * 24 + month.CLOSE) if h in s["rec"]["cells"])
                what = max((x for x in s["rec"]["hits"] if x["a"] <= h < x["b"]), key=lambda x: x["b"] - x["a"])["k"]
                best = max(best or (), (what in ("AI 답변", "접속과 오류", "로그인"), m, h))
        if not best:
            return ""
        h = best[2]
        return f'<p class="ex">고장 난 날에는? <button class="again" id="ex" data-id="{s["id"]}" data-h="{h}">{md(self.w.days[h // 24])} {h % 24}시의 {e(s["name"])} 보기</button></p>'

    def better(self, c, have):
        """같은 일을 하는 곳 가운데 빨간 날이 가장 적은 곳. 같으면 고장 글이 덜 걸려 있던 쪽, 그다음은 AI가 더 많이 추천한 쪽."""
        s, tired = have[0], lambda x: (month.days(x["rec"]), sum(x["rec"]["min"].values()))
        got = min((x for x in have[1:] if x["rec"]["full"] and job(c, x) == job(c, s)), key=tired, default=None)
        return got if got and month.days(got["rec"]) < month.days(s["rec"]) else None

    def fewer(self, groups):
        """한 자리만 바꿔서 빨간 날을 가장 많이 줄이는 길. (품목, 뺄 것, 앉힐 것, 그때의 빨간 날)"""
        now = [h[0]["s"] for _, h in groups]
        out = (None, None, None, len(month.reds(now)))
        for i, (c, h) in enumerate(groups):
            b = self.better(c, [r["s"] for r in h])
            m = len(month.reds(now[:i] + [b] + now[i + 1:])) if b else out[3]
            if m < out[3]:
                out = c, now[i], b, m
        return out

    def best(self, cats, k):
        """첫 화면에 둘 것: 종류도 품목도 서비스도 겹치지 않게, 눈에 띄는 것부터."""
        every = [(c, f) for c in cats for f in facts(c)]
        out = []
        for want in ("less", "moved", "night", "one", "worst", "top"):
            left = [(c, f) for c, f in every if f["k"] == want and all(c is not o[0] and f["s"] != o[1]["s"] for o in out)]
            if left:
                out.append(max(left, key=lambda x: x[1]["w"]))
        return out[:k]

    def pairs(self, k=3):
        """AI가 '안정적'이라고 한 것과, 그 회사가 스스로 올린 고장 글을 나란히."""
        S = self.said
        if not S["n"]:
            return ""
        got = []
        for i, b in S["by"].items():
            if i not in self.services:
                continue
            c, r = self.services[i]
            n, l = self.praised(c, r["s"]), [l for l in b["lines"] if l["q"] in {q["slug"] for q in c["qs"]}]      # 분모가 그 품목의 답이므로, 그 품목에서 나온 답만 센다
            if n > 2 and l:
                got.append((n, l[0], c, r))
        got.sort(key=lambda x: -x[0])
        li = ""
        for n, l, c, r in got[:k]:
            rec, nm = r["s"]["rec"], r["s"]["name"]
            li += (f'<li><p class="quote">“{e(l["t"])}”</p><p class="by">{e(l["ai"])}, {md(day(l["w"]))} 주. 이렇게 말한 답이 {c["answers"]}개 중 {n}개 <a class="gr" href="{GR}/q/{urllib.parse.quote(l["q"])}" rel="noopener">답 원문(GenRank.com)</a></p>'
                   f'<p class="fact"><b class="num">{rec["hours"]}<i>시간</i></b> <span>{e(nm)}{jo(nm, "이", "가")} 스스로 올린 고장 글이 걸려 있던 시간{"" if rec["full"] else f" ({rec["span"]}일 치만)"} <a href="{self.link(r["s"])}">무슨 일이었나</a></span></p>{strip(rec, f"{nm} 고장 글 {rec["hours"]}시간")}</li>')
        none = "한 번도 없었어요" if not S["outage"] else f"{S['outage']}개뿐이었어요"
        return (f'<section class="wide"><h2>AI는 고장 이야기를 안 해요</h2><p class="answer">이 품목들을 물은 답 <a href="{GR}" rel="noopener">{S["n"]:,}개</a>({self.period()})를 뒤졌어요. 추천한 곳이 고장 난다고 말한 답은 <b class="hot">{none}</b>. ‘안정적’이라고 말한 답은 <a href="{self.u("/said/")}"><b>{S["stable"]}개</b></a>였어요.</p>'
                + (f'<ul class="pairs">{li}</ul><p class="more"><a href="{self.u("/said/")}">‘안정적’이라던 곳 모두 보기</a></p>' if li else "") + "</section>")

    def rows(self, c, limit=None):
        """AI 답에 나온 차례. 줄마다 하루가 한 칸인 띠와 빨간 날 수."""
        out, days = '<ol class="rows">', len(self.w.workdays)
        for r in c["rows"][:limit]:
            s = r["s"]
            rec = s["rec"]
            nm = f'<a href="{self.link(s)}">{e(s["name"])}</a>' if rec else e(s["name"])
            gr = f'<a class="gr" href="{GR}/e/{urllib.parse.quote(r["slug"])}" rel="noopener" aria-label="{e(s["name"])} GenRank.com에서 보기">GenRank</a>'
            num = f'<b class="num">{month.days(rec)}<i>일</i></b>' if rec else '<b class="num wait">기록 없음</b>'
            more = f' <span>30일 고장 글 {rec["hours"]}시간</span>' if rec and rec["hours"] else f' <span>마지막 글 {md(day(rec["newest"]))}</span>' if rec and rec["newest"] else ""
            if rec and not rec["full"]:
                more += f' <span>{rec["span"]}일 치만 있어요</span>'
            if rec and rec["hours"] >= 24 and rec["top"] / rec["hours"] >= .6:
                more += f' <span>한 건이 {rec["top"]}시간</span>'
            out += (f'<li><p class="nm">{nm}</p><p class="ai">{ticks(r["n"], c["answers"])}<span>{r["n"]}/{c["answers"]}</span>{more} {gr}</p>'
                    + (month.bars(rec, days) if rec else f'<p class="why">{self.why(s)}</p>') + num + "</li>")
        return out + "</ol>"

    def red_line(self):
        return f'<p class="legend"><i class="sq"></i>이름이 나온 AI 답 <i class="rd"></i>빨간 날: 일하는 {len(self.w.workdays)}일 가운데 평일 9~18시에 고장 글이 한 시간 넘게 걸려 있던 날</p>'

    def why(self, s):
        """왜 숫자가 없는지."""
        t = s.get("why") or "지난 글을 아직 충분히 못 모았어요"
        return e(t) + (f' <a href="{e(s["page"])}" rel="noopener">열기</a>' if s.get("page") else "")

    def queue(self):
        seen, li = set(), []
        for c in self.data:
            for r in c["rows"]:
                if not r["s"]["rec"] and r["s"]["id"] not in seen:
                    seen.add(r["s"]["id"])
                    li.append((r["n"] / c["answers"], r, c))
        if not li:
            return ""
        li.sort(key=lambda x: -x[0])
        items = "".join(f'<li><b>{e(r["s"]["name"])}</b> <span>{e(c["name"])}, AI 답 {c["answers"]}개 중 {r["n"]}개 {self.gr(r)}<br>{self.why(r["s"])}</span></li>' for _, r, c in li[:6])
        return (f'<section><h2>AI 답에는 많이 나오는데 기록이 없는 곳</h2><p>고장이 없었다는 뜻이 아니라, 지난 고장을 밖에서 볼 수 없다는 뜻이에요.</p><ol class="queue">{items}</ol>'
                f'<a class="line" href="{REPO}/issues/new?title={urllib.parse.quote("상태 페이지 주소: ")}" rel="noopener">공개한 주소 알려 주기</a></section>')

    def category(self, c):
        body = f'<h1 class="sm">AI가 추천한 {e(c["name"])},<br><b>빨간 날</b>은 며칠?</h1>'
        have = [r for r in c["rows"] if r["s"]["rec"]]
        if not c["rows"]:
            body += '<p class="empty">이 품목은 이번 주 AI 답을 아직 못 받았어요. 다음 주에 다시 볼게요.</p>'
        else:
            body += self.red_line() + self.rows(c) + '<h2>둘을 나란히 놓으니 보인 것</h2><ul class="facts">' + "".join(f"<li>{e(f['t'])} {self.gr(f['r'])}</li>" for f in facts(c)) + "</ul>" + self.src(c)
        self.page(f'/{c["key"]}/', f'{c["name"]} 고장 기록, AI가 추천한 서비스끼리 세어 봤어요', next((f["t"] for k in ("less", "moved", "top") for f in facts(c) if f["k"] == k), f'AI가 많이 추천한 {c["name"]} 서비스 {len(have)}개의 지난 30일 고장 기록을 셌어요.')[:120], body, c["key"], None, "cat")

    def question(self, c, q):
        """AI에게 물은 말 하나. 그 답들에 나온 이름과 고장 시간."""
        rows, n = q["rows"], q["answers"]
        url = f'{GR}/q/{urllib.parse.quote(q["slug"])}'
        stable = self.said["q"].get(q["slug"], [0, 0, 0])
        have = [r for r in rows if r["s"]["rec"]]
        body = (f'<p class="crumb"><a href="{self.u("/" + c["key"] + "/")}">{e(c["name"])}</a> · AI에게 물은 말</p><h1 class="sm ask">“{e(q["text"])}”</h1>'
                f'<p class="lead">AI 여섯 곳이 {self.period()} 동안 한 답 <a href="{url}" rel="noopener">{n}개</a>에 나온 곳이에요.'
                + (f" ‘안정적’이라고 한 답은 {stable[2]}개, 추천한 곳이 고장 난다고 한 답은 {stable[1]}개예요." if stable[0] else "") + "</p>")
        if rows:
            body += "<h2>이 질문의 답에 나온 차례</h2>" + self.red_line() + self.rows({**c, "answers": n, "rows": rows}, 12)
        else:
            body += '<p class="empty">이 질문의 답에는 우리가 아는 서비스가 아직 없어요.</p>'
        more = "".join(f'<li><a href="{self.u("/q/" + x["slug"] + "/")}">{e(x["text"])}</a></li>' for x in c["qs"] if x is not q)
        body += f'<section><h2>비슷한 질문</h2><ul class="facts">{more}</ul></section><p class="src">출처: <a href="{url}" rel="noopener">GenRank.com의 이 질문</a>, {self.period()}, 답 {n}개</p>'
        lead = ", ".join(f"{r['s']['name']} {month.days(r['s']['rec'])}일" for r in have[:4]) if have else "아직 기록이 없어요"
        self.page(f'/q/{q["slug"]}/', f'“{q["text"]}” 답에 나온 곳의 고장 난 날', f'“{q["text"]}”라고 물었을 때 AI 답에 나온 곳들이 지난 한 달 일하는 {len(self.w.workdays)}일 가운데 고장 난 날: {lead}.'[:150], body, "q-" + q["slug"], None, "cat")

    def service(self, c, r):
        s, w = r["s"], self.w
        rec, nm = s["rec"], s["name"]
        stat = self.stat(s)
        homes = [x for x in self.data if any(y["s"] is s for y in x["rows"])]
        body = '<p class="crumb">' + " · ".join(f'<a href="{self.u("/" + x["key"] + "/")}">{e(x["name"])}</a>' for x in homes) + f'</p><section class="only one" id="only" data-one="{s["id"]}"><h1 class="sm">{e(nm)},<br>나만 <b>안 돼요</b>?</h1>{self.answer()}<p class="still">지금 상태는 <a href="{e(stat)}" rel="noopener">상태 페이지</a>에 바로 물어봐요.</p></section><h2 class="then">지난 30일에는</h2>'
        what = job(c, s) or c["name"]
        others = sorted((x for x in c["rows"] if x["s"]["rec"] and x["s"]["rec"]["full"] and x["s"]["key"] != s["key"] and x["s"]["rec"]["hours"] < rec["hours"] and job(c, x["s"]) == job(c, s)), key=lambda x: (x["s"]["rec"]["hours"], -x["n"]))[:5]
        body += self.play(c, r, others)
        n = len(rec["hits"])
        if n:
            li = "".join(f'<li><b>{e(h["k"])}</b> <i>{h["b"] - h["a"]}시간</i> <span>{range_text(h, w)}</span> <a href="{e(h["u"] or stat)}" rel="noopener" lang="en">{e(h["t"])}</a></li>' for h in sorted(rec["hits"], key=lambda h: -(h["b"] - h["a"]))[:10])
            body += f'<section><h2>무슨 일이 있었나</h2><ol class="log">{li}</ol>' + (f'<p class="small">긴 것부터 10건이에요. 모두 {n}건.</p>' if n > 10 else "") + "</section>"
        b = self.said["by"].get(s["id"])
        if b:
            q = "".join(f'<li>“{e(l["t"])}” <span class="k">{e(l["ai"])}, {md(day(l["w"]))} 주 <a href="{GR}/q/{urllib.parse.quote(l["q"])}" rel="noopener">답 원문(GenRank.com)</a></span></li>' for l in b["lines"][:3])
            body += f'<section><h2>AI는 이렇게 말해요</h2><p>{self.period()} 동안 {e(nm)}{jo(nm, "을", "를")} 콕 집어 ‘안정적’이라고 한 답이 <b>{len(b["answers"])}개</b> 있었어요. {f"고장 이야기를 한 답은 {len(self.said['talk'][s['id']])}개예요." if s["id"] in self.said["talk"] else "고장 이야기를 한 답은 없었어요."}</p>' + (f'<ul class="facts say3">{q}</ul>' if q else "") + "</section>"
        body += (f'<section class="mon"><h2>일하는 날로 보면 {f"빨간 날 {month.days(rec)}일" if month.days(rec) else "빨간 날이 없어요"}</h2>{month.calendar(w, month.reds([s]), lambda d: f"{rec["min"][d] / 60:.0f}시간")}'
                 f'<p class="small">평일 9~18시에 고장 글이 한 시간 넘게 걸려 있던 날이 빨간 날이에요. 적힌 시간은 그날 일하는 시간에 걸려 있던 길이예요. <a href="{self.u("/")}">AI가 추천한 10곳을 함께 쓴 한 달 보기</a></p></section>')
        body += (f'<div class="two"><section class="care" id="care"><h2>1년 치 냈다면, 다시 낼 때 알림</h2><p>결제한 날을 넣으면 갱신 2주 전에 이 기록을 다시 보라고 달력에 넣어 드려요.</p>'
                 f'<div class="care-in"><label>결제한 날<input type="date" id="bought"></label><label>기간<select id="yrs"><option value="1">1년</option><option value="2">2년</option><option value="3">3년</option></select></label></div>'
                 f'<button class="line" id="ics">달력에 넣기</button></section>')
        body += f'<section id="less"><h2>고장 시간이 더 짧은 {e(what)}</h2>'
        body += ('<ul class="less">' + "".join(f'<li><a href="{self.link(x["s"])}">{e(x["s"]["name"])}</a> <b>{x["s"]["rec"]["hours"]}시간</b> <span>AI 답 {c["answers"]}개 중 {x["n"]}개</span></li>' for x in others) + "</ul>") if others else "<p>같은 일을 하면서 기록이 있는 곳 가운데는 이보다 짧은 곳이 없어요.</p>"
        body += "</section></div>"
        since = f'{md(w.days[rec["known"] // 24])}부터 (그 앞은 목록에서 밀려나 몰라요)' if rec["known"] >= 24 else w.label
        body += (f'<section><h2>이 숫자는 어떻게 나왔나</h2><table><tr><th>상태 페이지</th><td><a href="{e(stat)}" rel="noopener">{e(s["src"]["host"])}</a></td></tr><tr><th>기록의 범위</th><td>{e(self.covers(s))}</td></tr>'
                 f'<tr><th>읽은 곳</th><td>{e(rec["how"])}{f", 글 {rec["listed"]}건" if rec["listed"] else ""}{f"<br>마지막 글 {md(day(rec["newest"]))}" if rec["newest"] else ""}</td></tr><tr><th>기간</th><td>{since}</td></tr><tr><th>고장 글</th><td>{n}건</td></tr><tr><th>걸려 있던 시간</th><td>{rec["hours"]}시간</td></tr><tr><th>그 앞 30일</th><td>{"아직 몰라요" if rec["before"] is None else f'{rec["before"]}시간'}</td></tr>'
                 f'<tr><th>마지막으로 읽은 때</th><td>{md(rec["read"])} {rec["read"].hour}:{rec["read"].minute:02d}</td></tr></table>'
                 f'<p class="small">여러 글이 겹친 시간은 한 번만 세요. <a href="{self.u("/how/")}">세는 법</a></p><p class="src"><a href="{GR}/e/{urllib.parse.quote(r["slug"])}" rel="noopener">GenRank.com에서 {e(nm)} 보기</a><br>{self.period()}, 답 {c["answers"]}개 중 {r["n"]}개</p></section>')
        self.page(f'/s/{s["id"]}/', f'{nm} 안 돼요? 지금 고장인지 보고 대신 쓸 곳 열기', f'{nm}({s["en"]})가 갑자기 안 되면 나만 그런지 바로 물어보고, 지금 되는 다른 곳을 열어요. 지난 30일에 고장 글이 걸려 있던 시간은 {rec["hours"]}시간, 일하는 {len(w.workdays)}일 가운데 {month.days(rec)}일이에요.', body, s["id"], self.pack([(c, [r])], True) | {"only": {"items": self.around(s["id"])}}, "prod")

    def stack(self):
        """AI가 품목마다 가장 많이 부른 것(기록이 있는 것 가운데)을 그대로 다 쓴다면."""
        first = [next((r for r in c["rows"] if r["s"]["rec"]), None) for c in self.data]
        first = [r["s"] for r in first if r]
        return first, len(set().union(*[s["rec"]["cells"] for s in first])) if first else 0

    def mine(self):
        first, n = self.stack()
        items, recs, picks = [], {}, ""
        for c in self.data:
            b = ""
            for r in c["rows"]:
                s = r["s"]
                if s["rec"] and self.services[s["id"]][0] is c:
                    recs[s["key"]] = {"k": s["rec"]["known"], "z": s["rec"]["last"], "h": [[h["a"], h["b"], h["t"], h["u"]] for h in s["rec"]["hits"]]}
                    items.append({"id": s["id"], "name": s["name"], "r": s["key"], "page": self.link(s)})
                    b += f'<button data-i="{s["id"]}" aria-pressed="false">{e(s["name"])}</button>'
            if b:
                picks += f'<p class="k">{e(c["name"])}</p><div class="kinds">{b}</div>'
        body = ('<h1 class="sm">내가 쓰는 것,<br>하나라도 <b>고장</b>?</h1><p class="lead">품목마다 AI 답에 가장 많이 나온 것을 넣어 두었어요. 내 것으로 바꿔 보세요.</p>'
                f'<section class="play my"><figure class="field">{grid(self.w, set().union(*[s["rec"]["cells"] for s in first]))}<figcaption id="tip">점 하나가 한 시간이에요. 누르면 무엇이었는지 보여요.</figcaption></figure><div id="answer" aria-live="polite">'
                f'<p class="say">품목마다 AI 답에 가장 많이 나온 {len(first)}개({", ".join(e(s["name"]) for s in first)})를 다 쓴다면, 30일 720시간 가운데 {n}시간은 하나라도 고장 글이 걸려 있었어요.</p></div></section>'
                f'<div class="two"><section class="picks"><h2 class="stick">쓰는 것을 눌러 주세요 <b id="n2">{n}시간</b></h2>{picks}<button class="again" id="none">모두 비우기</button><p class="small">고른 것은 이 브라우저와 주소에만 남아요. 서버로 보내지 않아요.</p>{self.sources()}</section>'
                f'<section id="each"></section></div>')
        self.page("/mine/", f"내가 쓰는 것 가운데 하나라도 고장이었던 시간 | {NAME}", f"품목마다 AI 답에 가장 많이 나온 {len(first)}개를 다 쓴다면 30일 720시간 가운데 {n}시간은 어딘가 고장 글이 걸려 있었어요. 내가 쓰는 것으로 바꿔 세어 보세요.", body, "mine",
                  {"mine": True, "start": self.w.days[0].isoformat(), "off": [int(x) for x in self.w.off], "recs": recs, "items": items, "first": [s["id"] for s in first]}, "cat")

    def facts_page(self):
        body = '<h1 class="sm">이번에<br>알게 된 것</h1><p class="lead">AI 답에 나온 횟수와 고장 시간을 나란히 놓아야 보이는 것만 적어요.</p>'
        body += self.pairs(6)
        groups = [(c, [r for r in c["rows"] if r["s"]["rec"]]) for c in self.data]
        groups = [g for g in groups if g[1]]
        now = [h[0]["s"] for _, h in groups]
        n, best = len(month.reds(now)), len(month.reds([self.better(c, [r["s"] for r in h]) or h[0]["s"] for c, h in groups]))
        _, a, b, k = self.fewer(groups)
        if a:
            body += (f'<section><h2>같은 품목에서 덜 고장 난 곳을 고르면?</h2><p class="answer">품목마다 AI 답에 가장 많이 나온 곳(고장 기록을 공개한 곳 가운데) {len(now)}개를 함께 쓰면 일하는 {len(self.w.workdays)}일 가운데 {n}일이 고장 난 날이었어요. 한 자리만 바꾼다면 {e(a["name"])}{jo(a["name"], "을", "를")} {e(b["name"])}{ro(b["name"])} 바꾸는 것이 가장 커서 {k}일로 줄어요.{f" 줄일 수 있는 곳을 모두 바꾸면 {best}일이에요." if best < k else ""}</p>'
                     f'<p class="more"><a href="{self.u("/")}">달력에서 보기</a></p></section>')
        t = self.turns()
        if t:
            x, y, both, chance, H, hx, hy = t
            body += (f'<section class="turns"><h2>{e(x["name"])}{jo(x["name"], "과", "와")} {e(y["name"])}{jo(y["name"], "은", "는")} 번갈아 고장 났어요</h2><p class="answer">두 곳의 기록이 함께 있는 {round(H / 24)}일에 {e(x["name"])}{jo(x["name"], "은", "는")} {hx}시간, {e(y["name"])}{jo(y["name"], "은", "는")} {hy}시간 고장 글이 걸려 있었어요. 아무렇게나 고장 났다면 {chance}시간쯤 겹쳤을 텐데 실제로는 {both}시간만 겹쳤어요. {H}시간 가운데 {H - both}시간은 둘 중 하나가 괜찮았던 셈이에요. 한 달 치라 우연일 수도 있어요.</p>'
                     f'<figure><p class="k">{e(x["name"])}</p>{lanes(x["rec"], y["rec"], f"위는 {x['name']}, 아래는 {y['name']}의 30일. 빨간 곳이 고장 글이 걸려 있던 시간, 빈 곳은 기록을 모르는 때")}<p class="k">{e(y["name"])}</p></figure><p class="more">{self.gr(next(r for r in self.data[0]["all"] if r["s"] is x)) if any(r["s"] is x for r in self.data[0]["all"]) else ""} <a href="{self.u("/")}#spare">예비 정해 두기</a></p></section>')
        if self.all:
            body += (f'<section class="first"><h2>AI 답에 많이 나온 만큼 고장도 적을까?</h2><p class="answer">{e(self.all["text"])}</p>'
                     f'<figure class="map"><p class="ylab">30일 고장 시간</p>{scatter(self.all["pts"], self.link)}<figcaption>점 하나가 서비스 하나예요. 오른쪽일수록 AI 답에 많이 나오고, 위일수록 고장 글이 오래 걸려 있었어요. 누르면 그 서비스로 가요.</figcaption></figure></section>')
        for c in self.data:
            f = facts(c)
            if f:
                body += f'<section><h2>{e(c["name"])}</h2><ul class="facts">' + "".join(f"<li>{e(x['t'])} {self.gr(x['r'])}</li>" for x in sorted(f, key=lambda x: ("less", "moved", "one", "night", "worst", "best", "top").index(x["k"]))[:3]) + f'</ul><p class="more"><a href="{self.u("/" + c["key"] + "/")}">{e(c["name"])} 모두 보기</a></p></section>'
        self.page("/facts/", f"이번에 알게 된 것 | {NAME}", (self.all["text"] if self.all else "AI가 많이 추천한 서비스와 지난 30일 고장 시간을 나란히 놓으니 보인 것들이에요.")[:150], body, "facts", cls="cat")

    def turns(self):
        """같은 일을 하는 둘 가운데, 고장 시간이 우연보다 훨씬 덜 겹친 둘. 두 기록이 함께 있는 때만 센다. (a, b, 겹친 시간, 우연이라면, 함께 있는 시간, a의 고장, b의 고장)"""
        out, named = [], self.named()
        for c in self.data:
            l = [r["s"] for r in sorted(c["all"], key=order) if r["s"]["rec"] and r["n"] * 10 >= c["answers"]]
            for i, x in enumerate(l):
                for y in l[i + 1:]:
                    X, Y = x["rec"], y["rec"]
                    H = shared(X, Y)
                    if H < FULL or x["key"] == y["key"] or job(c, x) != job(c, y):
                        continue
                    k = max(X["known"], Y["known"])
                    p, q = ({h for h in R["cells"] if k <= h < k + H} for R in (X, Y))
                    chance = len(p) * len(q) / H
                    if chance >= 8 and len(p & q) <= chance / 3:
                        out.append((named[x["id"]] + named[y["id"]], x, y, len(p & q), round(chance), H, len(p), len(q)))
        return max(out, key=lambda t: t[0])[1:] if out else None

    def said_page(self):
        """AI가 '안정적'이라고 콕 집은 곳을 모두, 그 말과 진짜 고장 시간을 나란히."""
        S = self.said
        every = {r["s"]["id"]: r["s"] for c in self.data for r in c["all"]}
        got = sorted(((i, b) for i, b in S["by"].items() if i in every and b["lines"]), key=lambda x: -len(x[1]["answers"]))
        if not got:
            return
        n = len(set().union(*[b["answers"] for _, b in got]))
        body = (f'<h1 class="sm">AI가 ‘안정적’이라던 곳,<br>정말 <b>고장</b> 안 났을까?</h1><p class="lead">{self.period()} 동안 AI 답 {S["n"]:,}개 가운데 ‘안정적’이라는 말이 나온 답은 {S["stable"]}개예요. 그 가운데 서비스 하나를 콕 집은 답이 {n}개였어요. 그 말과 회사가 스스로 올린 기록을 나란히 놓았어요.</p>')
        for i, b in got:
            s = every[i]
            rec, nm = s["rec"], s["name"]
            real = (f'<p class="fact"><b class="num">{rec["hours"]}<i>시간</i></b> <span>{e(nm)}{jo(nm, "이", "가")} 스스로 올린 고장 글이 지난 30일에 걸려 있던 시간{"" if rec["full"] else f" ({rec["span"]}일 치만)"} <a href="{self.link(s)}">무슨 일이었나</a></span></p>' if rec
                    else f'<p class="why">고장 기록이 없어요. {self.why(s)}</p>')
            seen, li = set(), ""
            for l in b["lines"]:
                if l["t"] in seen or len(seen) > 3:
                    continue
                seen.add(l["t"])
                li += f'<li>“{e(l["t"])}” <span class="k">{e(l["ai"])}, {md(day(l["w"]))} 주 <a href="{GR}/q/{urllib.parse.quote(l["q"])}" rel="noopener">답 원문(GenRank.com)</a></span></li>'
            body += f'<section><h2>{e(nm)} <i class="cnt">{len(b["answers"])}개의 답</i></h2>{real}' + (f'<ul class="facts say3">{li}</ul>' if li else "") + "</section>"
        body += f'<p class="more"><a href="{self.u("/how/")}">AI 답을 어떻게 뒤졌는지</a></p>' + self.sources()
        lead = ", ".join(f"{every[i]['name']} {len(b['answers'])}개" for i, b in got[:3])
        self.page("/said/", f"AI가 ‘안정적’이라던 곳은 정말 고장이 없었을까 | {NAME}", f"AI가 ‘안정적’이라고 콕 집은 답({lead})과, 그 회사가 스스로 올린 지난 30일 고장 시간을 나란히 놓았어요.", body, "said", cls="cat")

    def now_page(self):
        """지금 고장 난 곳. 열면 보는 사람의 브라우저가 상태 페이지마다 바로 묻고, 고장 난 곳 밑에는 같은 품목에서 AI가 많이 추천한 곳 가운데 지금 정상인 곳을 놓는다."""
        items, cats, li = {}, [], ""
        for c in self.data:
            rows = sorted((r for r in c["all"] if r["s"]["rec"]), key=lambda r: -r["n"])
            if not rows:
                continue
            cats.append({"name": c["name"], "ids": [[r["s"]["id"], month.pct(r["n"], c["answers"]), job(c, r["s"])] for r in rows]})
            mine = [r for r in rows if self.services[r["s"]["id"]][0] is c]
            for r in mine:
                s = r["s"]
                items[s["id"]] = {"name": s["name"], "url": self.stat(s), "l": live(s["src"]), "p": s["parts"], "page": self.link(s)}
            li += f'<section><h2>{e(c["name"])}</h2><ul class="lamps">' + "".join(
                f'<li id="lamp-{r["s"]["id"]}"><a class="nm" href="{self.link(r["s"])}">{e(r["s"]["name"])}</a> <a class="gr" href="{GR}/e/{urllib.parse.quote(r["slug"])}" rel="noopener" aria-label="{e(r["s"]["name"])}, AI 답 {c["answers"]}개 중 {r["n"]}개. GenRank.com에서 보기">AI {month.pct(r["n"], c["answers"])}%</a> <a class="st" href="{e(self.stat(r["s"]))}" rel="noopener">상태 페이지</a></li>' for r in mine) + "</ul></section>"
        n = len(items)
        body = (f'<h1 class="sm">지금 <b>고장</b> 난 곳<br>있나요?</h1><p class="lead">갑자기 안 될 때 여세요. {n}곳의 상태 페이지에 바로 물어보고, 고장 난 곳은 대신 쓸 곳까지 알려 드려요.</p>'
                f'<button class="go" id="asknow">지금 물어보기</button><p class="now" id="nowsay" role="status">상태 페이지에 물을 준비를 하고 있어요.</p><ol class="down" id="down"></ol><div class="lampbox">{li}</div>'
                f'<p class="small">보는 분의 브라우저가 그 회사들의 공개 상태 페이지에 바로 물어요. 우리를 거치지 않아요. 여러 제품을 한곳에 올리는 회사는 그 제품의 부품만 봐요. AI 옆 숫자는 AI 답에 그 이름이 나온 비율이에요({self.period()}).</p>')
        self.page("/now/", f"지금 고장 난 곳 있나요? 챗GPT, 노션, 슬랙 등 {n}곳 | {NAME}", f"챗GPT, 클로드, 노션, 슬랙, 줌이 갑자기 안 될 때. {n}곳의 상태 페이지에 한 번에 물어보고, 고장이면 AI가 많이 추천한 다른 곳 가운데 지금 정상인 곳을 알려 드려요.", body, "now", {"now": True, "items": items, "cats": cats}, "cat")

    def how(self, incidents):
        shared = sorted({r["covers"].split(" 전체")[0].removesuffix(" 서비스") for r in rows_of("records.csv") if any(s["record"] == r["id"] and s["parts"] for s in rows_of("services.csv"))})
        body = ('<h1 class="sm">이렇게 묻고,<br>이렇게 세요</h1><h2>지금 안 되는지 묻는 법</h2><ol class="steps">'
                f'<li><b>회사에 묻기</b> 누르면 보는 분의 브라우저가 그 회사의 상태 페이지에 바로 물어요. 여러 제품을 한곳에 올리는 회사({", ".join(e(x) for x in shared)})는 그 제품의 부품만 봐요. ‘일부 고장’이면 “다들 그래요”, ‘큰 고장’이나 ‘전체 고장’이면 “다 안 돼요”라고 답해요.</li>'
                '<li><b>이 기기에서 보기</b> 같은 순간에 그 서비스의 작은 아이콘 하나를 불러 봐요. 오면 길은 열려 있는 것이고, 안 오면 인터넷이나 회사 망 쪽이에요. 이 사이트까지 안 닿으면 인터넷이 끊긴 거예요.</li>'
                '<li><b>대신 쓸 곳 고르기</b> 같은 일을 하는 곳 가운데 지금 정상이고 이 기기에서 닿는 곳만 골라요. 놓는 차례는 ' + ('AI가 그 이름과 같은 답에 나란히 많이 적은 차례' if self.beside else 'AI 여섯 곳의 답에 많이 나온 차례') + '예요(GenRank.com). 상태를 못 묻는 곳은 “지금 닿아요”라고만 적어요. 같이 고장 난 시간은 지난 30일의 고장 글을 겹쳐 센 거예요.</li>'
                '<li><b>지켜보기</b> 이 화면을 열어 둔 동안 1분마다 다시 묻고, 바뀌면 소리가 나요.</li>'
                '<li><b>남기지 않기</b> 우리 서버가 없어요. 무엇을 눌렀는지, 무엇을 붙여 넣었는지 우리는 몰라요. 붙여 넣은 말은 누른 그곳에만 전해져요.</li></ol>'
                '<p>회사가 고장 글을 늦게 올리면 우리 답도 늦어요. 그래서 이 기기에서 닿는지를 함께 봐요. 닿는다고 다 되는 것은 아니에요. 로그인이나 답이 안 되는 고장은 닿아도 안 돼요.</p>'
                '<h2>지난 한 달을 세는 법</h2><ol class="steps">'
                '<li><b>고르기</b> AI 여섯 곳의 네 주 답에 많이 나온 서비스를 골라요. 이름과 횟수는 GenRank.com이 매주 재요.</li>'
                '<li><b>읽기</b> 그 회사가 스스로 여는 상태 페이지의 고장 글을 읽어요. 먼저 그 집의 robots.txt를 보고, 막은 주소는 읽지 않아요. 대부분 구독하라고 열어 둔 피드예요.</li>'
                '<li><b>세기</b> 첫 글부터 "해결" 글까지를 고장 시간으로 봐요. 한국 시각으로 옮기고, 1분이라도 걸치면 그 한 시간을 켜요. 겹친 글은 한 번만 세요.</li>'
                '<li><b>빼기</b> 미리 알린 점검과 공지는 빼요. 한 회사가 여러 제품의 글을 한곳에 올리면, 다른 제품 이야기라고 적힌 글도 빼요. 크기가 작은 고장은 빼지 않아요. 크기를 안 적는 곳이 많아서, 모두 같은 자로 재려고요.</li>'
                f'<li><b>빨간 날</b> 그 시간이 평일 9~18시와 한 시간 넘게 겹친 날이 고장 난 날, 곧 빨간 날이에요. 주말과 공휴일은 빼요. 지난 30일에 일하는 날은 {len(self.w.workdays)}일이었어요.</li>'
                '<li><b>바꿔 앉히기</b> 같은 일을 하는 곳 가운데 빨간 날이 가장 적은 곳을 권해요. 같으면 고장 글이 덜 걸려 있던 쪽, 그다음은 AI가 더 많이 추천한 쪽이에요. 30일 치 기록이 있는 곳만 견주고, 값과 기능은 보지 않아요.</li>'
                '<li><b>안 되면 여기로</b> 둘의 고장 글이 같은 시간에 걸려 있던 시간을 세요. 0시간인 곳을 먼저, 같으면 ' + ('AI가 같은 답에 나란히 많이 적은 곳' if self.beside else 'AI 답에 많이 나온 곳') + '을 예비로 놓아요. 두 기록이 함께 있는 날만 견주고, 26일이 안 되면 며칠 치인지 적어요. 고장 기록을 공개하지 않는 곳은 그렇게 적어요.</li></ol>'
                '<h2>언제 다시 읽나</h2><p>날마다 새벽과 아침에 저절로 돌아요. 깃허브가 늦게 돌리는 날은 몇 시간 늦을 수 있어요. GenRank.com에 새로 잰 주가 나왔으면 그 주로 바꾸고, 고장 글은 어제까지의 30일로 밀어요. 못 읽은 날에는 지난 자료를 그대로 두고, 나흘이 넘으면 맨 위에 적어요. 지금 안 되는지는 누를 때마다 바로 물어요.</p>'
                '<h2>AI 답은 이렇게 뒤졌어요</h2><p>AI 여섯 곳의 답 원문에서 두 가지만 찾아요. 하나는 ‘안정적’, ‘안정성’이라는 말이고, 하나는 고장 이야기(장애, 먹통, 접속 불가, 서비스 중단, 가동률 같은 말)예요. ‘장애 접수 기능’이나 ‘선택 장애’처럼 고장이 아닌 말은 빼요. 걸린 문장은 모두 저장소에 남겨서 누구나 다시 셀 수 있어요.</p>' + self.sources() +
                '<h2>이 숫자가 말하지 않는 것</h2><ul class="facts"><li>서비스 전체가 멈춘 시간이 아니에요. 한 나라, 한 기능만 고장 난 글도 들어 있어요.</li><li>작은 고장까지 솔직하게 올리는 회사가 더 길게 나와요. 글이 없다고 고장이 없었다는 뜻도 아니에요.</li>'
                '<li>글을 늦게 닫으면 길어져요. 원문을 눌러 무슨 일이었는지 함께 보세요.</li><li>AI 답에 많이 나온다고 좋은 서비스라는 뜻도 아니에요.</li></ul>'
                '<h2>읽은 곳 모두</h2><div class="scroll"><table class="all"><tr><th>서비스</th><th>읽은 곳</th><th>30일</th><th>빨간 날</th><th>마지막으로 읽음</th></tr>')
        done = set()
        for c, r in sorted(self.services.values(), key=lambda x: x[1]["s"]["name"]):
            s = r["s"]
            if s["key"] in done:
                continue
            done.add(s["key"])
            rec = s["rec"]
            body += f'<tr><td><a href="{self.link(s)}">{e(s["name"])}</a></td><td><a href="{e(rec["from"])}" rel="noopener">{e(rec["how"])}</a></td><td>{rec["hours"]}시간</td><td>{month.days(rec)}일</td><td>{md(rec["read"])}</td></tr>'
        body += "</table></div>"
        see = [("/?state=offline#chatgpt", "인터넷이 끊겼을 때", "그 서비스 탓이 아니라고 말하고 인터넷을 고치는 차례를 알려 줘요"), ("/?state=blocked#chatgpt", "이 기기에서만 안 닿을 때", "회사는 정상이라고 적고 와이파이, 회사 망, VPN을 보게 해요"), ("/?state=noask#chatgpt", "상태 페이지가 대답하지 않을 때", "이 기기에서 닿는지만으로 답하고 상태 페이지를 직접 여는 링크를 줘요"), ("/s/cursor/", "묻는 것을 막아 둔 곳", "못 물어본다고 적고 이 기기에서 닿는지를 보여 줘요"), ("/?state=stale", "새 기록을 나흘 넘게 못 읽었을 때", "맨 위에 읽은 날짜를 적어요"), ("/meeting/", "고장 기록이 없는 곳", "0시간이 아니라 '기록 없음'과 까닭을 적어요"), ("/404.html", "없는 주소를 열었을 때", "첫 화면으로 가는 길을 보여 줘요")]
        body += '<h2>잘 안 될 때는 이렇게 보여요</h2><ul class="facts">' + "".join(f'<li><a href="{self.u(a)}">{e(b)}</a> <span class="k">{e(c_)}</span></li>' for a, b, c_ in see) + "</ul>"
        miss = [(k, v) for k, v in incidents["records"].items() if not v.get("since") or not v["ok"]]
        if miss:
            cover = {r["id"]: r["covers"] for r in rows_of("records.csv")}
            body += "<h2>못 읽은 곳</h2><ul class=\"facts\">" + "".join(f"<li>{e(cover.get(k, k))} <span class=\"small\">{e(v['why'])}</span></li>" for k, v in miss) + "</ul>"
        self.page("/how/", f"세는 법 | {NAME}", "지금 고장인지 어떻게 물어보는지, 회사가 스스로 올린 고장 글을 어떻게 시간으로 세는지, 이 숫자로 알 수 없는 것은 무엇인지 적었어요.", body, "how", cls="cat")

    def write(self, incidents):
        if DIST.exists():
            shutil.rmtree(DIST)
        DIST.mkdir()
        shutil.copytree(ROOT / "static", DIST / "static")
        self.home()
        for c in self.data:
            self.category(c)
        for c, r in self.services.values():
            self.service(c, r)
        for c in self.data:
            for q in c["qs"]:
                self.question(c, q)
        self.mine()
        self.facts_page()
        self.said_page()
        self.now_page()
        self.how(incidents)
        app = {"name": NAME, "short_name": "나만 안 돼요?", "lang": "ko", "description": "회사 고장인지 내 인터넷인지 바로 가려내고, 대신 쓸 곳을 열어요", "start_url": self.u("/"), "scope": self.u("/"), "display": "standalone", "background_color": "#ffffff", "theme_color": "#ffffff",
               "icons": [{"src": self.u(f"/icon-{n}.png"), "sizes": f"{n}x{n}", "type": "image/png", "purpose": "any maskable"} for n in (192, 512)],
               "shortcuts": [{"name": "지금 고장 난 곳", "url": self.u("/now/")}, {"name": "안 되면 여기로", "url": self.u("/") + "#spare"}]}
        (DIST / "manifest.webmanifest").write_text(json.dumps(app, ensure_ascii=False), encoding="utf-8")
        # 인터넷이 끊겨도 열리게. 첫 화면과 거기 필요한 것만 미리 담고, 나머지는 열어 본 쪽만 담는다
        keep = [self.u("/"), self.file("style.css"), self.file("only.js"), self.file("app.js"), self.file("month.js"), self.file("spare.js"), self.u("/manifest.webmanifest")] + [self.u("/static/" + f.name) for f in sorted((DIST / "static").glob("*.woff2"))]
        sw = (ROOT / "static/sw.js").read_text(encoding="utf-8").replace("__BASE__", self.u("/")).replace("__KEEP__", json.dumps(keep)).replace("__VER__", hashlib.sha256((json.dumps(keep) + self.w.at.isoformat()).encode()).hexdigest()[:8])
        (DIST / "sw.js").write_text(sw, encoding="utf-8")
        (DIST / "static/sw.js").unlink()
        d = self.w.at.date().isoformat()
        sm = "".join(f"<url><loc>{e(self.origin + p)}</loc><lastmod>{d}</lastmod></url>" for p in self.pages)
        (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>', encoding="utf-8")
        (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {self.origin}/sitemap.xml\n", encoding="utf-8")
        nf = (DIST / "how/index.html").read_text(encoding="utf-8")
        nf = re.sub(r"<main>.*?</main>", f'<main><h1 class="sm">없는 쪽이에요</h1><p class="lead">주소가 바뀌었을 수 있어요.</p><a class="line" href="{self.u("/")}">첫 화면으로</a></main>', nf, flags=re.S)
        (DIST / "404.html").write_text(nf.replace("<title>", '<meta name="robots" content="noindex"><title>', 1), encoding="utf-8")


def load(week="week.json", inc="incidents.json"):
    J = lambda n: json.loads((ROOT / "data" / n).read_text(encoding="utf-8"))
    week, inc = J(week), J(inc)
    w = Window(inc["at"])
    return week, inc, w, merge(J("categories.json"), week, rows_of("services.csv"), rows_of("records.csv"), inc, w)


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    origin = opt("--origin", "https://sah3579-netizen.github.io/gojang")
    week, inc, w, data = load(opt("--week", "week.json"), opt("--incidents", "incidents.json"))
    f = ROOT / "data" / "said.json"
    said = read_said(json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}, week)
    f = ROOT / "data" / "pairs.json"
    s = Site(week, data, w, origin, opt("--base", urllib.parse.urlparse(origin).path), said, json.loads(f.read_text(encoding="utf-8")) if f.exists() else None)
    s.write(inc)
    if "--no-og" not in argv:
        import og
        og.draw(s, DIST / "og")
    print(len(s.pages), "쪽,", len(s.services), "서비스,", w.label)
    return s


if __name__ == "__main__":
    main(sys.argv[1:])
