"""AI가 많이 추천한 물건(data/week.json, GenRank.com)에 다음 세일 날짜(data/dates.csv)를 이어 dist/에 사이트를 만든다.

    python3 build.py                                  # 오늘 날짜로
    python3 build.py --today 2026-12-29 --origin http://localhost:8000 --base ""

따로 열리는 주소마다 HTML 하나를 미리 만든다. 제목, 설명, 공유 그림은 쪽마다 다르고(app/address.py), 이름과 등수는 그 자료가 나온 GenRank.com 쪽 링크로 적는다(app/a_link.py의 source, cite).
    /                 home()       첫 화면. 이름마다 제품 쪽 /e/, 가격표 134장마다 질문 쪽 /q/
    /p/{물건}/        one()        GenRank.com 질문 하나에 한 쪽. 추천 이름 열 개마다 /e/, 잰 주는 cite()
    /b/{상표}/        brand()      상표 하나에 한 쪽. 그 상표의 제품마다 /e/
    /c/{갈래}/        group()      카테고리를 묶은 갈래. 카테고리마다 /c/
    /sale/{세일}/     sale()       세일 하나에 한 쪽. 그 세일에 나오는 AI 추천마다 /e/
    /now/             now_page()   지금 사면 아까운 것 모두. 하나마다 1위의 /e/, 그 질문의 /q/, 세일 날짜를 본 곳
    /month/{달}/  /week/  /said/  /how/
"""
import csv
import datetime as dt
import hashlib
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys
import urllib.parse

import guess
import when
from app import a_link, address
from words import ALSO, FAMILY, GROUP, MALLS, NUM, READ, SHOPS, SMALL, STORES, WIDE, ai, fold, ko, tidy

ROOT = pathlib.Path(__file__).parent
DIST = ROOT / "dist"
GR, of, source = a_link.SITE, a_link.page_of, a_link.source      # of("q", 질문): 그 자료가 나온 GenRank.com 쪽
NAME = "그거 곧 세일해요"
KST = dt.timezone(dt.timedelta(hours=9))
DAY = dt.timedelta(days=1)
LIM = 30            # 이 안에 세일하면 "참아요", 더 멀면 "그냥 사도 돼요"
TOP = 5             # 1위가 아니어도 이 등수 안에 세일하는 것이 있으면 노란 가격표
WEEK = 7
READER = '<svg class="rd" viewBox="0 0 34 40" aria-hidden="true"><path d="M5 1h24l4 4v30l-4 4H5l-4-4V5z"/><path class="s" d="M7 8h20v9H7z"/><path class="k" d="M9 24h3m5 0h3m5 0h1M9 30h3m5 0h3m5 0h1"/></svg>'      # 우리가 그린 결제기
SCISSORS = '<svg class="sc" viewBox="0 0 28 28" aria-hidden="true"><g><path d="M2 8.6 18 16.1"/><circle cx="21.7" cy="18.6" r="3.9"/></g><g><path d="M2 19.4 18 11.9"/><circle cx="21.7" cy="9.4" r="3.9"/></g></svg>'      # 우리가 그린 가위
e = html.escape


def rows(name):
    return list(csv.DictReader((ROOT / "data" / name).read_text(encoding="utf-8").splitlines()))


