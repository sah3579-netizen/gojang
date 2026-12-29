"""받아 둔 AI 추천(data/week.json)과 우리가 센 고장 이야기(data/counts.csv)를 합쳐 dist/에 사이트를 만든다.

    python3 build.py                     # 진짜 자료
    python3 build.py --sample            # 키 없이 견본으로 모양만 보기
    python3 build.py --origin https://아이디.github.io/gojang
"""
import csv
import datetime as dt
import html
import json
import pathlib
import re
import shutil
import sys
import urllib.parse

ROOT = pathlib.Path(__file__).parent
DIST = ROOT / "dist"
GR = "https://www.genrank.com/ko-kr"
NAME = "그거, 고장 안 나요?"
TOP = 8          # 품목마다 AI가 많이 부른 제품을 몇 개까지 보일지
e = html.escape


def norm(s):
    return re.sub(r"[^0-9a-z가-힣]", "", s.lower())


def md(day):
    d = dt.date.fromisoformat(day)
    return f"{d.month}월 {d.day}일"


def comma(n):
    return f"{n:,}"


def fmt(r):
    return "0" if r == 0 else (f"{r:.1f}" if r < 9.95 else f"{r:.0f}")


# ---------- 자료 합치기 ----------
def read_counts():
    out = []
    for r in csv.DictReader((ROOT / "data/counts.csv").read_text(encoding="utf-8").splitlines()):
        p = {k: r[k] for k in ("category", "id", "name", "store", "ask", "counted_on")}
        for k in ("reviews", "low", "read", "broken"):
            p[k] = int(r[k])
        assert p["read"] <= p["low"] <= p["reviews"] and p["broken"] <= p["read"], p["id"]
        p["match"] = [norm(x) for x in r["match"].split("|")]
        p["kinds"] = []
        for k in filter(None, r["kinds"].split("|")):
            a, _, b = k.partition(":")
            p["kinds"].append({"t": a, "n": int(b) if b else None})
        # 후기 1,000개에 몇 개: 낮은 별점 후기를 다 못 읽었으면 읽은 만큼에서 어림
        p["all_read"] = p["read"] == p["low"]
        p["rate"] = p["broken"] * p["low"] / p["read"] / p["reviews"] * 1000
        out.append(p)
    return out


def merge(cats, week, counts):
    """품목마다: AI가 부른 횟수 순서로, 우리가 센 제품과 아직 못 센 제품."""
    data = []
    for c in cats:
        w = week["categories"].get(c["key"], {"questions": []})
        mine = [p for p in counts if p["category"] == c["key"]]
        answers = sum(q["answers"] for q in w["questions"])
        rows = {}
        for q in w["questions"]:
            for x in q["names"]:
                hit = next((p for p in mine if norm(x["name"]) in p["match"]), None)
                k = hit["id"] if hit else "x-" + norm(x["name"])
                r = rows.setdefault(k, {"p": hit, "name": hit["name"] if hit else x["name"], "slug": x["slug"], "n": 0, "best": 0})
                r["n"] += x["n"]
                if x["n"] > r["best"]:
                    r["best"], r["slug"] = x["n"], x["slug"]
        ranked = sorted(rows.values(), key=lambda r: (-r["n"], r["name"]))
        show = [r for r in ranked if r["p"]]
        wait = [r for r in ranked if not r["p"]][: max(3, TOP - len(show))]
        show = sorted(show + wait, key=lambda r: (-r["n"], r["name"]))
        silent = [p for p in mine if p["id"] not in rows]   # 셌지만 AI 답에는 안 나온 제품
        data.append({**c, "answers": answers, "qs": w["questions"], "rows": show, "silent": silent, "all": len(rows)})
    return data