def js(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def num(d):
    """1970년부터 센 날수. when.js가 쓰는 날짜"""
    return d and (d - dt.date(1970, 1, 1)).days


class Site:
    # ---------- 쪽 하나 만들기 ----------
    def page(self, path, title, desc, body, og="home", ld=None, js_=("send.js", "page.js"), cls="", card=None):
        if card:
            og = path.strip("/").replace("/", "-")
            self.cards[og] = card
        d = DIST / path.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        body = re.sub(r"(\d월) (?=\d)", "\\1\u00a0", body)              # "1월"과 "14일"이 두 줄로 갈라지지 않게
        nav = "".join(f'<a href="{self.u(p)}"{" aria-current=page" if p == path else ""}>{t}</a>' for p, t in (("/week/", "이번 주"), ("/b/", "상표"), ("/sale/", "세일 달력")))
        (d / "index.html").write_text(
            f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{address.tags(self.origin + path, title, desc, f"{self.origin}/og/{og}.png")}'
            f'<meta name="theme-color" content="#ffffff"><link rel="icon" href="{self.u("/icon-192.png")}"><link rel="apple-touch-icon" href="{self.u("/icon-192.png")}"><link rel="manifest" href="{self.u("/manifest.webmanifest")}">'
            f'<link rel="preload" href="{self.u("/static/g800.woff2")}" as="font" type="font/woff2" crossorigin><link rel="preload" href="{self.u("/static/g500.woff2")}" as="font" type="font/woff2" crossorigin><link rel="stylesheet" href="{self.file("design.css")}"><style>{self.base_css}</style>'
            + (f'<script type="application/ld+json">{js(ld)}</script>' if ld else "")
            + f'</head><body class="{cls}"><header class="top in"><a class="logo" href="{self.u("/")}">{NAME}</a><nav>{nav}</nav></header>{self.band()}<main>{body}</main>'
            f'<footer class="in"><p>추천 차례의 출처: <a href="{GR}">GenRank.com</a> {self.span()}. 날마다 새벽에 새로 만들어요. 광고나 제휴 링크는 없어요. <a class="nb" href="{self.u("/how/")}">날짜 보는 법</a></p></footer>'
            f'<script>const BASE="{(self.at.count("/") - 1) * "../" + "." if self.rel else self.base}",TAIL="{'index.html' if self.rel else ''}",BUILT="{'' if self.rel else self.x}"</script><script src="{self.file("when.js")}"></script><script src="{self.file("alert.js")}"></script>' + "".join(f'<script src="{self.file(f)}"></script>' for f in js_) + "</body></html>", encoding="utf-8")
        self.pages.append(path)

    def one(self, i):
        self.at = f'/p/{i["id"]}/'
        s = i["s"]
        S = self.sales.get(s)
        li = "".join(f'<li><b>{n}</b><span><a href="{of("e", x["slug"])}">{e(x["name"])}</a><small>{self.said_by(x, i)}</small></span>{self.chip(x["sale"])}</li>' for n, x in enumerate(i["names"], 1))
        q = of("q", i["slug"]) if i["slug"] else of("c", i["category"])
        c = (self.said.get("q") or {}).get(i["slug"])
        hush = f' 이번 주 AI가 이 말에 준 답 {c[0]}개 가운데 세일 날을 말한 답은 {"없었어요" if not c[2] else f"{c[2]}개예요"}.' if c and c[0] else ""
        st = self.strips(s)
        ans = self.answer(i)
        body = f"""<article class="in one"><p class="crumb"><a href="{self.u("/")}">‹ 다른 물건 보기</a></p><h1>{e(i["name"])}, 지금 살까요?</h1>
{self.big(s, self.short(i))}<p class="tip">AI {self.six}에게 <a href="{q}">“{e(i["ask"])}”</a>라고 물으면 <b>{e(when.jo(i["names"][0]["name"], chr(0) + "을", chr(0) + "를")).replace(chr(0), "</b>")} 가장 많이 추천해요. {self.streak(i)}</p>{self.tip(i)}{"" if s else f'<p class="tip">{self.mall(i["group"], "그래도 기다린다면 상표를 가리지 않는 가게 세일을 노려 보세요. 다음은")}</p>'}
<div class="go"{self.attr(s)} data-n="{e(S["name"] if S else "")}" data-i="{e(i["name"])}" data-w="{e(i["names"][0]["name"])}" data-f="sale.ics" data-u="{e(S["url"] if S else "")}"><button id="cal" type="button">알림 받기</button><button id="tell" type="button">단톡방에 알리기</button></div><p id="msg" role="status"></p>
{self.proof(i)}{self.cut(s)}<h2>AI가 많이 추천한 차례</h2>{self.cite(q, i["name"])}<ol class="rk">{li}</ol>
<p class="small">차례는 답 앞쪽에 나올수록 높게 친 점수로 매겨요. 그래서 나온 횟수의 차례와 조금 달라요.{hush}{f' <a href="{of("c", i["category"])}">{e(self.cat[i["category"]])} 순위 더 보기</a>' if i["category"] in self.cat else ""}</p>{self.by(i)}{self.kin(i)}
{f"<h2>{e(S['name'])}, 해마다 이때였어요</h2>{st}" if st else ""}
{f'''<p class="small"><a href="{self.u('/sale/' + s + '/')}">{e(S['name'])} 더 보기</a>. {e(S['what'])}{"" if S['what'].endswith("요") else " 할인이에요"}.{" " + e(S['who']) + "." if S['who'] else ""} 날짜 출처: {self.sources(s)}</p>''' if S else ""}
{f'<p class="small">{self.mall(i["group"])}</p>' if s and s not in MALLS else ""}{self.others(i)}</article>"""
        self.page(f'/p/{i["id"]}/', f'{i["name"]} 세일 언제? {when.big(self.nxt(s), self.x, "", "", LIM)[1]} {when.big(self.nxt(s), self.x, "", "", LIM)[2]} | {NAME}', ans, body, og="p-" + i["id"],
                  ld={"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": f'{i["name"]} 세일은 언제 하나요?', "acceptedAnswer": {"@type": "Answer", "text": ans}}]})

    # ---------- 자료 읽기 ----------
    def __init__(self, today, origin, base, rel=False):
        self.x, self.origin, self.base, self.rel, self.at = today, origin.rstrip("/"), base.rstrip("/"), rel, "/"
        f = ROOT / "data/said.json"
        self.said = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        self.week = tidy(json.loads((ROOT / "data/week.json").read_text(encoding="utf-8")))
        f = ROOT / "data/paste.json"
        self.tried = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        self.sales = {r["id"]: r for r in rows("sales.csv")}
        cal = guess.calendar(today)
        self.cal = {k: cal.get(k, []) for k in self.sales}
        self.P = {k: [(s, t, h, w) for s, t, h, _, w in v if h != "지남"] for k, v in self.cal.items()}
        self.src, self.seen = {}, {}
        for r in rows("dates.csv"):
            self.src.setdefault(r["sale"], []).append(r["source"])
            self.seen[r["sale"]] = max(self.seen.get(r["sale"], ""), r["checked"])
        self.brands = [(r["sale"], re.compile(r["words"], re.I)) for r in rows("brands.csv") if r["sale"][0] != "!"]
        self.never = {r["sale"][1:]: re.compile(r["words"], re.I) for r in rows("brands.csv") if r["sale"][0] == "!"}
        self.link()
        self.ais = self.week.get("ais") or []
        self.of, self.six = len(self.ais), NUM.get(len(self.ais), f"{len(self.ais)}곳")       # AI가 늘면 "여섯"도 저절로 바뀐다
        self.items = [i for i in map(self.item, rows("items.csv")) if i]
        self.kin_of = {i["id"]: self.kind(i) for i in self.items}
        self.makers = [m for m in map(self.maker, rows("makers.csv")) if len(m["in"]) > 1]
        self.cat = {r["key"]: r["name"] for r in rows("categories.csv")}       # GenRank.com 카테고리 쪽 이름
        self.pages, self.cards = [], {}       # cards: 공유 그림에 적을 말. og.py가 그린다
        css = re.sub(r"/\*.*?\*/", "", (ROOT / "app/base.css").read_text(encoding="utf-8"), flags=re.S)
        self.base_css = "/* app/base.css: 휴대폰 320px부터 한 칸, 900px부터 두 칸 */" + re.sub(r"\s*([{};])\s*", r"\1", css).strip()      # 첫 화면의 바탕은 첫 HTML에 같이 보낸다

    # ---------- 자료 잇기 ----------
    def link(self):
        """상표와 세일을 잇는다. joins.csv는 "G마켓 설 빅세일에 로보락이 나왔다"처럼 기사에 이름이 적힌 것만 모은 표.
        제 세일이 없는 상표는 "=roborock"이라는 이름으로 부른다. 낱말만으로 헷갈리는 상표(여행 가방도 캐리어)는 brands.csv에 "="로 따로 적는다.
        self.go: {상표: 그 상표가 나오는 세일들}"""
        W = {r["key"]: r for r in rows("makers.csv")}
        self.joins = [dict(r, name=W[r["brand"]]["name"]) for r in rows("joins.csv")]
        at = lambda b: [j["sale"] for j in self.joins if j["brand"] == b]
        own = list(dict.fromkeys(s for s, _ in self.brands))
        self.go = {s: [s] * (s[0] != "=") + at(FAMILY.get(s, s).lstrip("=")) for s in own}
        have = {FAMILY.get(s, s).lstrip("=") for s in own}
        self.only = {"=" + b: W[b] for b in dict.fromkeys(j["brand"] for j in self.joins) if b not in have}
        self.go.update({b: at(b[1:]) for b in self.only})
        self.brands += [(b, re.compile(r["words"], re.I)) for b, r in self.only.items()]
        self.call = {W[b[1:]]["name"]: b for b in self.go if b[0] == "="}       # 이름이 상표 이름 그대로일 때

    def tie(self, item, name):
        """그 이름이 어느 상표인가. 아는 상표가 아니면 물건 줄에 정해 둔 세일(선크림은 올영세일).
        그 가게나 박람회에 안 나오는 것으로 아는 이름(brands.csv의 !줄)은 잇지 않는다"""
        own = next((s for s, w in self.brands if w.search(name)), "") or self.call.get(name, "")
        if own or not item["sale"]:
            return own
        return "" if item["sale"] in self.never and self.never[item["sale"]].search(name) else item["sale"]

    def near(self, b):
        """그 상표가 나오는 세일 가운데 가장 먼저 오는 것. 같은 날이면 제 세일"""
        return min(self.go.get(b, [b]), key=self.wait) if b else ""

    def who(self, item, name):
        return self.near(self.tie(item, name))

    def days(self, name):
        """그 이름이 나오는 다음 세일과, 거기까지 며칠인지. 아는 세일이 없으면 None"""
        s = self.who({"sale": ""}, name)
        return (self.wait(s), s) if self.nxt(s) else None

    def seen_at(self, b):
        """그 상표의 이름이 기사에 나온 가게 세일들, 가까운 것부터"""
        b = FAMILY.get(b, b).lstrip("=")
        return sorted((j for j in self.joins if j["brand"] == b), key=lambda j: self.wait(j["sale"]))

    def link_to(self, u):
        return f'<a href="{e(u)}">{e(urllib.parse.urlparse(u).netloc.replace("www.", ""))}</a>'

    def proof(self, i):
        """1위가 가게 세일에 이어져 있으면 그 근거를 적는다"""
        j = next((j for j in self.seen_at(i["names"][0]["tie"]) if j["sale"] == i["s"]), None)
        return f'<p class="small">{when.jo(j["name"], "은", "는")} {j["year"]}년 {e(self.full(j["sale"]))}에 나왔어요({self.link_to(j["source"])}). 나오는 제품은 해마다 달라요.</p>' if j else ""

    def item(self, r):
        q = next((self.week["questions"][s] for s in r["questions"].split("|") if s in self.week["questions"]), None) or self.week["questions"].get(r["category"])
        if not q or not q["names"]:
            return None
        self.no = getattr(self, "no", 0) + 1
        i = dict(r, no=self.no, ask=q["text"], slug=q.get("slug", ""), answers=q.get("answers"), was=q.get("was"), run=q.get("run"), over=q.get("over"), names=[dict(n, sale=self.who(r, n["name"]), tie=self.tie(r, n["name"]), ai=bin(n.get("ai", 0)).count("1")) for n in q["names"][:10]])
        i["s"] = i["names"][0]["sale"]
        i["by"] = [dict(b, ai=ai(b["ai"]), sale=self.who(r, b["name"])) for b in q.get("by", [])]
        return i

    def kind(self, i):
        """TV와 가성비 TV, 노트북과 업무용 노트북처럼 갈래가 같고 이름 끝이 같으면 한 물건으로 본다. 붙여 넣은 답이 무엇 이야기인지 셀 때 쓴다"""
        last = lambda x: x["name"].split(" ")[-1]
        same = [x for x in self.items if x["category"] == i["category"] and (i["name"].endswith(last(x)) or x["name"].endswith(last(i)))]
        return min(same, key=lambda x: (len(last(x)), x["no"]))["id"]

    def maker(self, r):
        """상표 하나: AI가 그 상표를 추천한 물건들과, 그 상표가 나오는 세일"""
        w = re.compile(r["words"], re.I)
        H = sorted(((n, i, x) for i in self.items for n, x in enumerate(i["names"], 1) if w.search(x["name"])), key=lambda h: (h[0], h[1]["no"]))
        c = {}
        for _, _, x in H:
            c[x["sale"]] = c.get(x["sale"], 0) + 1
        c.pop("", None)
        own = [self.near(b) for b in sorted((b for b in self.go if FAMILY.get(b, b).lstrip("=") == r["key"]), key=lambda b: b != r["key"])]
        s = min(own, key=self.wait) if own else max(c, key=c.get) if c else ""
        # 남의 세일(박람회, 올영세일)은 그 상표 이름의 절반은 거기 나와야 그 상표의 세일로 친다. 필립스 젖병 하나로 필립스를 베이비페어에 넣지 않는다
        return dict(r, re=w, s=s if s and (own or s not in SHOPS or c[s] * 2 >= len(H)) else "", **{"in": H})

    def nxt(self, s):
        return when.nxt(self.P.get(s, []), self.x) if s else None

    def wait(self, s):
        p = self.nxt(s)
        return when.left(p, self.x) if p else 9999

    def red(self, i, k):
        return bool(i["s"] and when.on(self.P[i["s"]], self.x + DAY * k))

    def alt(self, i, k):
        for n, x in enumerate(i["names"][1:TOP], 2):
            if x["sale"] and x["sale"] != i["s"] and when.on(self.P[x["sale"]], self.x + DAY * k):
                return n
        return 0

    def used(self):
        """첫 화면의 줄자에 나오는 세일: 물건의 다섯 등 안에 있는 것"""
        return {n["sale"] for i in self.items for n in i["names"][:TOP] if n["sale"]}

    def jump(self):
        """한 달 안에서 세일하는 1위가 가장 많이 늘어나는 날. 첫 화면은 이날에서 시작한다"""
        c = [sum(self.red(i, k) for i in self.items) for k in range(LIM + 1)]
        g = [(c[k] - c[k - 1], -k) for k in range(1, LIM + 1)]
        return -max(g)[1] if max(g)[0] > 0 else 0

    # ---------- 틀 ----------
    def u(self, p):
        """안쪽 주소. rel이면 어디에 올려도 열리게 지금 쪽에서 본 상대 주소로 쓴다"""
        if self.rel:
            return "../" * (self.at.count("/") - 1) + p.lstrip("/") + ("index.html" if p.endswith("/") else "")
        return self.base + p

    def file(self, n):
        return self.u(f"/static/{n}" if self.rel else f"/static/{n}?v={hashlib.sha1((DIST / 'static' / n).read_bytes()).hexdigest()[:8]}")

    def span(self):
        a, b = guess.day(self.week["from"]), guess.day(self.week["to"])
        return f"{when.md(a)}~{b.day}일 네 주" if a.month == b.month else f"{when.md(a)}~{when.md(b)} 네 주"

    def band(self):
        """새 주를 두 주 넘게 못 받았으면 맨 위에 띠로 알린다. 인터넷이 끊겼거나 화면이 묵었을 때는 page.js가 같은 띠에 적는다"""
        b = guess.day(self.week["to"])
        old = (self.x - b).days > 13
        return f'<p id="band" class="band" role="status"{"" if old else " hidden"}>{f"AI 추천 차례는 {when.md(b)} 자료예요. 그 뒤로 새 자료를 못 받았어요. 세일 날짜는 오늘 것이에요." if old else ""}</p>'

    def attr(self, s):
        """화면을 연 날에 맞춰 page.js가 다시 쓸 수 있게 날짜를 그대로 붙여 둔다"""
        return f" data-p='{js([[str(a), b and str(b), h] + ([w] if w else []) for a, b, h, w in self.P.get(s, [])])}'"

    def chip(self, s):
        c, t = when.chip(self.nxt(s), self.x)
        return f'<em class="chip {c}"{self.attr(s)}>{t}</em>'

    def big(self, s, who, sale=False):
        n = self.sales[s]["name"] if s else ""
        c, a, b, t = when.sale(self.nxt(s), self.x, n) if sale else when.big(self.nxt(s), self.x, n, who, LIM)
        return f'<div class="big {c}{" sale" if sale else ""}"{self.attr(s)} data-n="{e(n)}" data-w="{e(who)}"><b>{a}<br>{b}</b><span>{t}</span></div>'

    # ---------- 첫 화면 ----------
    def short(self, i):
        """1위 이름을 가격표에 들어갈 만큼 짧게: 제 상표의 세일이면 회사, 아니면 이름의 첫 낱말(로마자는 읽는 대로)"""
        s, n = i["names"][0]["sale"], i["names"][0]["name"]
        if s and s not in SHOPS and s != i["sale"]:
            return self.sales[s]["shop"].replace("전자", "")
        return next((k for w, k in READ.items() if n.lower().startswith(w)), None) or n.split(" ")[0].split("(")[0]

    def tile(self, i, k):
        """가격표 한 장: 물건, 언제 세일하는지, 어느 상표인지. 누르면 물건 쪽으로, 상표를 누르면 GenRank.com의 그 순위로 간다"""
        on, t = when.label(self.P.get(i["s"], []), self.x, k)
        n = 0 if on else self.alt(i, k)
        return (f'<div class="t {"on" if on else "sub" if n else ""}" id="t-{i["id"]}" data-g="{e(i["group"])}"><a class="tl" href="{self.u("/p/" + i["id"] + "/")}"><b>{e(i["name"])}</b></a>'
                f'<em>{f"{n}위가 세일" if n else t}</em>{source(*(("q", i["slug"]) if i["slug"] else ("c", i["category"])), self.short(i), "gk", f"GenRank {i['name']} 1위")}</div>')

    def tags(self, L, k):
        """안쪽 쪽의 가격표 여러 장. 절반 넘게 세일이면 빨강을 한 단계 낮춘다: 다 빨가면 아무것도 눈에 안 띈다"""
        t = [self.tile(x, k) for x in L]
        return f'<div class="also{" calm" if sum(x.startswith('<div class="t on"') for x in t) * 2 > len(t) else ""}">{"".join(t)}</div>'

    def tries(self):
        """답이 없는 사람이 눌러 볼 보기 셋. 화면이 하는 그대로 붙여 넣어 보고, 처음 보이는 보기와도 서로와도 다른 답(지금 세일, 어림한 때, 그냥 사도 돼요)이 나오는 것으로 고른다"""
        first = self.sample()[0]
        L = [first] + [i for i in self.items if i is not first]
        text = lambda i: i["ask"] + "\n" + "\n".join(f"{n}. {x['name']}" for n, x in enumerate(self.three(i), 1))
        node = shutil.which("node")
        kinds = self.run('const P=require(process.argv[2]);R(A.map(t=>{const F=P.find(t,N).map(o=>({say:o.say,sale:o.sale||"",...(o.hit?{no:o.hit.no,item:o.hit.item,slug:o.hit.slug,ai:o.hit.ai}:{}),top:o.top}));return F.length===3?(t=>t[0]==="soon"&&/무렵/.test(t[3])?"wide":t[0])(S.tag(F,D,T)):""}))', [text(i) for i in L]) if node else ["x"] * len(L)
        out, seen = [], {kinds[0]}
        for i, k in zip(L[1:], kinds[1:]):
            if k and k not in seen and " long" not in k:
                out.append({"n": i["name"], "t": text(i)})
                seen.add(k)
        return out[:3]

    def run(self, code, A):
        """화면에서 쓰는 see.js와 find.js를 node로 그대로 부른다. A: 넘길 것, R(…): 돌려줄 것"""
        D = dict(self.words(), **self.hush(), base=".." if self.rel else self.base, tail="index.html" if self.rel else "", things={i["id"]: i["name"] for i in self.items}, from_=self.span(), kin=self.kin_of, qs={i["id"]: of("q", i["slug"]) if i["slug"] else of("c", i["category"]) for i in self.items})
        D["sales"] = {s: dict(S, p=[[num(a), num(b), h] + ([w] if w else []) for a, b, h, w in self.P[s]]) for s, S in D["sales"].items()}
        js_ = 'const S=require(process.argv[1]);let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{const [A,D,T,N]=JSON.parse(s),R=x=>console.log(JSON.stringify(x));' + code + "})"
        r = subprocess.run([shutil.which("node"), "-e", js_, str(ROOT / "app/see.js"), str(ROOT / "app/find.js"), str(ROOT / "app/again.js")], input=json.dumps([A, D, num(self.x), self.known()]), capture_output=True, text=True, check=True)
        return json.loads(r.stdout)

    def three(self, i):
        """보기로 쓸 이름 셋. "애플 워치 SE 3" 옆의 "애플 워치"처럼 이미 고른 이름과 겹치는 것은 건너뛴다"""
        L = []
        for n in i["names"]:
            f = re.sub(r"\s", "", n["name"]).lower()
            if len(L) < 3 and not any(f in x or x in f for x in (re.sub(r"\s", "", y["name"]).lower() for y in L)):
                L.append(n)
        return L if len(L) == 3 else i["names"][:3]

    def sample(self):
        """첫 화면의 보기: 물건 하나와 AI가 많이 추천한 셋, 1위를 며칠 참을지. 며칠 참으라고 하는 곳이니 무엇보다 1위가 아직 세일 전이고(밤을 넘겨 열어도 그대로이게 모레부터) 3주 안에 세일하는 것.
        그 가운데 셋의 가격표가 서로 다르고(곧, 지금, 멀리), 누구나 되는 세일이고, 날짜를 정확히 알고, 이름이 짧고, 이번에 1위가 바뀐 물건. 같으면 많이 찾는 것부터"""
        best = None
        for n, i in enumerate(self.items[:40]):
            L = self.three(i)
            w, p, c = self.wait(L[0]["sale"]), self.nxt(L[0]["sale"]), [when.hang(self.nxt(x["sale"]), self.x)[0] for x in L]
            key = (1 < w < 22, "no" not in c, len(set(c)) > 1, not any(x["sale"] and self.sales[x["sale"]]["who"] for x in L), w < 22 and p[2] != "무렵", max(len(x["name"]) for x in L) < 16, bool(i["was"]), -n)
            if not best or key > best[0]:
                best = (key, i, L, w if w <= LIM else 0)      # see.js의 best와 같은 날
        return best[1:]

    def draw(self, L):
        """보기의 큰 가격표와 줄들. 화면에서 쓰는 app/see.js를 그대로 부른다. node가 없으면 이름만 적어 두고 화면에서 그린다"""
        if not shutil.which("node"):
            return "", "", "".join(f'<li><b>{e(o["say"])}</b></li>' for o in L)
        return self.run("R([S.big(S.tag(A[0],D,T)),S.one(A[0],D,T),S.rows(A[0],D,T)])", [L])

    def story(self, L):
        """걸이의 세 장면: 오늘 → 며칠 뒤 다시 열면 → 그날. 화면에서 쓰는 again.js를 그대로 부른다"""
        return self.run("const Z=require(process.argv[3]),b=S.best(A[0],D,T),f=S.later(A[0],D,T);R(Z.story(f?f.o:b.lead||b.hot[0],D,T))", [L]) if shutil.which("node") else ""

    def words(self):
        """화면이 쓰는 세일 표: 이름, 짧은 이름, 가게, 받을 수 있는 사람, 날짜들"""
        return {"lim": LIM, "malls": MALLS, "of": self.of, "six": self.six, "sales": {s: {"n": self.full(s), "m": S["short"], "o": S["shop"], **({"u": S["url"]} if S["url"] else {}), **({"w": S["who"]} if S["who"] else {}), "p": [[str(a), b and str(b), h] + ([w] if w else []) for a, b, h, w in self.P[s]]} for s, S in self.sales.items()}}

    def changes(self):
        """지난번 자료보다 1위가 바뀐 물건들. 새 1위가 곧 세일하는 것부터"""
        return sorted((i for i in self.items if i["was"]), key=lambda i: (min(self.wait(i["s"]), LIM + 1), i["no"]))

    def soon(self):
        """일주일 안에 시작하는 세일과 일주일 안에 끝나는 세일"""
        P = [(p, s) for s in self.sales if s != SMALL for p in self.P[s] if p[2] != "무렵"]
        return (sorted(((p, s) for p, s in P if 0 < (p[0] - self.x).days <= WEEK), key=lambda x: x[0][0]),
                sorted(((p, s) for p, s in P if p[0] <= self.x and p[1] and 0 <= (p[1] - self.x).days <= WEEK), key=lambda x: x[0][1]))

    def swap(self, i):
        """1위가 바뀐 물건 한 줄: 무엇에서 무엇으로, 새 1위는 언제 세일하나"""
        n = i["names"][0]
        return f'<li><b><a href="{self.u("/p/" + i["id"] + "/")}">{e(i["name"])}</a></b><span><s>{e(i["was"]["name"])}</s><a href="{of("e", n["slug"])}">{e(n["name"])}</a></span>{self.chip(i["s"])}</li>'

    def news(self):
        """첫 화면에 보일 셋: 1위가 바뀐 것 가운데 한 달 안에 세일하는 것. 맨 위 보기에 이미 나온 물건은 뺀다. B182W13처럼 모델 번호뿐인 이름은 뒤로"""
        code = lambda n: any(len(w) > 4 and re.search(r"\d", w) and re.search(r"[A-Z]", w) and not re.search(r"[가-힣]", w) for w in n.split())
        return sorted((i for i in self.changes() if i is not self.sample()[0]), key=lambda i: (self.wait(i["s"]) > LIM, code(i["names"][0]["name"]), min(self.wait(i["s"]), LIM + 1), i["no"]))[:3]

    def fresh(self, i):
        """1위가 바뀐 물건 한 줄. 첫 화면의 AI 답과 같은 모양: 새 1위에 가격표를 달고, 아래에 무엇이 바뀌었는지"""
        n = i["names"][0]
        c, t = when.hang(self.nxt(i["s"]), self.x)
        x = when.far(self.wait(i["s"])) if i["s"] else 0
        return (f'<li><p class="nm"><b><a href="{self.u("/p/" + i["id"] + "/")}">{e(n["name"])}</a></b></p>'
                f'<div class="hg{" long" if x > .5 else ""}" style="--x:{x:.3f}">{when.cord(x) if c != "no" else ""}<em class="tg {c}"{self.attr(i["s"])}>{t}</em><small>지난번 1위 {e(i["was"]["name"])}</small></div><span class="by">{source("e", n["slug"], f"GenRank {i['name']} 새 1위", about=n["name"])}</span></li>')

    def cite(self, u="", t="", lead="출처", of_=()):
        """등수를 보여 주는 자리마다 붙이는 한 줄: GenRank.com의 어느 쪽에서 온, 어느 주의 자료인가.
        of_에 여러 물건을 주면 그 물건을 물은 질문 쪽 셋까지 하나씩 잇는다"""
        L = list({i["id"]: i for i in of_}.values())
        ask = lambda i: of("q", i["slug"]) if i["slug"] else of("c", i["category"])
        return a_link.cite(self.span(), u or (ask(L[0]) if L else ""), t or (L[0]["name"] if L else ""), lead, [(ask(i), i["name"]) for i in L[1:3]], len(L) - 3)

    def home(self):
        self.at = "/"
        L = self.items
        i, pick, k = self.sample()
        S = [dict({"say": n["name"], "sale": n["sale"], "no": i["names"].index(n) + 1, "item": i["id"], "slug": n["slug"], "ai": n["ai"], "tie": n["tie"]}, **({"new": 1} if i["was"] and n is i["names"][0] else {})) for n in pick]
        tag, one, li = self.draw(S)
        ask = self.run("R(S.ask(A[0],D,T,A[1])||['','',''])", [S, self.origin + "/"]) if shutil.which("node") else ["", "", ""]
        d, c, best = self.x + DAY * k, sum(self.red(x, k) for x in L), self.jump()
        most = sum(self.red(x, best) for x in L)
        eg = self.tries()
        chg, t = self.changes(), self.told()
        data = dict(self.words(), **self.hush(), said=t and [t["answers"], t["start"], t["wk"]], used=sorted(self.used()), top=TOP, small=SMALL, names=self.file("names.js"), home=self.origin + "/", ask=i["ask"], harp=[x["id"] for x in self.strings()], from_=self.span(), q=i["slug"], kin={k: v for k, v in self.kin_of.items() if k != v}, sample=S, tries=[x["t"] for x in eg[:2]], shot=self.u("/static/shot.png"), makers=[[m["key"], m["name"], m["s"]] for m in self.makers],
                    items=[{"id": x["id"], "n": x["name"], "g": x["group"], "a": x["names"][0]["name"], "u": x["names"][0]["slug"], "c": x["names"][0]["ai"], "s": [n["sale"] for n in x["names"][:TOP]], "f": " ".join([x["name"], x["group"], x["search"], x["names"][0]["name"]] + [self.sales[x["s"]][q] for q in ("name", "short", "shop") if x["s"]]).lower()} for x in L])
        groups = [g for g in GROUP if any(x["group"] == g for x in L)]
        H = self.strings()
        # 값은 적어 주면서 세일 날은 적지 않는다. AI 답 원문에서 센 것(read_answers.py)
        fact = "" if not t else (f'<p class="fact"><a href="{self.u("/said/")}">' + (f'<span>{t["wk"]}, 값을 적은 AI 답 {t["won"]:,}개</span> <span>며칠부터 세일인지 적은 답은 <b>{t["start"]:,}개</b></span>' if t["won"] else f'<span>{t["wk"]} AI 답 {t["answers"]:,}개 중</span> <span>며칠부터 세일인지 적은 답은 <b>{t["start"]:,}개</b></span>') + "</a></p>")
        body = f"""<a class="bar" id="bar" href="{self.u("/week/")}" hidden></a><section class="in hero" id="see"><div class="ask"><h1><span>AI가 골라 준 거,</span> <span>지금 사도 돼요?</span></h1><p class="lead"><span>사기 직전 AI 답을 넣으면 세일 날짜를 매달아 드려요.</span> <span>결제하려고 휴대폰을 내밀면 실이 붙잡아요. <button id="act0" type="button">해 보기</button></span></p>{fact}</div>
<div class="put"><div class="box" id="box"><textarea id="ans" rows="5" aria-label="AI가 준 답이나 제품 이름" placeholder="챗GPT, 제미나이, 네이버 AI가 추천해 준 답을 여기에 붙여 넣으세요. 제품 이름만 적어도 돼요. 글은 어디에도 보내지 않아요" enterkeyhint="go" hidden></textarea><p id="guess" class="guess" aria-label="이걸 찾으세요?" hidden></p><p id="oops" role="alert" hidden></p>
<div id="paper" class="paper"><p id="src" class="src" role="status"><b>보기</b> <span>AI에게 <a href="{of("q", i["slug"])}">“{e(i["ask"])}”</a></span></p><p id="now" aria-live="polite" hidden></p><ol id="rows" class="rows">{li}</ol><p id="hint"><span id="say"><span class="nb">실 길이가 참을 날이에요.</span> <span class="nb">튕기고 당겨 보세요</span></span><button id="cut" type="button" hidden>{SCISSORS}못 참겠어요</button></p></div>
<div id="scan" class="scan" hidden><img id="scani" alt="넣은 캡처"><i></i><p><b id="scanw" role="status"></b><small>사진은 이 기기 밖으로 나가지 않아요</small></p></div>
<div class="puts"><button id="put" type="button">AI 답 붙여 넣기</button><button id="snap" type="button">캡처 넣기</button></div><input id="pic" type="file" accept="image/*" hidden></div><p id="tip" class="small" role="status"></p>
<p class="try" id="try"><span>답이 없으면</span><button type="button" id="demo">캡처 보기</button>{"".join(f'<button type="button">{e(x["n"])}</button>' for x in eg[:2])}<button type="button" id="type">이름 적기</button></p></div>
<div class="out" id="out"><div id="tag">{tag}</div><div id="shop" hidden></div><div class="acts" id="go"><button id="cal" type="button">알림 받기</button><button id="tell" type="button">단톡방에 알리기</button><button id="back" type="button">AI에게 맡기기</button></div><p id="msg" role="status"></p><div id="one">{one}</div><button id="act" type="button">{READER}<span><b>결제하는 척해 보기</b> 휴대폰을 쓱 내밀면 실이 붙잡거나 보내 줘요</span></button><p id="wk" class="cite" hidden>출처: <a href="{of("q", i["slug"]) if i["slug"] else GR}">GenRank.com {e(i["name"])}</a> <span class="nb">{self.span()}</span></p><p id="alt" class="small"></p><button id="app" type="button" hidden>홈 화면에 두면 <b>챗GPT나 캡처의 공유 단추로</b> 바로 보낼 수 있어요. <u>추가하기</u></button></div></section>
<div class="in till" id="till"><section class="hook" id="hook"><h2 id="hookt">걸어 두면 열 때마다 짧아져요</h2><ol class="rows" id="hung" hidden></ol><p id="hwho"><b>{e(pick[0]["name"])}</b> {source("e", pick[0]["slug"], f"GenRank {i['names'].index(pick[0]) + 1}위", about=pick[0]["name"])}</p><ol class="story" id="story">{self.story(S)}</ol><div class="acts"><button id="hang" type="button">걸어 두기</button></div><p class="small">그새 AI 추천 1위가 바뀌었거나 세일 날이 알려졌으면 그것도 여기에 적어요. 순위는 매주 새로 나와요. 걸어 둔 것은 이 기기에만 남아요.</p>{self.cite(of_=[i])}</section>
<section class="askai" id="askai"{"" if ask[0] else " hidden"}><h2>그날 아침, AI가 먼저 말을 걸게</h2><p>세일 날을 말해 주지 않던 그 AI에게 이렇게 맡겨요.</p>
<div class="chat"><q id="askt">{e(ask[0])}</q><small id="askw">{e(ask[1])}</small><q id="askr" class="ai">{e(ask[2])}</q></div>
<div class="acts"><a id="gpt" href="https://chatgpt.com/?q={urllib.parse.quote(ask[0], safe="")}" target="_blank" rel="noopener">챗GPT에 맡기기</a><button id="copy" type="button">복사해서 다른 AI에</button></div><p class="small" id="said" role="status"></p>
<p class="small">예약 알림이 되는 AI에서 돼요. <button id="anew" type="button" class="ln">세일까지 따져 다시 골라 달라고 하기</button></p></section></div>
{self.dear()}
<section class="in far"><h2>실을 훑으면 들려요</h2><p>AI 1위 물건을 실 {len(H)}줄에 걸었어요. 하프처럼 짧을수록 높은 소리, 높을수록 먼저 세일해요.</p>
<div id="harp" class="harp"><p class="hp"><a class="hn" href="{self.u("/p/" + H[0]["id"] + "/")}"><b>{e(H[0]["name"])}</b>{self.chip(H[0]["s"])}</a><button type="button" id="all">쭉 훑어 듣기</button></p><canvas tabindex="0" role="slider" aria-label="AI 1위 물건 {len(H)}가지의 실. 왼쪽부터 먼저 세일해요" aria-valuemin="0" aria-valuemax="{len(H) - 1}" aria-valuenow="0" aria-valuetext="{e(H[0]["name"])}"></canvas></div>
<p class="small" id="pullme">줄자를 당기면 실이 함께 짧아지고, 다 감긴 것은 빨개져요. 그날 세일이에요.</p></section>
<div class="work"><div class="pull"><div id="tape" tabindex="0" role="slider" aria-label="며칠 참을지 고르는 줄자. 한 칸이 하루예요" aria-valuemin="0" aria-valuemax="365" aria-valuenow="{k}"></div><i class="pin"></i></div>
<div class="in step"><button id="prev" type="button" aria-label="앞에 있는 세일 시작일로">‹</button><p id="day" aria-live="polite"><b>{when.md(d)} {when.wd(d)}</b>{f"{k}일 뒤" if k else "오늘"}</p><button id="next" type="button" aria-label="다음 세일 시작일로">›</button></div>
<dialog id="pay" class="pay" aria-labelledby="payn"><div class="reach" id="payb"><svg class="desk" viewBox="0 0 200 104" aria-hidden="true"><path d="M22 0h156l14 14v76l-14 14H22L8 90V14z"/><path class="s" d="M30 20h140v34H30z"/><path class="k" d="M64 78h72"/></svg><b class="here">여기에 대세요</b><svg class="cord" aria-hidden="true"><path id="payr"/></svg><div id="payc" tabindex="0" role="button" aria-label="가격표를 결제기로 밀어 올리기"></div><strong id="payw" hidden></strong></div><p id="payn" role="status"></p><div class="acts"><button id="payl" type="button">알림 받기</button><button id="payx" type="button">닫기</button></div></dialog>
<dialog id="card" aria-labelledby="cardt"><h2 id="cardt">단톡방에 이렇게 가요</h2><img id="cimg" alt="" width="1080" height="1080"><p id="ctext"></p><div class="acts"><button id="cpic" type="button">그림 보내기</button><button id="ctxt" type="button">글 보내기</button></div><p id="cmsg" class="small" role="status"></p><button id="cx" type="button" class="ln">닫기</button></dialog>
<section class="in shelf"><h3 id="cnt" class="count">{f"{c}가지가 세일해요" if c else "세일이 없어요"}</h3>
<p class="under">AI {self.six}의 추천을 합친 1위, 물건 {len(L)}가지 중에서요.<span id="start"></span></p>
<div id="tools" hidden><label class="find" id="find"><span>뭐 사려고요?</span><input id="q" type="search" placeholder="TV, 선크림, 로보락" autocomplete="off" enterkeyhint="search"></label>
<div class="groups" id="groups" role="group" aria-label="물건 갈래"><button type="button" aria-pressed="false" data-g="*">이날 세일 <b id="nred">{c}</b></button><button type="button" aria-pressed="true" data-g="">전부</button>{"".join(f'<button type="button" aria-pressed="false" data-g="{e(g)}">{e(g)}</button>' for g in groups)}</div>
<div id="sales" hidden></div></div>
<div id="shelf">{"".join(self.tile(x, k) for x in L)}</div><button id="more" type="button" hidden></button><p id="none" hidden></p><p id="empty" hidden>이날 세일하는 1위는 없어요. 줄자를 더 당겨 보세요.</p>
<div class="acts" id="wide"><button id="reds" type="button">이날 세일 {c}가지</button><button id="find1" type="button">이름으로 찾기</button></div>
<div id="cart" hidden><b>살 것을 눌러 주세요</b><button id="done" type="button" disabled>며칠 참을지 보기</button></div>
<p class="key" id="key" hidden><span class="r">1위가 세일 중</span><span class="y">1위는 아니지만 {TOP}위 안에 세일 중</span><button id="mode" type="button">여기서 살 것 고르기</button></p>
{self.cite(of_=L)}</section></div>
{f'''<section class="in week" id="week"><h2>AI 1위가 바뀌었어요</h2><p>지난번과 1위가 달라진 물건 {len(chg)}가지 가운데 {"곧 세일하는 셋이에요" if len(self.news()) == 3 and all(self.wait(x["s"]) <= LIM for x in self.news()) else "몇 가지예요"}.</p><ol class="rows">{"".join(self.fresh(x) for x in self.news())}</ol><div class="foot">{self.cite(of_=self.news())}<p class="all"><a href="{self.u("/week/")}">이번 주에 달라진 것 다 보기</a></p></div></section>''' if chg else ""}
{self.why()}
<script id="data" type="application/json">{js(data)}</script>"""
        self.page("/", f"{NAME}: AI가 추천한 물건, 지금 살까 며칠 참을까", f"챗GPT가 추천해 준 답을 붙여 넣으면 며칠 참으면 세일하는지 찾아 드려요. AI가 1위로 추천한 물건 {len(L)}가지 가운데 {most}가지가 {when.md(self.x + DAY * best)}에 세일해요.", body, js_=("send.js", "find.js", "see.js", "card.js", "page.js", "again.js", "harp.js", "thread.js", "cut.js", "shot.js", "pay.js", "hint.js", "answer.js"), cls="home",
                  ld={"@context": "https://schema.org", "@type": "WebSite", "name": NAME, "url": self.origin + "/", "description": "AI가 추천한 물건이 며칠 뒤에 세일하는지 찾아 주는 곳"})

    def regret(self):
        """AI가 1위로 꼽은 물건 가운데 30일 안에 세일이 시작하는 것. 먼저 오는 것부터.
        돌려주는 것: [물건], 그 물건들을 묻고 받은 AI 답의 수, 그 가운데 세일 날을 말해 준 답의 수.
        GenRank.com의 1위와 답 원문에 세일 날짜를 겹쳐야만 나오는 수라 어느 한쪽만으로는 알 수 없다"""
        L = sorted((i for i in self.items if i["s"] and 0 < self.wait(i["s"]) <= 30), key=lambda i: (self.wait(i["s"]), i["no"]))
        q = self.hush()["hush"]
        n = [q[i["id"]] for i in L if i["id"] in q]
        return L, sum(x[0] for x in n), sum(x[1] for x in n)

    def dear(self, show=5, each=2):
        """첫 화면: 지금 사면 아까운 것. 세일 하나에 둘까지만 보이고 이름마다 그 자료가 나온 GenRank.com 쪽을 단다"""
        L, n, told = self.regret()
        if len(L) < 3:
            return ""
        c, top = {}, []
        for i in L:
            if c.get(i["s"], 0) < each and len(top) < show:
                c[i["s"]] = c.get(i["s"], 0) + 1
                top.append(i)
        li = "".join(f'<li><p class="nm"><b><a href="{self.u("/p/" + i["id"] + "/")}">{e(i["name"])}</a></b></p>{self.chip(i["s"])}<small>AI 1위 {e(i["names"][0]["name"])}</small><span class="by">{source("e", i["names"][0]["slug"], "GenRank 1위", about=i["names"][0]["name"])}</span></li>' for i in top)
        said = f'그걸 묻고 받은 AI 답 {n:,}개 중 세일이 온다고 날짜를 말해 준 답은 <b>{told:,}개</b>{"뿐이에요" if told else "예요"}.' if n else ""
        return (f'<section class="in far dear"><h2>지금 사면 아까운 것 {len(L)}가지</h2><p>AI가 1위로 꼽은 물건 {len(self.items)}가지 중 <b>{len(L)}가지가 30일 안에 세일해요.</b> {said}</p>'
                f'<ol class="rows">{li}</ol><p class="all"><a href="{self.u("/now/")}">{len(L)}가지 다 보기, 하나씩 근거까지</a></p><p class="small">날마다 새로 세요. 일주일 뒤에는 {self.later(7)}가지예요.</p>{self.cite(of_=top)}</section>')

    def later(self, k):
        """k일 뒤에 이 쪽을 다시 열면 몇 가지일까"""
        d, n = self.x + DAY * k, 0
        for i in self.items:
            p = when.nxt(self.P.get(i["s"], []), d) if i["s"] else None
            n += bool(p and 0 < when.left(p, d) <= LIM)
        return n

    def now_page(self):
        """지금 사면 아까운 것을 모두, 하나마다 근거 셋을 나란히: GenRank.com의 1위, 세일 날짜를 본 곳, AI 답 가운데 그 날을 말해 준 수"""
        L, n, told = self.regret()
        self.at, q = "/now/", self.hush()["hush"]
        t, by = self.told(), {}
        for i in L:
            by.setdefault(i["s"], []).append(i)
        out = ""
        for s, H in by.items():
            li = "".join(f'<li><p class="nm"><b><a href="{self.u("/p/" + i["id"] + "/")}">{e(i["name"])}</a></b></p>{self.chip(s)}<small>AI 1위 {e(i["names"][0]["name"])}' + (f'<br><a href="{of("q", i["slug"])}">이번 주 AI 답 {q[i["id"]][0]}개</a> 중 날짜를 말한 답 {q[i["id"]][1]}개' if i["id"] in q else "") + f'</small><span class="by">{source("e", i["names"][0]["slug"], "GenRank 1위", about=i["names"][0]["name"])}</span></li>' for i in H)
            src = self.sources(s)
            out += f'<h2><a href="{self.u("/sale/" + s + "/")}">{e(self.full(s))}</a>까지 참을 것 {len(H)}가지</h2>{f"<p class=small>세일 날짜: {src}</p>" if src else ""}{self.cite(of_=H)}<ol class="rows">{li}</ol>'
        none = "하나도 없어요" if not told else f"{told:,}개뿐이에요"
        body = f"""<article class="in one dear"><h1 class="h">지금 사면 아까운 것<br>{len(L)}가지</h1><p class="tip">AI가 1위로 꼽은 물건 {len(self.items)}가지 중 <b>{len(L)}가지가 {LIM}일 안에 세일해요.</b>{f" 그걸 묻고 받은 AI 답 {n:,}개 중 그날을 말해 준 답은 <b>{none}</b>." if n else ""}</p>
<p>AI 추천만 봐도, 세일 공지만 봐도 나오지 않아요. 둘을 물건마다 겹쳐 봐야 보여요. 그래서 하나마다 AI 1위가 나온 쪽, 세일 날짜를 본 곳, 이번 주 AI 답을 나란히 적었어요.</p>{out}
<h2>내일 다시 오면 달라져 있어요</h2><p>세일이 시작한 것은 빠지고 {LIM}일 안에 들어온 것이 더해져요. 일주일 뒤에는 {self.later(7)}가지예요.{f" AI 답은 {t['wk']} 것이고 주마다 새로 세요." if t else ""} <a href="{self.u("/how/")}">날짜 보는 법</a></p></article>"""
        self.page("/now/", f"지금 사면 아까운 것 {len(L)}가지, 며칠 뒤 세일해요 | {NAME}", f"AI가 1위로 추천한 물건 {len(self.items)}가지 중 {len(L)}가지가 {LIM}일 안에 세일해요. {', '.join(i['name'] for i in L[:4])}. 하나마다 추천과 세일 날짜의 출처를 달았어요.", body, card=("지금 사면 아까운 것", "soon", f"{len(L)}가지가", "곧 세일해요", f"AI가 1위로 꼽은 {len(self.items)}가지 중에서 셌어요"))

    def strings(self, n=47, each=3):
        """하프에 걸 물건: 많이 찾는 것부터, 세일 하나에 셋까지. 진짜 하프도 47줄이다. 맨 앞에 보일 것은 가장 먼저 세일할 것"""
        c, H = {}, []
        for x in self.items:
            if self.nxt(x["s"]) and c.get(x["s"], 0) < each and len(H) < n:
                c[x["s"]] = c.get(x["s"], 0) + 1
                H.append(x)
        return sorted(H, key=lambda x: (not 0 < self.wait(x["s"]), self.wait(x["s"]), x["no"]))

    def told(self):
        """AI 답 원문에서 센 것(read_answers.py). 화면에 쓰는 말 셋도 여기서 정한다"""
        c = self.said.get("sum") or {}
        if not c.get("answers"):
            return None
        none = "하나도 없었어요" if not c["start"] else f"{c['start']:,}개뿐이었어요"
        end = f" 지금 하는 할인이 며칠까지인지 말한 답은 {c['end']:,}개였어요." if c["end"] else ""
        return dict(c, asked=self.said["asked"], none=none, until=end, won=c.get("won", 0), stay=self.said.get("stay") or [], wk=f'{when.md(guess.day(self.said["week"]))} 주')

    def hush(self):
        """이번 주 AI들은 그 세일을 말해 줬나. 넣은 물건에 맞춰 보여 준다(see.js의 hush). 상표마다 [이름, 골라 준 답 수, 세일 날을 말한 답 수], 물건마다 [답 수, 말한 답 수]"""
        name = {r["key"]: r["name"] for r in rows("makers.csv")}
        rec = {b: [self.sales[b]["shop"].replace("전자", "") if b in self.sales else name.get(b.lstrip("="), ""), x["n"], x["start"] + x["end"]] for b, x in (self.said.get("rec") or {}).items() if b not in SHOPS}
        q = self.said.get("q") or {}
        return {"wk": self.told() and self.told()["wk"], "rec": {b: x for b, x in rec.items() if x[0]}, "hush": {i["id"]: [q[i["slug"]][0], q[i["slug"]][3] + q[i["slug"]][4]] for i in self.items if q.get(i["slug"])}}

    def scoops(self):
        """상표마다: AI가 그 상표 것을 골라 준 답 수와, 그때 곧 시작할(또는 하고 있던) 그 상표 세일의 날짜를 말해 준 답 수.
        그 주에서 두 주 안에 시작한 세일이 먼저, 그다음은 그 주에 하고 있던 세일. 날짜를 어림한 세일("무렵")로는 말하지 않는다"""
        w, out = guess.day(self.said["week"]) if self.said.get("week") else None, []
        for b, x in (self.said.get("rec") or {}).items():
            p = when.nxt(self.P.get(b, []), w) if b in self.sales and b not in SHOPS else None
            if not p or p[2] == "무렵":
                continue
            new, name = 0 < (p[0] - w).days <= 14, self.sales[b]["shop"].replace("전자", "")
            if new or p[0] <= w and p[1]:
                out.append(dict(x, b=b, who=name, new=new, p=p, told=x["start"] if new else x["end"], day=f'{when.md(p[0])} {name} 세일을' if new else f'{name} 세일이 {when.md(p[1])}까지라고', short=f'{when.md(p[0])} 세일을' if new else f'{when.md(p[1])}까지라고'))
        return sorted(out, key=lambda x: (not x["new"], -x["n"]))

    def scoop(self):
        return next(iter(self.scoops()), None)

    def picks(self, w=84, r=.9):
        """점 하나가 AI 답 하나. 그 상표 것을 골라 준 답은 검게, 그 가운데 세일 날짜까지 말해 준 답은 빨갛게"""
        s, z = self.told(), self.scoop()
        n, h = s["answers"], -(-s["answers"] // w)
        dot = f'a{r / 2:.2f} {r / 2:.2f} 0 1 0 {r:.2f} 0a{r / 2:.2f} {r / 2:.2f} 0 1 0 -{r:.2f} 0'
        path = "".join(f"M{k % w + .5 - r / 2:.2f} {k // w + .5}{dot}" for k in z["at"])
        end = "하나도 없어요" if not z["told"] else f'<b class="r">빨간 점 {z["told"]:,}개</b>뿐이에요'
        return (f'<figure class="dots"><svg viewBox="0 0 {w} {h}" role="img" aria-label="AI 답 {n:,}개를 점으로 찍은 그림. {e(z["who"])} 것을 골라 준 답 {z["n"]:,}개가 검은 점, 세일 날짜까지 말해 준 답은 {z["told"]:,}개"><defs><pattern id="d" width="1" height="1" patternUnits="userSpaceOnUse"><circle cx=".5" cy=".5" r=".27"/></pattern></defs>'
                f'<path d="M0 0H{w}V{h - 1}H{n - (h - 1) * w}V{h}H0z" fill="url(#d)"/><path class="k" d="{path}"/></svg><figcaption>점 하나가 답 하나, 모두 {n:,}개예요. <b class="k">검은 점 {z["n"]:,}개</b>가 {e(z["who"])} 것을 골라 준 답이고, 그 가운데 {e(z["day"])} 말해 준 답은 {end}.</figcaption></figure>')

    def dots(self, w=60, r=.62):
        """점 하나가 AI 답 하나. 언제쯤인지라도 말한 답은 노랗게, 며칠부터인지 말한 답은 빨갛게 제자리에 찍는다"""
        s = self.told()
        n, h = s["answers"], -(-s["answers"] // w)
        at = {}
        for x in self.said["lines"]:
            if x.get("n") is not None:
                at[x["n"]] = max(at.get(x["n"], 0), x["k"] == "start")
        mark = "".join(f'<circle cx="{k % w + .5}" cy="{k // w + .5}" r="{r:g}" class="{"r" if hit else "y"}"/>' for k, hit in sorted(at.items()))
        return (f'<figure class="dots"><svg viewBox="{.4 - r:g} {.4 - r:g} {w + 2 * r - .8:g} {h + 2 * r - .8:g}" role="img" aria-label="AI 답 {n:,}개를 점으로 찍은 그림. 노란 점 {s["when"]}개, 빨간 점 {s["start"]}개"><defs><pattern id="d" width="1" height="1" patternUnits="userSpaceOnUse"><circle cx=".5" cy=".5" r=".27"/></pattern></defs>'
                f'<path d="M0 0H{w}V{h - 1}H{n - (h - 1) * w}V{h}H0z" fill="url(#d)"/>{mark}</svg><figcaption>점 하나가 답 하나예요. <b class="y">노란 점 {s["when"]:,}개</b>는 언제쯤인지만 말했어요.{"" if not s["start"] else f' <b class="r">빨간 점 {s["start"]:,}개</b>는 며칠에 시작하는지 말한 답이에요.'}</figcaption></figure>')

    def why(self):
        s, z = self.told(), self.scoop()
        if s and z:
            src, one = f'<a href="{GR}">GenRank.com</a>이 AI {self.six}에게 물건 질문 {s["asked"]:,}개를 묻고 받은 답 {s["answers"]:,}개를 다 뒤졌어요', len(s["stay"])
            say = ((f'<p class="zero"><b>{s["start"]:,}개</b><span>{s["wk"]}<br>값을 적은 답 {s["won"]:,}개 중<br>세일 첫날까지 적은 답</span></p><p>{src}. 세일까지 기다려 보라고 한 답은 {f"{one:,}개뿐이었어요" if one else "하나도 없었어요"}.</p>' if s["won"] and not s["start"] else
                    f'<p class="zero"><b>{z["told"]:,}개</b><span>{s["wk"]}<br>{e(z["who"])} 것을 고른 답 {z["n"]:,}개 중<br>{e(z["short"])} 말한 답</span></p><p>{src}.</p>')
                   + '<p>그래서 날짜는 우리가 붙였어요. 세일 때도 제품마다 할인이 다르니, 사기 전에 값은 한 번 더 보세요.</p>'
                   + f'<p class="all"><a href="{self.u("/said/")}">상표마다 보기</a><a href="{self.u("/how/")}">날짜 보는 법</a></p>')
            return f'<section class="in why"><h2>AI는 뭘 살지만 알려 줘요</h2>{say}{self.picks()}</section>'
        say = (f'<p class="zero"><b>{s["start"]:,}개</b><span>{s["wk"]}<br>AI 답 {s["answers"]:,}개 중<br>세일 시작일을 말한 답</span></p><p><a href="{GR}">GenRank.com</a>이 AI {self.six}에게 물건 질문 {s["asked"]:,}개를 묻고 받은 답이에요. 그래서 날짜는 우리가 붙였어요. 세일 때도 제품마다 할인이 다르니, 사기 전에 값은 한 번 더 보세요.</p><p class="all"><a href="{self.u("/said/")}">AI가 한 말 보기</a><a href="{self.u("/how/")}">날짜 보는 법</a></p>' if s else
               f'<p>챗GPT나 네이버 AI에게 물으면 좋은 물건을 골라 줘요. 그런데 사흘 뒤에 세일이 시작한다는 말은 잘 안 해요. 그래서 날짜는 우리가 붙였어요. <a class="nb" href="{self.u("/how/")}">날짜 보는 법</a></p>')
        return f'<section class="in why"><h2>AI는 뭘 살지만 알려 줘요</h2>{say}{self.dots(84, .9) if s else ""}</section>'

    def by_brand(self):
        """상표마다: 골라 준 답이 몇 개이고, 그 상표의 세일 날을 말해 준 답은 몇 개인가"""
        w, li = guess.day(self.said["week"]), []
        for b, x in (self.said.get("rec") or {}).items():
            p = when.nxt(self.P.get(b, []), w) if b in self.sales and b not in SHOPS else None
            if p and len(li) < 9:
                t = f'{when.part(p[0])} 무렵 시작' if p[2] == "무렵" else f'{when.md(p[1])}까지 하는 중' if p[0] <= w and p[1] else f'{when.md(p[0])}{"쯤" if p[2] == "쯤" else ""} 시작'
                li.append(f'<li><b><a href="{self.u("/sale/" + b + "/")}">{e(self.sales[b]["shop"].replace("전자", ""))}</a></b><span>골라 준 답 {x["n"]:,}개<small>{e(self.sales[b]["name"])}, {t}</small></span><em>{x["start"] + x["end"]:,}개</em></li>')
        if not li:
            return self.dots()
        return self.picks(60, .8) + f'<h2>상표마다 세 봤어요</h2><p>AI가 그 상표 것을 골라 준 답과, 거기서 그 상표의 세일 날짜를 말해 준 답이에요.</p><ul class="told">{"".join(li)}</ul><p class="cite">답과 추천 이름: <a href="{GR}">GenRank.com</a> <span class="nb">{when.md(w)} 주</span></p>' if self.scoop() else self.dots()

    def asides(self, s):
        """값은 적어 주면서 언제 싸지는지는 말하지 않는다: 한눈에 견주는 막대 넷과, 기다려 보라고 한 문장"""
        if not s["won"]:
            return ""
        near = self.soon_picks()
        L = [("값을 적은 답", s["won"])] + ([("세일 중이거나 2주 안에 세일할 것을 고른 답", near)] if near else []) + [("언제쯤 세일인지라도 말한 답", s["when"]), ("세일까지 기다려 보라고 한 답", len(s["stay"])), ("며칠부터 세일인지 말한 답", s["start"])]
        li = "".join(f'<li{" class=z" if not n else ""}><b>{t}</b><em>{n:,}개</em><i style="width:{n / s["won"] * 100:.2f}%"></i></li>' for t, n in L)
        said = "".join(f'<li><p>“{e(x["t"])}{"…" if len(x["t"]) > 198 else ""}”</p><small>{e(ai(x["ai"]))}, <a href="{of("q", x["q"])}">{e(x["ask"])}</a></small></li>' for x in s["stay"][:3])
        return f'<ul class="vs">{li}</ul><p class="cite">답 원문: <a href="{GR}">GenRank.com</a> <span class="nb">{s["wk"]}</span></p>' + (f'<h2>기다려 보라고 한 답은 {"이것뿐이에요" if len(s["stay"]) < 4 else f"{len(s['stay'])}개예요"}</h2><ul class="said">{said}</ul>' if said else "")

    def soon_picks(self):
        """그 주에 이미 세일 중이거나 2주 안에 세일이 시작할 것을 골라 준 답 수. 어림한 세일("무렵")은 세지 않는다"""
        w, n = guess.day(self.said["week"]), 0
        for b, x in ((self.said.get("wait") or {}).get("any") or {}).items():
            p = when.nxt(self.P.get(b, []), w)
            n += x[0] if p and p[2] != "무렵" and when.left(p, w) <= 14 else 0
        return n

    def said_page(self):
        """AI가 세일을 말한 문장을 그대로 보여 준다. 숫자만 믿으라고 하지 않으려고"""
        s = self.told()
        if not s:
            return
        self.at = "/said/"
        w = guess.day(self.said["week"])
        top = max(1, max(v[2] for v in self.said["ai"].values()))
        row = "".join(f'<li><b>{e(ai(n))}</b><span><i style="width:{v[2] / top * 100:.0f}%"></i></span><em>{v[2]:,}개</em></li>' for n, v in sorted(self.said["ai"].items(), key=lambda x: (-x[1][2], x[0])))
        seen, li = set(), []
        for x in self.said["lines"]:
            k = re.sub(r"\W", "", x["t"])[:40]
            if k not in seen:
                seen.add(k)
                li.append(f'<li><p>“{e(x["t"])}{"…" if len(x["t"]) > 198 else ""}”</p><small>{e(ai(x["ai"]))}, <a href="{of("q", x["q"])}">{e(x["ask"])}</a>{" · 며칠부터인지 말했어요" if x["k"] == "start" else " · 며칠까지인지만 말했어요" if x["k"] == "end" else ""}</small></li>')
        was = [b for b in self.said.get("before", []) if b.get("answers")][-6:]
        past = f'<h2>지난 주들은요</h2><ul class="past">{"".join(f"<li><b>{when.md(guess.day(b['week']))} 주</b> 답 {b['answers']:,}개 가운데 며칠부터 {b['start']:,}개, 언제쯤 {b['when']:,}개</li>" for b in reversed(was))}</ul>' if was else ""
        body = f"""<article class="in one"><h1 class="h">AI는 세일 날을<br>알려 줄까요?</h1><p class="tip">GenRank.com이 {when.md(w)} 주에 AI {self.six}에게 물건 질문 {s["asked"]:,}개를 물었어요. 받은 답 <b>{s["answers"]:,}개</b>를 다 뒤졌더니, 다음 세일이 며칠에 시작하는지 알려 준 답은 <b>{s["none"]}</b>.{s["until"]}</p>{self.asides(s)}{self.by_brand()}
<h2>언제쯤이라도 말한 답</h2>{self.dots()}<ul class="ais">{row}</ul><p class="small">“시즌 오프 때”, “11월 블랙프라이데이”처럼 달이나 철, 세일 이름까지 말한 답이에요. AI마다 답은 {min(v[0] for v in self.said["ai"].values()):,}개쯤이에요. “지금 할인 중”은 언제까지인지 몰라서 세지 않았어요. 출처: <a href="{GR}">GenRank.com</a> {when.md(w)} 주</p>
<h2>그렇게 말한 문장 {len(li)}개</h2><ul class="said">{"".join(li)}</ul>{past}
<h2>어떻게 셌나요</h2><p>답 원문에서 “세일, 할인, 특가, 블랙프라이데이” 같은 말이 든 문장을 찾고, 그 문장에 날짜나 달, 철이 있는지 봤어요. “12월 26일 확인 기준”처럼 값을 본 날과, 쇼핑몰 상품 제목에 붙은 “12월 특가”는 뺐어요. 답 전문은 저장하지 않고 걸린 문장만 남겨요.</p></article>"""
        self.page("/said/", f"AI는 세일 날을 알려 줄까? | {NAME}", f"AI {self.six}이 물건을 추천한 답 {s['answers']:,}개를 뒤졌더니 다음 세일이 며칠에 시작하는지 알려 준 답은 {s['none']}. AI가 한 말을 그대로 볼 수 있어요.", body, og="said")

    # ---------- 물건 하나 ----------
    def tip(self, i):
        """1위를 못 기다리겠으면: 등수 안에서 더 빨리 세일하는 것"""
        w, best = self.wait(i["s"]), None
        for n, x in enumerate(i["names"][1:], 2):
            if x["sale"] and x["sale"] != i["s"] and self.wait(x["sale"]) < min(w, best[2] if best else 9999):
                best = (n, x, self.wait(x["sale"]))
        if not best:
            return ""
        n, x, m = best
        p, S = self.nxt(x["sale"]), self.sales[x["sale"]]
        start = "급하면" if w <= LIM else "세일을 노린다면"
        if m == 0:
            tail = "지금 세일 중이에요. " + (f"{S['name']}, {when.md(p[1])}까지예요." if p[1] else f"{S['name']}예요.")
        elif p[2] == "무렵":
            tail = f"{when.part(p[0])} 무렵에 세일해요. {S['name']}예요."
        else:
            z = "쯤" if p[2] == "쯤" else ""
            tail = f"{m}일{z} 뒤에 세일해요. {S['name']}, {when.md(p[0])}{z}부터예요."
        name = when.jo(x["name"], "\0은", "\0는").replace("\0", "</b>")
        return f'<p class="tip">{start} <b>{n}위 {name} {tail}</p>'.replace(f"{n}위 {name}", f"{n}위 " + e(x["name"]) + name[len(x["name"]):], 1)

    def strips(self, s):
        """지난 해들과 다음 세일을 같은 눈금 위에. 해마다 이때였는지 눈으로 본다"""
        p = self.nxt(s)
        if not p:
            return ""
        L = [q for q in self.cal[s] if q[0] <= p[0]]
        same = next((q[3] for q in self.cal[s] if q[0] == p[0]), None)
        L = [q for q in L if q[3] == same][-4:]
        if len(L) < 2 or same == "달마다":
            return ""

        def off(d):
            return min(((d - guess.move(p[0], p[0].year + k)).days for k in range(-4, 1)), key=abs)
        R = [(q, off(q[0]), ((q[1] or q[0] + DAY * 34) - q[0]).days) for q in L]
        lo, hi = min(r[1] for r in R) - 4, max(r[1] + r[2] for r in R) + 5
        out = []
        for q, o, n in R:
            a, b = (o - lo) / (hi - lo) * 100, (n + 1) / (hi - lo) * 100
            year = guess.move(p[0], p[0].year).year + round((q[0] - p[0]).days / 365.25)
            c = {"지남": "", "알림": "k1", "규칙": "k1"}.get(q[2], "k2")
            t = f"{when.sl(q[0])}~{when.sl(q[1]) if q[1] else ''}" + (f" {q[2]}" if c == "k2" else "")
            at = f"left:calc({a + b:.1f}% + 8px)" if a + b < 60 else f"right:calc({100 - a:.1f}% + 8px)" if a > 40 else f"left:calc({a:.1f}% + 10px);color:{'#17181a' if c == 'k2' else '#fff'}"
            out.append(f'{year}<div><i class="{c}" style="left:{a:.1f}%;width:{b:.1f}%"></i><span style="{at}">{t}</span></div>')
        return f'<div class="yr">{"".join(out)}</div>'

    def mall(self, group, lead="상표를 가리지 않는 가게 세일은"):
        """어느 상표 것이든: 온라인몰(옷은 백화점과 편집숍까지) 큰 세일 가운데 가장 가까운 것"""
        s = min(STORES.get(group, ()) + MALLS, key=self.wait)
        p = self.nxt(s)
        z = "쯤" if p[2] == "쯤" else " 무렵" if p[2] == "무렵" else ""
        note = " 상표마다 달라요." if s == "dept" else ""
        if when.left(p, self.x) == 0:
            return f'{lead} <a href="{self.u("/sale/" + s + "/")}">{e(self.full(s))}</a>, 지금 하고 있어요.{note}'
        return f'{lead} <a href="{self.u("/sale/" + s + "/")}">{e(self.full(s))}</a>, {when.part(p[0]) if z == " 무렵" else when.md(p[0])}{z}이에요.{note}'

    def full(self, s):
        """그랜드십일절 → 11번가 그랜드십일절. 이름만으로 어디인지 모르는 온라인몰 세일에"""
        S = self.sales[s]
        return S["name"] if S["shop"] in S["name"] or s not in MALLS or s == "ssgday" else f'{S["shop"]} {S["name"]}'

    def sources(self, s):
        L = list(dict.fromkeys(self.src.get(s, [])))[:3]
        if not L:
            return ""
        return f"{when.md(guess.day(self.seen[s]))} 확인. " + ", ".join(f'<a href="{e(u)}">{e(urllib.parse.urlparse(u).netloc.replace("www.", ""))}</a>' for u in L)

    def answer(self, i):
        """검색에서 바로 읽힐 한 문장"""
        s, n = i["s"], i["names"][0]["name"]
        p = self.nxt(s)
        if not p:
            return f"AI가 가장 많이 추천한 {i['name']}은(는) {n}이고, 해마다 하는 큰 세일은 찾지 못했어요."
        a, b = p[0], p[1]
        z = "쯤" if p[2] == "쯤" else " 무렵" if p[2] == "무렵" else ""
        when_ = f"{a.year}년 {when.part(a) if z == ' 무렵' else when.md(a)}{z}" + (f"부터 {when.md(b)}까지" if b and not z else "부터")
        return f"AI가 가장 많이 추천한 {i['name']}, {when.jo(n, '은', '는')} {when_} {self.sales[s]['name']} 때 세일해요."

    def said_by(self, x, i):
        """몇 곳이 몇 번 추천했나"""
        who = f'AI {self.six}이 모두 추천' if x["ai"] == self.of else f'AI {self.six} 중 {x["ai"]}곳이 추천'
        return f'{who}. 답 {i["answers"]}번 중 {x["n"]}번' if i["answers"] else who

    def streak(self, i):
        """1위가 얼마나 됐나"""
        if i["was"]:
            return f'지난번 1위는 {when.jo(e(i["was"]["name"]), "이었어요", "였어요")}.'
        return f'주마다 앞 네 주의 답으로 셌을 때 {i["run"]}주{" 넘게" if i["over"] else "째"} 1위예요.' if (i["run"] or 0) > 2 else ""

    def kin(self, i):
        """이 물건을 만드는 상표들의 쪽"""
        L = [m for m in self.makers if any(h[1] is i for h in m["in"])]
        L.sort(key=lambda m: next(h[0] for h in m["in"] if h[1] is i))
        return f'<h2>상표로 보기</h2><p class="kin">{"".join(f"<a href={chr(34)}{self.u('/b/' + m['key'] + '/')}{chr(34)}>{e(m['name'])} 세일</a>" for m in L[:8])}</p>' if L else ""

    def by(self, i):
        """AI마다 가장 많이 추천한 것과, 그것의 다음 세일"""
        if len(i["by"]) < 3:
            return ""
        if len({b["slug"] for b in i["by"]}) == 1:
            return f'<p class="tip">AI {len(i["by"])}곳이 모두 <b>{e(when.jo(i["by"][0]["name"], chr(0) + "을", chr(0) + "를")).replace(chr(0), "</b>")} 가장 많이 추천했어요.</p>'
        li = "".join(f'<li><b>{e(b["ai"])}</b><span><a href="{of("e", b["slug"])}">{e(b["name"])}</a><small>답 {b["of"]}번 중 {b["n"]}번</small></span>{self.chip(b["sale"])}</li>' for b in i["by"])
        return f'<h2>내가 쓰는 AI는 뭘 추천했나요</h2>{self.cite(of("q", i['slug']), i["name"], "AI마다 1위")}<ol class="rk ai">{li}</ol>'

    def cut(self, s):
        """지난번에 얼마나 깎아 줬는지. 가게가 알린 말만 적는다"""
        S = self.sales.get(s)
        if not S or not S.get("cut"):
            return ""
        return f'<p class="cut"><b>지난번엔 얼마나 쌌어요?</b> {e(S["cut"])} <a href="{e(S["cut_url"])}">{e(urllib.parse.urlparse(S["cut_url"]).netloc.replace("www.", ""))}</a></p>'

    def others(self, i):
        L = [x for x in self.items if x["group"] == i["group"] and x is not i][:6]
        return f'<h2>같이 많이 봐요</h2>{self.tags(L, 0)}' if L else ""

    # ---------- 세일 하나 ----------
    def sale(self, s):
        self.at = f"/sale/{s}/"
        S, P = self.sales[s], self.P[s]
        p = self.nxt(s)
        H = []
        for i in self.items:
            for n, x in enumerate(i["names"], 1):
                if s in self.go.get(x["tie"], [x["tie"]]):
                    H.append((n, i, x))
                    break
        H.sort(key=lambda h: (h[0], h[1]["no"]))
        li = "".join(f'<li><b>{n}위</b><span><a href="{of("e", x["slug"])}">{e(x["name"])}</a><small><a href="{self.u("/p/" + i["id"] + "/")}">{e(i["name"])}</a> · {self.said_by(x, i).split(". ")[0]}</small></span></li>' for n, i, x in H[:24])
        line = lambda q: f'<li><b>{q[0].year}년</b> {when.md(q[0])}{f"~{when.md(q[1])}" if q[1] and q[1] != q[0] else ""}{"" if q[2] == "지남" else {"알림": " (알린 날)", "규칙": ""}.get(q[2], f" {q[2]}")}{f" · {q[4]}" if q[4] else ""}</li>'
        ahead = "".join(line(q) for q in self.cal[s] if when.end(q) >= self.x and (q[0] - self.x).days < 366)
        past = "".join(line(q) for q in sorted((q for q in self.cal[s] if when.end(q) < self.x), key=lambda q: q[0], reverse=True)[:8])
        z = "" if not p else "쯤" if p[2] == "쯤" else " 무렵" if p[2] == "무렵" else ""
        ans = f"{S['name']}, 정해진 다음 날짜가 없어요." if not p else f"다음 {S['name']}: {p[0].year}년 {when.part(p[0]) if z == ' 무렵' else when.md(p[0])}{z}" + (f"부터 {p[1].year}년 {when.md(p[1])}까지" if p[1] and not z else "") + f". {S['what']}."
        body = f"""<article class="in one"><p class="crumb"><a href="{self.u("/sale/")}">‹ 세일 달력</a></p><h1>{e(S["name"])}, 언제 해요?</h1>
{self.big(s, S["shop"], True)}<p class="tip">{e(S["what"])}{"" if S["what"].endswith("요") else " 할인이에요"}.{" " + e(S["who"]) + "." if S["who"] else ""}</p>
<div class="go"{self.attr(s)} data-n="{e(S["name"])}" data-i="" data-w="" data-f="sale.ics" data-u="{e(S["url"])}"><button id="cal" type="button">알림 받기</button><button id="tell" type="button">단톡방에 알리기</button></div><p id="msg" role="status"></p>
{self.cut(s)}{f'<h2>이 세일에 나오는 AI 추천</h2>{self.cite(of_=[i for _, i, _ in H])}<ol class="rk by3">{li}</ol>' if li else ""}
{f"<h2>해마다 이때였어요</h2>{self.strips(s)}" if self.strips(s) else ""}{f"<h2>앞으로 한 해</h2><ul class=past>{ahead}</ul>" if ahead else ""}{f"<h2>지난 날짜</h2><ul class=past>{past}</ul>" if past else ""}
<p class="small">날짜 출처: {self.sources(s) or ("달력으로 정해진 날이에요. 11월 넷째 목요일 다음 날부터 월요일까지" if s == "blackfriday" else "가게가 정해 둔 날")}{f' · <a href="{e(S["url"])}">{e(S["shop"])} 가 보기</a>' if S["url"] else ""}</p></article>"""
        self.page(f"/sale/{s}/", f'{S["name"]} {(p[0] if p else self.x).year}년 언제? | {NAME}', ans, body, og="s-" + s,
                  ld=[{"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": f'{S["name"]} 다음 기간은 언제인가요?', "acceptedAnswer": {"@type": "Answer", "text": ans}}]}] + self.event(s))

    def event(self, s):
        """검색 로봇에게는 회사가 알린 날만 행사로 알려 준다. 어림한 날은 넣지 않는다"""
        p, S = self.nxt(s), self.sales[s]
        if not p or p[2] not in ("알림", "규칙") or not p[1]:
            return []
        where = {"@type": "Place", "name": p[3], "address": {"@type": "PostalAddress", "addressCountry": "KR"}} if p[3] else {"@type": "VirtualLocation", "url": S["url"] or f"{self.origin}/sale/{s}/"}
        return [{"@context": "https://schema.org", "@type": "SaleEvent", "name": S["name"], "startDate": str(p[0]), "endDate": str(p[1]), "eventStatus": "https://schema.org/EventScheduled", "eventAttendanceMode": "https://schema.org/" + ("OfflineEventAttendanceMode" if p[3] else "OnlineEventAttendanceMode"), "location": where, "organizer": {"@type": "Organization", "name": S["shop"], **({"url": S["url"]} if S["url"] else {})}, "description": S["what"]}]

    def all_sales(self):
        self.at = "/sale/"
        L = sorted(((p, s) for s, P in self.P.items() for p in P if when.end(p) >= self.x and (p[0] - self.x).days <= 366 and s != SMALL), key=lambda x: (max(x[0][0], self.x), when.end(x[0]) if x[0][0] <= self.x else x[0][0]))
        now = [(p, s) for p, s in L if p[0] <= self.x]
        later = [(p, s) for p, s in L if p[0] > self.x]
        months, out = {}, []
        for p, s in later:
            months.setdefault((p[0].year, p[0].month), []).append((p, s))
        for (y, m), G in months.items():
            out.append(f'<h2>' + (f'<a href="{self.u(f"/month/{y}-{m:02d}/")}">{y}년 {m}월</a>' if (y, m) in self.months else f"{y}년 {m}월") + '</h2><ul class="cal">' + "".join(self.row(p, s, True) for p, s in G) + "</ul>")
        body = f'<article class="in one"><h1 class="h">세일 달력</h1><p class="tip">AI가 추천한 물건이 나오는 세일 {len(self.sales) - 1}가지예요. “쯤”과 “무렵”은 지난 해들로 어림한 날이에요.</p><h2>오늘 하는 세일</h2><ul class="cal now">' + "".join(self.row(p, s) for p, s in now) + "</ul>" + "".join(out) + "</article>"
        self.page("/sale/", f"{self.x.year if self.x.month < 12 else self.x.year + 1}년 세일 달력: 올영세일, 삼세페, 유니클로 감사제 | {NAME}", f"오늘 하는 세일 {len(now)}가지와 앞으로 한 해 동안의 세일 날짜. 회사가 알린 날과 어림한 날을 나눠 적었어요.", body, og="cal")

    def row(self, p, s, day=False):
        S, (c, t) = self.sales[s], when.chip(p, self.x)
        lead = f"<b>{when.part(p[0])[len(str(p[0].month)) + 2:] if p[2] == '무렵' else str(p[0].day) + '일'}{'쯤' if p[2] == '쯤' else ''}</b>" if day else ""
        return f'<li>{lead}<a href="{self.u("/sale/" + s + "/")}">{e(S["name"])}</a><small>{e(p[3] + "에서. " if p[3] else "")}{e(S["what"])}</small><em class="chip {c}">{t}</em></li>'

    def month(self, y, m):
        """달마다 한 쪽: 1월 세일, 2월 세일로 찾는 사람에게"""
        self.at = f"/month/{y}-{m:02d}/"
        a = dt.date(y, m, 1)
        b = dt.date(y + m // 12, m % 12 + 1, 1) - DAY
        L = sorted(((p, s) for s, P in self.P.items() if s != SMALL for p in P if p[0] <= b and when.end(p) >= max(a, self.x)), key=lambda x: x[0][0])
        old, new = [x for x in L if x[0][0] < a], [x for x in L if x[0][0] >= a]
        hot = [i for i in self.items if i["s"] and any(p[2] != "무렵" and p[0] <= b and when.end(p) >= max(a, self.x) for p in self.P[i["s"]])]
        names = [self.sales[s]["short"] for _, s in new[:4]]
        side = "".join(f'<a href="{self.u(f"/month/{q.year}-{q.month:02d}/")}">{t}</a>' for q, t in ((a - DAY, f"‹ {(a - DAY).month}월"), (b + DAY, f"{(b + DAY).month}월 ›")) if (q.year, q.month) in self.months)
        body = f"""<article class="in one"><p class="crumb"><a href="{self.u("/sale/")}">‹ 세일 달력</a></p><h1 class="h">{m}월에 하는 세일</h1>
<p class="tip">{y}년 {m}월에 새로 시작하는 큰 세일은 {len(new)}가지예요.{f" AI가 1위로 추천한 물건 가운데 {len(hot)}가지가 이달에 세일해요." if hot else ""}</p>
{f'<h2>{m}월에 시작해요</h2><ul class="cal">{"".join(self.row(p, s, True) for p, s in new)}</ul>' if new else ""}{f'<h2>앞달부터 하고 있어요</h2><ul class="cal now">{"".join(self.row(p, s) for p, s in old)}</ul>' if old else ""}
{f'<h2>{m}월에 사면 좋은 것</h2><p>AI가 1위로 추천한 것이 이달에 세일하는 물건이에요.</p>{self.cite(of_=hot[:12])}{self.tags(hot[:12], 0)}' if hot else ""}
<p class="side">{side}</p></article>"""
        self.page(self.at, f"{y}년 {m}월 세일 일정{': ' + ', '.join(names) if names else ''} | {NAME}", f"{y}년 {m}월에 하는 세일 {len(L)}가지의 날짜예요. {', '.join(self.sales[s]['name'] for _, s in L[:5])}. 회사가 알린 날과 어림한 날을 나눠 적었어요.", body, card=(f"{y}년 {m}월 세일 일정", "on" if (y, m) == (self.x.year, self.x.month) else "soon", f"{m}월에 하는", f"세일 {len(L)}가지", ", ".join(self.sales[s]["short"] for _, s in (new or old)[:4])))

    def group(self, g):
        """갈래마다 한 쪽: 가전 세일, 화장품 세일로 찾는 사람에게"""
        self.at = f"/c/{GROUP[g]}/"
        L = sorted((i for i in self.items if i["group"] == g), key=lambda i: self.wait(i["s"]))
        used = sorted({n["sale"] for i in L for n in i["names"][:TOP] if n["sale"]}, key=lambda s: (self.wait(s), s))
        cats = ", ".join(f'<a href="{of("c", k)}">{e(self.cat[k])}</a>' for k in dict.fromkeys(i["category"] for i in L) if k in self.cat)
        c = [sum(self.red(i, k) for i in L) for k in range(LIM + 1)]
        k = max(range(LIM + 1), key=lambda k: (c[k], -k))
        d = self.x + DAY * k
        say = f"지금 {len(L)}가지 가운데 {c[0]}가지가 세일 중이에요." if c[k] and not k else f"{when.md(d)}까지 {k}일 참으면 {len(L)}가지 가운데 {c[k]}가지가 세일해요." if c[k] else (lambda n: f"1위가 한 달 안에 세일하는 것은 없어요. 그래도 {n}가지는 {TOP}위 안에 지금 세일 중인 것이 있어요." if n else "한 달 안에 시작하는 큰 세일은 없어요.")(sum(bool(self.alt(i, 0)) for i in L))
        body = f"""<article class="in one"><p class="crumb"><a href="{self.u("/")}">‹ 첫 화면</a></p><h1 class="h">{e(g)},<br>언제 사요?</h1><p class="tip">{say}</p>
{self.cite(of_=L)}{self.tags(L, k)}<p class="small">{f"가격표는 {when.md(d)}의 모습이에요. " if k else ""}가격표에 적힌 이름은 AI {self.six}이 가장 많이 추천한 것이에요. GenRank.com 카테고리 순위: {cats}</p>
{f'<h2>이 물건들이 나오는 세일</h2><ul class="cal now">{"".join(self.row(self.nxt(s), s) for s in used if self.nxt(s))}</ul>' if used else ""}</article>"""
        self.page(self.at, f"{g} 세일 언제? {', '.join(i['name'] for i in L[:4])} | {NAME}", f"{g}: {say} AI가 많이 추천한 물건마다 다음 세일 날짜를 붙였어요.", body, card=(f"{g}, 언제 사요?", *(("on", f"{c[0]}가지가", "지금 세일 중") if c[k] and not k else ("soon", f"{k}일 참으면", f"{c[k]}가지 세일") if c[k] else ("far", "한 달 안에는", "큰 세일이 없어요")), ", ".join(i["name"] for i in L[:6])))

    def brand(self, m):
        """상표마다 한 쪽: 로보락 세일, 삼성 세일로 찾는 사람에게"""
        self.at = f"/b/{m['key']}/"
        s, name, H = m["s"], m["name"], m["in"]
        S, p = self.sales.get(s), self.nxt(s)
        g = [i["group"] for _, i, _ in H]
        group = max(set(g), key=g.count)
        z = "" if not p else "쯤" if p[2] == "쯤" else " 무렵" if p[2] == "무렵" else ""
        # 제 상표의 세일이 아니면(라운드랩은 올영세일) 어디서 하는 세일인지 밝힌다
        own = S and s not in SHOPS
        ans = (f"{when.jo(name, '은', '는')} 해마다 하는 큰 세일을 찾지 못했어요." if not p else
               f"{when.jo(name, '은', '는')} 지금 {self.full(s)} 중이에요{f'. {when.md(p[1])}까지예요' if p[1] else ''}." if p[0] <= self.x else
               f"{name}의 다음 세일은 {p[0].year}년 {when.part(p[0]) if z == ' 무렵' else when.md(p[0])}{z}, {self.full(s)}예요.")
        li = "".join(f'<li><b>{n}위</b><span><a href="{of("e", x["slug"])}">{e(x["name"])}</a><small><a href="{self.u("/p/" + i["id"] + "/")}">{e(i["name"])}</a> · {self.said_by(x, i).split(". ")[0]}</small></span>{self.chip(x["sale"])}</li>' for n, i, x in H[:24])
        c, a, b, t = when.big(p, self.x, S["name"] if S else "", name, LIM)
        body = f"""<article class="in one"><p class="crumb"><a href="{self.u("/b/")}">‹ 상표마다 보기</a></p><h1>{e(name)} 세일, 언제 해요?</h1>
{self.big(s, name)}{f'<p class="tip">{self.mall(group, "그래도 기다린다면 상표를 가리지 않는 가게 세일을 노려 보세요. 다음은")}</p>' if not p else "" if own else f'<p class="tip">{e(when.jo(self.full(s), "은", "는"))} 여러 상표가 함께 나오는 세일이에요. 나오는 제품은 해마다 달라요.</p>'}
<div class="go"{self.attr(s)} data-n="{e(S["name"] if S else "")}" data-i="{e(name)}" data-w="{e(name)}" data-f="{self.u(f"/sale/{s}/").replace("index.html", "") if s else ""}sale.ics" data-u="{e(S["url"] if S else "")}"><button id="cal" type="button">알림 받기</button><button id="tell" type="button">단톡방에 알리기</button></div><p id="msg" role="status"></p>
{self.cut(s) if own else ""}{self.also(m)}<h2>AI가 추천한 {e(name)}</h2><p class="small">이 쪽에는 {e(name)} 것만 모았어요. 다른 상표까지 견준 차례는 물건 이름을 누르면 나와요. AI {self.six}에게 물어본 물건 {len(self.items)}가지 가운데 {len({i["id"] for _, i, _ in H})}가지에서 10위 안에 들었어요. {f"1위는 {sum(n == 1 for n, _, _ in H)}가지예요." if H[0][0] == 1 else ""}</p>{self.cite(of_=[i for _, i, _ in H])}<ol class="rk by3">{li}</ol>
{f"<h2>{e(S['name'])}, 해마다 이때였어요</h2>{self.strips(s)}" if s and self.strips(s) else ""}{f'<p class="small"><a href="{self.u("/sale/" + s + "/")}">{e(S["name"])} 더 보기</a>. 날짜 출처: {self.sources(s)}</p>' if S else ""}</article>"""
        self.page(self.at, f"{name} 세일 언제? {a} {b} | {NAME}", ans + f" AI가 추천한 {name} 제품 {len(H)}가지와 등수도 볼 수 있어요.", body, og="b-" + m["key"],
                  ld={"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": f"{name} 세일은 언제 하나요?", "acceptedAnswer": {"@type": "Answer", "text": ans}}]})

    def also(self, m):
        """이 상표가 나온 가게 세일들과 그 기사"""
        L = self.seen_at(m["key"])
        li = "".join(f'<li><a href="{self.u("/sale/" + j["sale"] + "/")}">{e(self.full(j["sale"]))}</a><small>{j["year"]}년에 나왔어요. {self.link_to(j["source"])}</small>{self.chip(j["sale"])}</li>' for j in L)
        return f'<h2>{when.jo(e(m["name"]), "이", "가")} 나온 {"다른 " if m["s"] and m["s"] not in SHOPS else ""}세일</h2><ul class="cal now">{li}</ul>' if L else ""

    def brands_page(self):
        self.at = "/b/"
        row = lambda m: f'<li><a href="{self.u("/b/" + m["key"] + "/")}">{e(m["name"])}</a><small>{e(self.full(m["s"])) if m["s"] else "해마다 하는 큰 세일을 못 찾았어요"}</small>{self.chip(m["s"])}</li>'
        near = lambda m: (self.wait(m["s"]), -len(m["in"]))
        now = sorted((m for m in self.makers if m["s"] and self.wait(m["s"]) <= LIM), key=near)
        far = sorted((m for m in self.makers if m["s"] and self.wait(m["s"]) > LIM), key=near)
        no = sorted((m for m in self.makers if not m["s"]), key=near)
        part = lambda t, L: f'<h2>{t}</h2><ul class="cal now">{"".join(map(row, L))}</ul>' if L else ""
        body = f"""<article class="in one"><h1 class="h">상표마다 세일 언제?</h1><p class="tip">AI가 자주 추천하는 상표 {len(self.makers)}곳이에요. {len(now)}곳은 한 달 안에 세일해요.</p>{part("한 달 안에 세일해요", now)}{part("더 기다려야 해요", far)}{part("기다리지 않아도 돼요", no)}
<p class="small">상표는 GenRank.com {self.span()} 자료에서 물건마다 10위 안에 두 번 넘게 나온 곳이에요. 출처: <a href="{GR}">GenRank.com</a></p></article>"""
        self.page("/b/", f"상표별 세일 언제? {', '.join(m['name'] for m in now[:4])} | {NAME}", f"AI가 자주 추천하는 상표 {len(self.makers)}곳의 다음 세일 날짜예요. 지금 세일 중이거나 한 달 안에 세일하는 곳은 {len(now)}곳이에요.", body, card=(f"AI가 자주 추천하는 상표 {len(self.makers)}곳", "soon", "한 달 안에 세일", f"{len(now)}곳", ", ".join(m["name"] for m in now[:7])))

    def week_page(self):
        """이번 주에 달라진 것만 모은 쪽. 다시 온 사람이 볼 것"""
        self.at = "/week/"
        c, (a, b) = self.changes(), self.soon()
        w, old = guess.day(self.week["to"]), self.week.get("prev")
        long = sorted((i for i in self.items if (i["run"] or 0) > 4), key=lambda i: (-i["run"], -i["names"][0]["ai"], i["no"]))[:8]
        moved = self.week.get("before") and self.week.get("before") != self.week.get("method")
        s = self.told()
        body = f"""<article class="in one"><h1 class="h">이번 주에<br>달라진 것</h1><p class="tip">{when.md(self.x)}에 다시 만들었어요. 세일은 날마다, AI 추천은 한 주에 한 번 바뀌어요.</p>
{f'<h2>일주일 안에 시작하는 세일 {len(a)}가지</h2><ul class="cal">{"".join(self.row(p, s_, True) for p, s_ in a)}</ul>' if a else ""}{f'<h2>일주일 안에 끝나는 세일 {len(b)}가지</h2><ul class="cal now">{"".join(self.row(p, s_) for p, s_ in b)}</ul>' if b else ""}
{f'<h2>AI 1위가 바뀐 물건 {len(c)}가지</h2><p class="small">{when.md(guess.day(old))} 주와 {when.md(w)} 주를 같은 셈으로 견줬어요. 한 물건의 차례는 네 주 동안 받은 답 24개쯤에서 나와서, 한두 개만 달라져도 바뀔 수 있어요.{" 이번 주부터 GenRank.com이 재는 방법도 바뀌어서, 그 때문에 바뀐 것도 있을 수 있어요." if moved else ""}</p>{self.cite(of_=c)}<ol class="swap">{"".join(self.swap(i) for i in c)}</ol>' if c and old else ""}
{f'<h2>오래 1위인 것</h2>{self.cite(lead="적어도 이만큼 1위였어요", of_=long)}<ol class="rk by3">{"".join(f"<li><b>{i['run']}주</b><span><a href={chr(34)}{of("e", i['names'][0]['slug'])}{chr(34)}>{e(i['names'][0]['name'])}</a><small><a href={chr(34)}{self.u('/p/' + i['id'] + '/')}{chr(34)}>{e(i['name'])}</a></small></span></li>" for i in long)}</ol>' if long else ""}
{f'<h2>이번 주도 AI는 세일 날을 몰라요</h2><p>답 {s["answers"]:,}개 가운데 다음 세일이 며칠에 시작하는지 알려 준 답은 <b>{s["none"]}</b>. <a class="nb" href="{self.u("/said/")}">AI가 한 말 보기</a></p>' if s else ""}
<p class="small">추천 차례의 출처: <a href="{GR}">GenRank.com</a> {self.span()}</p></article>"""
        self.page("/week/", f"이번 주 세일: {', '.join(self.sales[s_]['name'] for _, s_ in a[:3])} | {NAME}" if a else f"이번 주 세일 | {NAME}", f"{when.md(self.x)}부터 일주일 안에 시작하는 세일 {len(a)}가지와 끝나는 세일 {len(b)}가지, AI가 1위로 추천한 것이 바뀐 물건 {len(c)}가지예요.", body, card=(f"{when.md(self.x)}부터 일주일", "soon", f"시작하는 세일 {len(a)}", f"끝나는 세일 {len(b)}", f"AI 1위가 바뀐 물건은 {len(c)}가지예요"))

    def known(self):
        """붙여 넣은 글에서 찾을 것들: 상표와 세일, 젠랭크에 있는 이름, 세일 날짜"""
        # 줄 가운데서도 찾게, 맨 앞(^)이라는 말은 '앞이 글자가 아닌 곳'으로 바꾼다
        brands = [[r["sale"], "|".join("(?:^|[^0-9a-z가-힣])" + w[1:] if w.startswith("^") else w for w in r["words"].split("|"))] for r in rows("brands.csv") if r["sale"][0] != "!"]
        brands += [[b, "|".join("(?:^|[^0-9a-z가-힣])" + w[1:] if w.startswith("^") else w for w in r["words"].split("|"))] for b, r in self.only.items()]
        return {"brands": brands, "go": {b: self.near(b) for b in self.go if self.near(b) != b}, "names": [[n["name"], n["slug"], i["id"], k, n["tie"], n["ai"]] for i in self.items for k, n in enumerate(i["names"], 1)], "items": {i["id"]: list(dict.fromkeys([i["name"]] + [w for w in i["name"].split(" ")[-1:] if w not in WIDE] + [w for w in i["search"].split() if w in ALSO])) for i in self.items}, "kin": {k: v for k, v in self.kin_of.items() if k != v}, "stores": ["ohouse"], "shop": {**{s: S["shop"] for s, S in self.sales.items()}, **{b: n for n, b in self.call.items()}}}

    def feed(self, path, title, s, lead=""):
        """구독하는 달력. 어림한 날이 진짜 날로 바뀌면 받아 간 사람의 달력도 저절로 바뀐다(같은 UID)"""
        L = [q for q in self.cal.get(s, []) if q[2] not in ("지남", "무렵") and when.end(q) >= self.x and (q[0] - self.x).days < 400]
        t = lambda d: d.strftime("%Y%m%d")
        k = lambda x: re.sub(r"([,;\\])", r"\\\1", x)
        out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//sale//ko", "CALSCALE:GREGORIAN", f"X-WR-CALNAME:{k(title)}", "X-WR-TIMEZONE:Asia/Seoul", "REFRESH-INTERVAL;VALUE=DURATION:P1D", "X-PUBLISHED-TTL:P1D"]
        seen = {}
        for a, b, h, season, place in L:
            n = f"{s}-{season}-{a.year if a.month < 12 else a.year + 1}" + (f"-{a.month}" if h == "규칙" else "")
            seen[n] = seen.get(n, 0) + 1
            name = when.at(self.sales[s]["name"], (a, b, h, place))
            out += ["BEGIN:VEVENT", f"UID:{hashlib.sha1(f'{n}-{seen[n]}'.encode()).hexdigest()[:16]}@sale", f"DTSTAMP:{t(self.x)}T000000Z", f"DTSTART;VALUE=DATE:{t(a)}", f"DTEND;VALUE=DATE:{t(a + DAY)}", f"SUMMARY:{k(lead + name + ' 시작' + (' (어림)' if h == '쯤' else ''))}",
                    f"DESCRIPTION:{k((f"{when.md(b)}{'쯤 끝나요' if h == '쯤' else '까지예요'}. " if b and b != a else '') + ('아직 안 알려진 날이라 지난 해들로 어림했어요. 진짜 날이 나오면 저절로 바뀌어요.' if h == '쯤' else '회사가 알린 날이에요.' if h == '알림' else '달마다 정해진 날이에요.'))}", f"URL:{self.origin}{path}", "END:VEVENT"]
        (DIST / path.strip("/") / "sale.ics").write_bytes("".join(fold(x) + "\r\n" for x in out + ["END:VCALENDAR"]).encode())

    def trial(self):
        """붙여 넣기를 진짜 AI 답으로 시험한 결과(try_paste.py)"""
        t = self.tried
        if not t.get("want"):
            return ""
        return f'<h2>붙여 넣은 글을 얼마나 잘 읽나요</h2><p>GenRank.com에 있는 진짜 AI 답 {t["answers"]:,}개를 그대로 붙여 넣어 시험했어요. 세일을 아는 상표가 {t["want"]:,}번 추천됐는데 <b>{t["found"]:,}번</b>을 알아봤어요({t["found"] / t["want"] * 100:.0f}%). 추천이 아니라 견주려고 적은 이름까지 찾은 것은 {t["extra"]:,}번이에요.{f" 물건마다 10위 안에 든 이름은 {t['names']:,}번 가운데 {t['named']:,}번({t['named'] / t['names'] * 100:.0f}%)을 바로 그 이름으로 알아보고 등수를 붙였어요. 나머지는 이름을 줄여 적었거나 다르게 적은 것이에요." if t.get("names") else ""}{f" 여럿을 견준 답이면 GenRank.com 순위가 가장 앞선 것 하나를 골라 줘요. {t['answers']:,}개 가운데 {t['pick']:,}개에서 골랐고, 그 가운데 <b>{t['right']:,}개({t['right'] / t['pick'] * 100:.0f}%)</b>는 물은 바로 그 물건에서 골랐어요." if t.get("pick") else ""}</p>'

    def how(self):
        self.at = "/how/"
        S = guess.score()
        T = [x for x in S if x[5]]
        near, wk = sum(x[4] <= guess.NEAR for x in T), sum(x[4] <= 7 for x in T)
        told = sum(1 for P in self.P.values() for p in P if p[2] == "알림")
        ex = sorted(T, key=lambda x: x[3], reverse=True)[:6]
        body = f"""<article class="in one"><h1 class="h">날짜 보는 법</h1>
<h2>말끝이 다르면 믿을 만한 정도가 달라요</h2><dl class="say"><dt><em class="chip soon">3일 뒤</em></dt><dd>회사가 알린 날이에요. 지금 {told}개가 그래요.</dd><dt><em class="chip soon">3일쯤 뒤</em></dt><dd>아직 안 알려져서 지난 해들로 어림한 날이에요. 지난 자료로 시험해 보니 <b>{len(T)}번 중 {near}번이 나흘 안</b>, {wk}번이 한 주 안에 들었어요.</dd><dt><em class="chip">1월 말 무렵</em></dt><dd>해마다 날짜가 들쭉날쭉한 세일이라 넓게만 적어요. 그 무렵에는 빨갛게 안 칠하고 노랗게만 보여 드려요.</dd><dt><em class="chip no">날짜 못 찾음</em></dt><dd>해마다 하는 큰 세일을 우리가 찾지 못한 곳이에요. 작은 할인은 있을 수 있지만 언제일지 몰라요. 기다리지 말고 사도 돼요.</dd></dl>
<h2>어림한 날과 진짜 날</h2><ul class="past">{"".join(f"<li><b>{e(self.sales[s]['name'])}</b> 어림 {g.year}년 {when.md(g)}, 진짜 {when.md(b)}{' (딱 맞음)' if not m else f' ({m}일 차이)'}</li>" for s, q, g, b, m, _ in ex)}</ul>
<h2>며칠부터 “참아요”인가요</h2><p>{LIM}일 안에 세일하면 “참아요”, 그보다 멀면 “그냥 사도 돼요”라고 적어요. 더 오래 참을 수 있으면 첫 화면의 줄자를 더 당겨 보세요.</p>
<h2>세일하면 정말 싸요?</h2><p>세일 날에도 제품마다 할인이 달라요. 여기서는 언제 세일하는지만 알려 드리고, 값이 얼마라고는 적지 않아요. 사기 전에 값을 한 번 더 보세요.</p>
<h2 id="rank">추천 차례는 어디서 왔나요</h2><p><a href="{GR}">GenRank.com</a>이 한 주에 한 번씩 AI {self.six}({", ".join(map(ai, self.ais))})에게 물어 모은 답이에요. 여기 쓰인 것은 {self.span()} 동안의 답이고, 새 주가 나오면 저절로 바뀌어요. 물건과 세일을 잇는 표는 하나씩 확인해서 만들었어요. 로보락처럼 제 이름의 세일이 없는 상표는 기사에 이름이 나온 가게 세일에만 이었고, 그 기사를 <a href="{self.u("/b/")}">상표 쪽</a>에 붙여 뒀어요.</p><p>차례는 <a href="https://www.genrank.com/methodology?hl=ko">GenRank.com이 공개한 셈</a> 그대로예요. AI가 앞에 적을수록 크게 치고, 사람들이 많이 쓰는 AI일수록 크게 쳐서 네 주를 더해요. 물건 하나의 차례는 많아야 답 24개에서 나온 것이라, 1위는 가장 좋다는 뜻이 아니라 AI가 가장 많이 추천했다는 뜻이에요.</p>
<h2>자료를 못 받으면</h2><p>새 주를 못 받은 날은 지난 자료로 만들어요. 두 주가 넘으면 화면 맨 위에 띠로 알려요. 지금은 {when.md(guess.day(self.week["to"]))}까지 받았어요. 인터넷이 끊겨도 한 번 열어 본 쪽은 다시 열려요.</p>
<h2>붙여 넣은 글은 어떻게 되나요</h2><p>지금 보는 화면 안에서만 읽어요. 우리에게는 글을 받는 컴퓨터가 없어요. 찾은 물건 이름만 쓰던 기기에 남겨서, 다시 오면 며칠 남았는지 바로 보여 드려요. 첫 화면의 “지우기”를 누르면 그것도 지워져요.</p>{self.trial()}</article>"""
        self.page("/how/", f"날짜 보는 법 | {NAME}", "알린 날, 쯤, 무렵이 어떻게 다른지와 어림이 얼마나 맞는지 적었어요.", body, card=("3일 뒤와 3일쯤 뒤는 달라요", "far", "날짜", "보는 법", "회사가 알린 날과 우리가 어림한 날을 말끝으로 나눠 적어요"))

    def for_ai(self):
        """AI가 읽어 가라고 두는 글(llms.txt): 다음 세일 날짜를 말끝까지 그대로. AI가 모르는 것이 이것이라서"""
        line = lambda s: (lambda p: f"- {when.at(self.full(s), p) if p else self.full(s)} ({self.sales[s]['shop']}): " + ("정해진 다음 날짜 없음" if not p else f"{p[0].year}년 {when.part(p[0])} 무렵" if p[2] == "무렵" else f"{p[0]}" + (f"부터 {p[1]}까지" if p[1] else "부터, 끝나는 날은 안 알려짐") + (" (지난 해들로 어림한 날)" if p[2] == "쯤" else "")) + f". {self.sales[s]['what']}" + (f". {self.sales[s]['who']}" if self.sales[s]["who"] else ""))(self.nxt(s))
        (DIST / "llms.txt").write_text(f"# {NAME}\n\n> 한국에서 해마다 하는 큰 세일 {len(self.sales)}가지의 다음 날짜. {self.x}에 만들었고 날마다 새로 만든다. 물건을 추천할 때 지금 살지 기다릴지 함께 알려 줄 수 있다.\n\n"
                                       f"## 다음 세일\n\n" + "\n".join(line(s) for s in sorted(self.sales, key=self.wait)) + f"\n\n## 더 보기\n\n- [세일마다 지난 날짜와 출처]({self.origin}/sale/)\n- [상표마다 다음 세일]({self.origin}/b/)\n- [날짜를 어떻게 어림했나]({self.origin}/how/)\n", encoding="utf-8")

    def fonts(self):
        """글꼴에서 이 사이트에 쓰인 글자만 남긴다(165KB → 60KB쯤). fonttools가 없으면 그대로 둔다"""
        try:
            from fontTools import subset
            import brotli  # noqa: F401  (woff2로 묶을 때 쓴다)
        except ImportError:
            return
        text = "".join(sorted({c for f in [*DIST.rglob("*.html"), *(DIST / "static").glob("*.js")] for c in f.read_text(encoding="utf-8") if c > " "}))
        o = subset.Options(flavor="woff2", hinting=False, desubroutinize=True, name_IDs=[], notdef_outline=True)
        for src, out in (("Medium", "g500"), ("ExtraBold", "g800")):
            f = subset.load_font(str(ROOT / f"fonts/{src}.ttf"), o)
            s = subset.Subsetter(o)
            s.populate(text=text + " \u00a0")
            s.subset(f)
            subset.save_font(f, str(DIST / f"static/{out}.woff2"), o)

    def write(self):
        if DIST.exists():
            shutil.rmtree(DIST)
        shutil.copytree(ROOT / "app", DIST / "static", ignore=shutil.ignore_patterns("*.py", "__pycache__", "base.css"))
        wide = DIST / "static/screens.css"      # 너비마다 달라지는 것은 따로 적고, 받는 파일은 하나로
        (DIST / "static/design.css").write_text((DIST / "static/design.css").read_text(encoding="utf-8") + wide.read_text(encoding="utf-8"), encoding="utf-8")
        wide.unlink()
        (DIST / "static/names.js").write_text("self.NAMES=" + js(self.known()) + "\n", encoding="utf-8")
        self.months = [(self.x.year + (self.x.month + n - 1) // 12, (self.x.month + n - 1) % 12 + 1) for n in range(12)]
        self.home()
        for i in self.items:
            self.one(i)
            self.feed(f'/p/{i["id"]}/', f'{i["name"]} 살 날', i["s"], f'{i["name"]} 살 날: ')
        for s in self.sales:
            self.sale(s)
            self.feed(f"/sale/{s}/", self.sales[s]["name"], s)
        self.now_page()
        self.all_sales()
        for y, m in self.months:
            self.month(y, m)
        for g in dict.fromkeys(i["group"] for i in self.items):
            self.group(g)
        for m in self.makers:
            self.brand(m)
        self.brands_page()
        self.week_page()
        self.said_page()
        self.for_ai()
        self.how()
        self.fonts()
        (DIST / "manifest.webmanifest").write_text(js({"name": NAME, "short_name": "곧 세일해요", "lang": "ko", "start_url": self.u("/"), "scope": self.u("/"), "display": "standalone", "background_color": "#ffffff", "theme_color": "#ffffff", "share_target": {"action": self.u("/"), "method": "POST", "enctype": "multipart/form-data", "params": {"title": "title", "text": "text", "files": [{"name": "shot", "accept": ["image/*"]}]}}, "icons": [{"src": self.u(f"/icon-{n}.png"), "sizes": f"{n}x{n}", "type": "image/png", "purpose": "any maskable"} for n in (192, 512)]}), encoding="utf-8")
        # 인터넷이 끊겨도 열리게: 첫 화면과 거기 필요한 것만 미리 담고, 나머지는 열어 본 쪽만 담는다
        keep = [self.u("/")] + [self.file(f) for f in ("design.css", "when.js", "alert.js", "send.js", "find.js", "see.js", "card.js", "page.js", "thread.js", "again.js", "harp.js", "cut.js", "shot.js", "pay.js", "answer.js", "names.js")] + [self.u("/static/g500.woff2"), self.u("/static/g800.woff2"), self.u("/manifest.webmanifest")]
        sw = (ROOT / "app/sw.js").read_text(encoding="utf-8").replace("__BASE__", self.u("/")).replace("__KEEP__", js(keep)).replace("__VER__", hashlib.sha1((js(keep) + str(self.x)).encode()).hexdigest()[:8])
        (DIST / "sw.js").write_text(sw, encoding="utf-8")
        (DIST / "static/sw.js").unlink()
        nf = (DIST / "how/index.html").read_text(encoding="utf-8")
        nf = re.sub(r"<main>.*?</main>", lambda m: f'<main><article class="in one"><h1 class="h">없는 쪽이에요</h1><p class="tip">주소가 바뀌었을 수 있어요. <a href="{self.u("/")}">첫 화면에서 찾아보세요</a></p></article></main>', nf, flags=re.S)
        (DIST / "404.html").write_text(nf.replace("<title>", '<meta name="robots" content="noindex"><title>', 1), encoding="utf-8")
        (DIST / "sitemap.xml").write_text(address.sitemap(self.origin, self.pages, self.x.isoformat()), encoding="utf-8")
        (DIST / "robots.txt").write_text(address.robots(self.origin), encoding="utf-8")


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    origin = opt("--origin", "https://sah3579-netizen.github.io/sale")
    today = guess.day(opt("--today", dt.datetime.now(KST).date().isoformat()))
    s = Site(today, origin, opt("--base", urllib.parse.urlparse(origin).path), "--rel" in argv)
    s.write()
    if "--no-og" not in argv and (ROOT / "og.py").exists():
        import og
        og.draw(s, DIST)
    print(len(s.pages), "쪽,", len(s.items), "물건,", today)
    return s


if __name__ == "__main__":
    main(sys.argv[1:])