# ---------- 글 ----------
def facts(c):
    out = []
    rows = c["rows"]
    if not rows:
        return out
    a = rows[0]
    s = f"AI가 가장 많이 부른 제품은 {a['name']}(답 {c['answers']}개 중 {a['n']}개)예요. "
    s += f"후기 1,000개에 고장 이야기는 {fmt(a['p']['rate'])}개였어요." if a["p"] else "고장 이야기는 아직 못 셌어요."
    out.append(s)
    done = [r for r in rows if r["p"]]
    zero = [r for r in done if r["p"]["broken"] == 0]
    if len(done) >= 2:
        top = done[0]
        less = sorted((r for r in done[1:] if r["p"]["rate"] < top["p"]["rate"]), key=lambda r: r["p"]["rate"])
        if len(zero) >= 2:
            small = min(r["p"]["reviews"] for r in zero)
            out.append(f"센 제품 {len(done)}개 가운데 {len(zero)}개는 읽은 후기에 고장 이야기가 하나도 없었어요." + (f" 다만 후기가 {comma(small)}개뿐인 제품도 있어 더 지켜봐야 해요." if small < 1000 else ""))
        elif less:
            b = less[0]
            out.append(f"{top['name']}보다 덜 불렸는데 고장 이야기는 더 적은 제품이 {len(less)}개 있어요. 가장 적은 제품은 {b['name']}(1,000개에\u00a0{fmt(b['p']['rate'])}개)예요.")
        else:
            out.append(f"센 제품 {len(done)}개 가운데 가장 많이 불린 {top['name']}의 고장 이야기가 가장 적었어요({fmt(top['p']['rate'])}개).")
        worst = max(done, key=lambda r: r["p"]["rate"])
        if worst["p"]["rate"] >= 2:
            out.append(f"고장 이야기가 가장 많은 제품은 {worst['name']}({fmt(worst['p']['rate'])}개)인데, 이 제품도 AI 답 {worst['n']}개에 나왔어요.")
    if c["silent"]:
        q = min(c["silent"], key=lambda p: (p["rate"], -p["reviews"]))
        if done and q["rate"] < done[0]["p"]["rate"]:
            out.append(f"AI 답에는 한 번도 안 나왔지만 고장 이야기가 적은 제품도 있어요. {q['name']}(후기 {comma(q['reviews'])}개, 1,000개에\u00a0{fmt(q['rate'])}개)예요.")
    # 괄호 뒤와 제품 번호의 붙임표에서 줄이 갈리지 않게
    return [re.sub(r"(?<=[A-Za-z0-9])-(?=[A-Za-z0-9])", "-\u2060", s).replace(")예요", ")\u2060예요") for s in out]


def how_read(p):
    if p["all_read"]:
        return f"별 1개와 2개 후기 {comma(p['low'])}개를 모두 읽었어요"
    return f"별 1개와 2개 후기 {comma(p['low'])}개 가운데 {p['read']}개를 읽고 어림했어요"


def ask_ai(p):
    k = ", ".join(x["t"] for x in p["kinds"][:2])
    seen = f"산 사람들 후기에 '{k}' 같은 고장 이야기가 있던데, " if k else ""
    return f"{p['name']} 살까 해. {seen}무상 수리 기간과 접수 방법을 알려 주고, 이런 고장이 덜한 다른 제품도 골라 줘. 모르면 모른다고 해 줘."


# ---------- 조각 ----------
def ticks(n, total):
    if not total:
        return ""
    k = min(total, 24)
    on = round(n / total * k)
    return '<span class="ticks" aria-hidden="true">' + "".join(f'<i{" class=on" if i < on else ""}></i>' for i in range(k)) + "</span>"


def spots(rate, seed, cols=50, rows=20):
    """빨간 점 자리. 같은 제품은 늘 같은 자리. 큰 그림은 50x20, 얇은 띠는 100x10, 둘 다 천 개."""
    import random
    rnd = random.Random(seed)
    k = min(round(rate), 60)
    cells = []
    while len(cells) < k:
        c = (rnd.randrange(1, cols - 1), rnd.randrange(1, rows - 1))
        if all(abs(c[0] - x) + abs(c[1] - y) > (cols // 10 if k < 20 else 2) for x, y in cells):
            cells.append(c)
    return cells


def dots(rate, seed, cls="", label=""):
    w, h = (100, 10) if cls == "thin" else (50, 20)
    red = "".join(f'<i style="left:{(x + .5) * 100 / w:.1f}%;top:{(y + .5) * 100 / h:.1f}%"></i>' for x, y in spots(rate or 0, seed, w, h))
    return f'<div class="dots {cls}{" blank" if rate is None else ""}" role="img" aria-label="{e(label)}">{red}</div>'


def head(title, desc, path, og, origin):
    url = origin + path
    return (f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{e(title)}</title><meta name=\"description\" content=\"{e(desc)}\"><link rel=\"canonical\" href=\"{e(url)}\">"
            f'<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">'
            f'<meta property="og:url" content="{e(url)}"><meta property="og:image" content="{e(origin)}/og/{og}.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#ffffff">')


class Site:
    def __init__(self, week, data, origin, base):
        self.w, self.data, self.origin, self.base = week, data, origin.rstrip("/"), base.rstrip("/")
        self.pages = []

    def u(self, p):
        return self.base + p

    def period(self):
        return f"{md(self.w['from'])}~{md(self.w['to'])} 네 주" if self.w.get("from") else ""

    def src(self, c):
        q = " · ".join(f'<a href="{GR}/q/{urllib.parse.quote(x["slug"])}" rel="noopener">{e(x["text"])}</a>' for x in c["qs"])
        return f'<p class="src">물은 말: {q}<br>AI 여섯 곳, {self.period()}, 답 {c["answers"]}개. 출처: <a href="{GR}/c/{c["genrank_category"]}" rel="noopener">GenRank.com</a></p>'

    def page(self, path, title, desc, body, og="home", data=None, cls=""):
        nav = f'<header class="top"><a class="logo" href="{self.u("/")}">{NAME}</a><nav><a href="{self.u("/facts/")}">알게 된 것</a><a href="{self.u("/how/")}">세는 법</a></nav></header>'
        note = '<p class="sample">모양을 보려고 만든 시안이에요. AI가 부른 횟수는 시험용이에요.</p>' if self.w.get("sample") else ""
        stale = f'<p class="stale" id="stale" hidden>새 주 자료를 아직 못 받았어요. {md(self.w["to"])}에 시작한 주까지의 자료로 보여 드려요.</p>'
        foot = (f'<footer><p>고장 이야기는 후기에 적힌 수예요. 고장률도, 품질 순위도 아니에요. 광고와 제휴 링크는 없어요.</p>'
                f'<p>추천 이름과 횟수 출처: <a href="{GR}" rel="noopener">GenRank.com</a>, {self.period()}</p>'
                f'<p>숫자가 다르면 <a href="https://github.com/sah3579-netizen/gojang/issues/new?title={urllib.parse.quote("숫자 고쳐 주세요: ")}" rel="noopener">알려 주세요</a>. 다시 세고 고친 날을 적을게요.</p></footer>')
        blob = f'<script type="application/json" id="d">{json.dumps(data, ensure_ascii=False).replace("</", "<\\/")}</script>' if data else ""
        doc = (head(title, desc, path, og, self.origin) + f'<link rel="stylesheet" href="{self.u("/static/style.css")}"></head>'
               f'<body class="{cls}" data-week="{self.w["to"]}">{note}{nav}{stale}<main>{body}</main>{foot}{blob}<script src="{self.u("/static/app.js")}" defer></script></body></html>')
        f = DIST / path.strip("/") / "index.html"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(doc, encoding="utf-8")
        self.pages.append(path)

    # 화면에서 쓰는 자료 한 벌
    def beside(self, c, r):
        """많이 불린 것과 고장 이야기를 나란히 본 한 줄. 둘 가운데 하나라도 없으면 나올 수 없는 문장."""
        done = [x for x in c["rows"] if x["p"] and x["p"]["id"] != r["p"]["id"]]
        if not r["n"]:
            more = [x for x in done if x["p"]["rate"] > r["p"]["rate"]]
            return f"AI는 한 번도 안 불렀지만, AI가 부른 제품 {len(more)}개보다 고장 이야기가 적어요." if more else ""
        under = [x for x in done if x["n"] < r["n"] and x["p"]["rate"] < r["p"]["rate"]]
        if under:
            return f"이보다 덜 불렸는데 고장 이야기는 더 적은 {c['name']}가 {len(under)}개 있어요."
        return f"비슷하게 불리거나 덜 불린 {c['name']} 가운데 이보다 고장 이야기가 적은 것은 없었어요." if done else ""

    def pack(self, c, r):
        p = r["p"]
        d = {"name": r["name"], "n": r["n"], "total": c["answers"], "gr": f'{GR}/e/{urllib.parse.quote(r["slug"])}' if r.get("slug") else None}
        if p:
            d.update(rate=round(p["rate"], 2), spots=spots(p["rate"], p["id"]), reviews=p["reviews"], how=how_read(p), on=md(p["counted_on"]), side=self.beside(c, r), ask=p["ask"], ai=ask_ai(p),
                     kinds=[{"t": k["t"], "r": round(k["n"] * p["low"] / p["read"] / p["reviews"] * 1000, 1) if k["n"] else None} for k in p["kinds"]],
                     url=self.u(f'/{c["key"]}/{p["id"]}/'))
        return d

    def play(self, first, tabs="", pick=""):
        p = first["p"]
        c = first["c"]
        return (f'<section class="play" id="play">{tabs}{pick}'
                f'<p class="ai" id="ai">{ticks(first["n"], c["answers"])}<span>AI 답 {c["answers"]}개 중 <b>{first["n"]}개</b>가 부른 제품</span></p>'
                f'{dots(0, "guess", "big", "후기 1,000개를 점으로 깐 그림")}'
                f'<div id="guess"><p class="q">산 사람 후기 1,000개를 점으로 깔았어요.<br><b>고장 이야기는 몇 개일까요?</b></p>'
                f'<div class="slide"><input type="range" id="g" min="0" max="50" value="10" aria-label="고장 이야기가 몇 개일지 어림"><output id="gv">10개</output></div>'
                f'<button class="go" id="open">세어 보기</button></div>'
                f'<div id="answer" hidden aria-live="polite"></div></section>')

    # ---------- 화면 ----------
    def home(self):
        cats = [c for c in self.data if any(r["p"] for r in c["rows"])]
        first = cats[0]
        r0 = next(r for r in first["rows"] if r["p"])
        tabs = '<div class="tabs" role="tablist" aria-label="품목">' + "".join(
            f'<button role="tab" aria-selected="{"true" if i == 0 else "false"}" data-c="{i}">{e(c["name"])}</button>' for i, c in enumerate(cats)) + "</div>"
        opts = "".join(f'<option value="{i}">{e(r["name"])}</option>' for i, r in enumerate([r for r in first["rows"] if r["p"]]))
        pick = f'<label class="pick"><select id="p" aria-label="제품">{opts}</select></label>'
        body = f'<h1>그거, <br><b>고장</b> 안 나요?</h1><p class="lead">AI가 골라 준 가전, 결제하기 전에 1분만요.</p>'
        body += self.play({**r0, "c": first}, tabs, pick)
        body += '<section class="wide"><h2>AI가 많이 부른 만큼 고장도 적을까?</h2>'
        body += '<p class="legend"><i class="sq"></i>AI가 이름을 부른 답 <i class="rd"></i>후기 1,000개 가운데 고장 이야기</p>'
        for i, c in enumerate(cats):
            body += f'<div data-list="{i}"><h3>{e(c["name"])}</h3>' + self.rows(c, limit=5) + f'<p class="more"><a href="{self.u("/" + c["key"] + "/")}">{e(c["name"])} 모두 보기</a></p></div>'
        body += "</section>"
        body += '<div class="two"><section><h2>이번 주에 알게 된 것</h2><ul class="facts">' + "".join(f'<li><span class="k">{e(c["name"])}</span>{e(f)}</li>' for c in cats for f in facts(c)[1:2]) + f'</ul><p class="more"><a href="{self.u("/facts/")}">근거까지 보기</a></p></section>'
        body += self.queue(cats) + "</div>"
        data = {"cats": [{"name": c["name"], "url": self.u("/" + c["key"] + "/"), "items": [self.pack(c, r) for r in c["rows"] if r["p"]]} for c in cats]}
        n = sum(1 for c in self.data for r in c["rows"] if r["p"])
        self.page("/", f"{NAME} AI가 추천한 가전, 산 사람 후기에서 고장만 셌어요",
                  f"AI 여섯 곳이 많이 추천한 가전 {n}개를 골라, 구매 후기 1,000개에 고장 이야기가 몇 개인지 세었어요. 먼저 맞혀 보고 확인하세요.", body, "home", data, "home")

    def rows(self, c, limit=None):
        out = '<ol class="rows">'
        for r in c["rows"][:limit]:
            p = r["p"]
            nm = f'<a href="{self.u("/" + c["key"] + "/" + p["id"] + "/")}">{e(r["name"])}</a>' if p else e(r["name"])
            gr = f'<a class="gr" href="{GR}/e/{urllib.parse.quote(r["slug"])}" rel="noopener" aria-label="{e(r["name"])} GenRank.com에서 보기">GenRank</a>'
            res = f'<b class="num">{fmt(p["rate"])}<i>개</i></b>' if p else '<b class="num wait">셀 차례</b>'
            strip = dots(p["rate"], p["id"], "thin", fmt(p["rate"]) + "개") if p else ""
            out += (f'<li><p class="nm">{nm}</p><p class="ai">{ticks(r["n"], c["answers"])}<span>{r["n"]}/{c["answers"]}</span>{"<span>후기 " + comma(p["reviews"]) + "개</span>" if p else ""}{gr}</p>'
                    f'{strip}{res}</li>')
        return out + "</ol>"

    def queue(self, cats):
        q = sorted(((r["n"] / max(c["answers"], 1), r, c) for c in cats for r in c["rows"] if not r["p"]), key=lambda x: -x[0])[:6]
        if not q:
            return ""
        li = "".join(f'<li>{e(r["name"])} <span>{e(c["name"])}, AI 답 {c["answers"]}개 중 {r["n"]}개</span></li>' for _, r, c in q)
        return (f'<section><h2>다음에 셀 제품</h2><p>AI가 많이 부른 순서로 세요. 사려는 제품이 없으면 이름을 남겨 주세요.</p><ol class="queue">{li}</ol>'
                f'<a class="line" href="https://github.com/sah3579-netizen/gojang/issues/new?title={urllib.parse.quote("이 제품 세어 주세요: ")}" rel="noopener">제품 이름 남기기</a></section>')

    def category(self, c):
        body = f'<h1 class="sm">AI가 추천한 {e(c["name"])},<br><b>고장</b> 이야기는?</h1>'
        if not c["rows"]:
            body += '<p class="empty">이 품목은 이번 주 AI 답을 아직 못 받았어요. 다음 주에 다시 볼게요.</p>'
        else:
            body += '<ul class="facts">' + "".join(f"<li>{e(f)}</li>" for f in facts(c)) + "</ul>"
            body += '<p class="legend"><i class="sq"></i>AI가 이름을 부른 답 <i class="rd"></i>후기 1,000개 가운데 고장 이야기</p>' + self.rows(c)
            if c["silent"]:
                body += '<h2>AI 답에는 안 나온 제품</h2><ol class="rows">' + "".join(
                    f'<li><p class="nm"><a href="{self.u("/" + c["key"] + "/" + p["id"] + "/")}">{e(p["name"])}</a></p>{dots(p["rate"], p["id"], "thin", fmt(p["rate"]) + "개")}<b class="num">{fmt(p["rate"])}<i>개</i></b></li>' for p in c["silent"]) + "</ol>"
            body += self.src(c)
        done = sum(1 for r in c["rows"] if r["p"]) + len(c["silent"])
        self.page(f'/{c["key"]}/', f'{c["name"]} 고장 후기, AI가 추천한 제품끼리 세어 봤어요', (facts(c) or [f'{c["name"]} {done}개의 고장 이야기를 셌어요.'])[-1][:110], body, c["key"], cls="cat")

    def product(self, c, r):
        p = r["p"]
        body = f'<p class="crumb"><a href="{self.u("/" + c["key"] + "/")}">{e(c["name"])}</a></p><h1 class="sm">{e(p["name"])},<br><b>고장</b> 안 나요?</h1>'
        body += self.play({**r, "c": c}) if r["n"] else self.play({**r, "c": c}).replace("가 부른 제품", "가 부름")
        k = "".join(f'<li>{e(x["t"])}{" " + str(x["n"]) + "개" if x["n"] else ""}</li>' for x in p["kinds"])
        body += (f'<details class="plain"><summary>맞히지 않고 바로 보기</summary><p>{e(p["name"])}은(는) 후기 {comma(p["reviews"])}개 가운데 1,000개에 <b>{fmt(p["rate"])}개</b>꼴로 고장 이야기가 있었어요.</p>'
                 + (f"<ul>{k}</ul>" if k else "<p>읽은 후기에는 고장 이야기가 없었어요.</p>") + "</details>").replace("은(는)", "")
        body += (f'<div class="two"><section class="care"><h2>샀다면, 무상 수리가 끝나기 전에</h2><p>산 날을 넣으면 끝나기 2주 전에 살펴볼 것을 달력에 넣어 드려요.</p>'
                 f'<div class="care-in"><label>산 날<input type="date" id="bought"></label><label>무상 기간<select id="yrs"><option value="1">1년</option><option value="2">2년</option><option value="3">3년</option></select></label></div>'
                 f'<button class="line" id="ics">달력에 넣기</button><p class="small">무상 기간은 보증서에 적힌 대로 골라 주세요.</p></section>')
        others = sorted([x for x in c["rows"] if x["p"] and x["p"]["id"] != p["id"] and x["p"]["rate"] < p["rate"]], key=lambda x: x["p"]["rate"])[:4]
        body += f'<section id="less"><h2>고장 이야기가 더 적은 {e(c["name"])}</h2>'
        if others:
            body += '<ul class="less">' + "".join(f'<li><a href="{self.u("/" + c["key"] + "/" + x["p"]["id"] + "/")}">{e(x["name"])}</a><b>{fmt(x["p"]["rate"])}개</b><span>AI 답 {x["n"]}개</span></li>' for x in others) + "</ul>"
        else:
            body += "<p>센 제품 가운데는 이보다 적은 것이 없어요.</p>"
        body += "</section></div>"
        gr = f'<a href="{GR}/e/{urllib.parse.quote(r["slug"])}" rel="noopener">GenRank.com에서 이 제품 보기</a>' if r.get("slug") else "이번 네 주 AI 답에는 나오지 않았어요"
        body += (f'<section><h2>이 숫자는 어떻게 나왔나</h2><table><tr><th>전체 후기</th><td>{comma(p["reviews"])}개</td></tr><tr><th>별 1개와 2개</th><td>{comma(p["low"])}개</td></tr>'
                 f'<tr><th>읽은 후기</th><td>{comma(p["read"])}개</td></tr><tr><th>고장 이야기</th><td>{comma(p["broken"])}개</td></tr><tr><th>센 날</th><td>{md(p["counted_on"])}</td></tr><tr><th>읽은 곳</th><td>{e(re.sub(r" [0-9]+$", "", p["store"]))}</td></tr></table>'
                 f'<p class="small">{how_read(p)}. <a href="{self.u("/how/")}">세는 법</a></p><p class="src">{gr}<br>{self.period()}, 답 {c["answers"]}개 중 {r["n"]}개</p></section>')
        data = {"one": self.pack(c, r), "cat": c["name"], "faults": [k["t"] for k in p["kinds"]]}
        self.page(f'/{c["key"]}/{p["id"]}/', f'{p["name"]} 고장 후기, 1,000개에 {fmt(p["rate"])}개',
                  f'{p["name"]} 구매 후기 {comma(p["reviews"])}개에서 고장 이야기만 셌어요. 1,000개에 {fmt(p["rate"])}개. ' + (f'많은 것은 {p["kinds"][0]["t"]}.' if p["kinds"] else "읽은 후기에는 고장 이야기가 없었어요."), body, p["id"], data, "prod")

    def facts_page(self):
        body = '<h1 class="sm">이번 주에<br>알게 된 것</h1><p class="lead">AI가 부른 횟수와 우리가 센 고장 이야기를 나란히 놓아야 보이는 것만 적어요.</p>'
        for c in self.data:
            f = facts(c)
            if f:
                body += f'<section><h2>{e(c["name"])}</h2><ul class="facts">' + "".join(f"<li>{e(x)}</li>" for x in f) + f"</ul>{self.src(c)}</section>"
        self.page("/facts/", f"이번 주에 알게 된 것 | {NAME}", "AI가 많이 추천한 가전과 고장 후기 수를 나란히 놓으니 보인 것들이에요.", body, "facts", cls="cat")

    def how(self):
        body = ('<h1 class="sm">이렇게 세요</h1><ol class="steps">'
                '<li><b>고르기</b> AI 여섯 곳의 네 주 답에서 많이 불린 제품부터 골라요.</li>'
                '<li><b>읽기</b> 그 제품을 파는 곳에서 별 1개와 2개 후기를 읽어요. 다 못 읽으면 몇 개를 읽었는지 적어요.</li>'
                '<li><b>가르기</b> 작동이 안 됨, 에러, 깨짐, 물이 샘처럼 물건이 고장 난 이야기만 세요. 냄새, 소음, 배송, 마음에 안 듦은 세지 않아요. 무엇을 고장으로 칠지는 사람이 정했고, 읽고 가르는 일은 AI(클로드)가 했어요.</li>'
                '<li><b>나누기</b> 전체 후기 수로 나눠 1,000개에 몇 개인지 적어요.</li></ol>'
                '<h2>이 숫자가 말하지 않는 것</h2><ul class="facts"><li>고장률이 아니에요. 고장 나도 후기를 안 쓰는 사람이 있고, 화가 나서 더 쓰는 사람도 있어요.</li><li>후기는 산 지 얼마 안 돼 쓴 것이 많아요. 몇 년 뒤 고장은 잘 안 보여요.</li><li>후기가 적은 제품은 0개라고 해도 덜 믿을 만해요.</li><li>AI가 많이 불렀다고 좋은 제품이라는 뜻도 아니에요.</li></ul>'
                '<h2>센 것 모두</h2><div class="scroll"><table class="all"><tr><th>제품</th><th>후기</th><th>별 1~2</th><th>읽음</th><th>고장</th><th>1,000개에</th><th>센 날</th></tr>')
        for c in self.data:
            for p in sorted([r["p"] for r in c["rows"] if r["p"]] + c["silent"], key=lambda p: p["name"]):
                body += f'<tr><td><a href="{self.u("/" + c["key"] + "/" + p["id"] + "/")}">{e(p["name"])}</a></td><td>{comma(p["reviews"])}</td><td>{comma(p["low"])}</td><td>{p["read"]}</td><td>{p["broken"]}</td><td>{fmt(p["rate"])}</td><td>{md(p["counted_on"])}</td></tr>'
        body += "</table></div>"
        self.page("/how/", f"세는 법 | {NAME}", "후기에서 고장 이야기를 어떻게 골라 세는지, 이 숫자로 알 수 없는 것은 무엇인지 적었어요.", body, "how", cls="cat")

    def write(self):
        if DIST.exists():
            shutil.rmtree(DIST)
        DIST.mkdir()
        shutil.copytree(ROOT / "static", DIST / "static")
        self.home()
        for c in self.data:
            self.category(c)
            for r in c["rows"]:
                if r["p"]:
                    self.product(c, r)
            for p in c["silent"]:
                self.product(c, {"p": p, "name": p["name"], "n": 0, "slug": None})
        self.facts_page()
        self.how()
        sm = "".join(f"<url><loc>{e(self.origin + p)}</loc><lastmod>{self.w['to']}</lastmod></url>" for p in self.pages)
        (DIST / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>', encoding="utf-8")
        (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {self.origin}/sitemap.xml\n", encoding="utf-8")
        nf = (DIST / "how/index.html").read_text(encoding="utf-8")
        nf = re.sub(r"<main>.*?</main>", f'<main><h1 class="sm">없는 쪽이에요</h1><p class="lead">주소가 바뀌었을 수 있어요.</p><a class="line" href="{self.u("/")}">첫 화면으로</a></main>', nf, flags=re.S)
        (DIST / "404.html").write_text(nf.replace("<title>", '<meta name="robots" content="noindex"><title>', 1), encoding="utf-8")


def main(argv):
    sample = "--sample" in argv
    origin = argv[argv.index("--origin") + 1] if "--origin" in argv else "https://sah3579-netizen.github.io/gojang"
    base = argv[argv.index("--base") + 1] if "--base" in argv else urllib.parse.urlparse(origin).path
    week = json.loads((ROOT / "data" / ("week.sample.json" if sample else "week.json")).read_text(encoding="utf-8"))
    cats = json.loads((ROOT / "data/categories.json").read_text(encoding="utf-8"))
    data = merge(cats, week, read_counts())
    s = Site(week, data, origin, base)
    s.write()
    if "--no-og" not in argv:
        import og
        og.draw(data, DIST / "og", fmt)
    print(len(s.pages), "쪽", "견본" if sample else "진짜 자료")
    return data


if __name__ == "__main__":
    main(sys.argv[1:])
