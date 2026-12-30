"""공유 그림(1200x630)과 아이콘. 가격표 하나에 답을 크게."""
import pathlib

from PIL import Image, ImageDraw, ImageFont

import guess
import when

ROOT = pathlib.Path(__file__).parent
INK, RED, TAPE, TAG = (23, 24, 26), (221, 44, 24), (255, 213, 30), (236, 234, 228)
FILL = {"on": (RED, "white"), "soon": (TAPE, INK), "far": (INK, "white")}


def font(size, bold=True):
    return ImageFont.truetype(str(ROOT / "fonts" / ("ExtraBold.ttf" if bold else "Medium.ttf")), size)


def fit(d, text, size, width, bold=True):
    while size > 30 and d.textlength(text, font=font(size, bold)) > width:
        size -= 2
    return font(size, bold)


def tag(d, box, fill, hole="white", cut=70):
    """옆으로 누운 가격표"""
    x0, y0, x1, y1 = box
    d.polygon([(x0 + cut, y0), (x1, y0), (x1, y1), (x0 + cut, y1), (x0, y1 - (y1 - y0) * .26), (x0, y0 + (y1 - y0) * .26)], fill=fill)
    cy = (y0 + y1) / 2
    r = 22 if cut > 50 else 13
    d.ellipse((x0 + cut * .8 - r, cy - r, x0 + cut * .8 + r, cy + r), fill=hole)


def card(path, top, c, a, b, line):
    im = Image.new("RGB", (1200, 630), "white")
    d = ImageDraw.Draw(im)
    f = fit(d, top, 60, 1072)
    d.text((64, 44), top, font=f, fill=INK)
    bg, fg = FILL[c]
    tag(d, (64, 150, 1200, 566), bg)
    f = fit(d, max(a, b, key=len), 136, 940)
    d.text((190, 168), a, font=f, fill=fg)
    d.text((190, 168 + f.size * 1.05), b, font=f, fill=fg)
    d.text((194, 492), line, font=fit(d, line, 36, 960), fill=fg)
    d.text((64, 580), "그거 곧 세일해요", font=font(28), fill=INK)
    im.save(path, optimize=True)


def home(path):
    """첫 화면: 날짜가 지나도 틀리지 않게, 묻는 말과 나올 수 있는 답 셋만"""
    im = Image.new("RGB", (1200, 630), "white")
    d = ImageDraw.Draw(im)
    f = font(136)
    d.text((56, 26), "AI가 골라 준 거,", font=f, fill=INK)
    d.text((56, 166), "지금 사도 돼요?", font=f, fill=INK)
    y, w = 342, 80
    d.rectangle((0, y, 1200, y + 112), fill=TAPE)
    d.rectangle((0, y, 1200, y + 5), fill=INK)
    d.rectangle((0, y + 107, 1200, y + 112), fill=INK)
    d.rectangle((0, y, 150, y + 112), fill=INK)
    for n in range(13):
        x = 200 + n * w
        d.rectangle((x - 2, y, x + 2, y + 28), fill=INK)
        d.rectangle((x + w / 2 - 1, y, x + w / 2 + 1, y + 16), fill=INK)
        f = font(40 if n == 3 else 31)
        d.text((x - d.textlength(str(n), font=f) / 2, y + (38 if n == 3 else 44)), str(n), font=f, fill=RED if n == 3 else INK)
    d.rectangle((200 + 3 * w - 42, y - 12, 200 + 3 * w + 42, y + 124), outline=RED, width=8)
    for n, (c, t) in enumerate((("on", "지금 세일 중"), ("soon", "3일만 참아요"), ("far", "그냥 사도 돼요"))):
        bg, fg = FILL[c]
        x0 = 56 + n * 372
        tag(d, (x0, 494, x0 + 346, 600), bg, cut=34)
        d.text((x0 + 98, 520), t, font=fit(d, t, 40, 236), fill=fg)
    im.save(path, optimize=True)


def icon(path, n):
    s = 4
    im = Image.new("RGB", (n * s, n * s), TAPE)
    d = ImageDraw.Draw(im)
    q = n * s
    p = lambda *a: [(x * q, y * q) for x, y in a]
    d.polygon(p((.50, .16), (.74, .30), (.74, .82), (.26, .82), (.26, .30)), fill=RED)
    d.ellipse((.455 * q, .25 * q, .545 * q, .34 * q), fill=TAPE)
    f = font(int(q * .30))
    d.text((q / 2 - d.textlength("곧", font=f) / 2, q * .40), "곧", font=f, fill="white")
    im.resize((n, n), Image.LANCZOS).save(path, optimize=True)


def draw(site, dist):
    (dist / "og").mkdir(exist_ok=True)
    for n in (192, 512):
        icon(dist / f"icon-{n}.png", n)
    home(dist / "og/home.png")
    s = site.told()
    if s:
        card(dist / "og/said.png", f"AI가 준 답 {s['answers']:,}개 가운데", "on" if s["start"] else "far", "세일 날을", f"알려 준 답 {s['start']:,}개", f"GenRank.com {when.md(guess.day(site.said['week']))} 주 자료로 셌어요")
    card(dist / "og/cal.png", "회사가 알린 날과 어림한 날을 나눠 적은", "soon", "세일 달력", f"{site.x.year if site.x.month < 12 else site.x.year + 1}년", "달마다, 물건마다 다음 세일 날짜")
    for name, words in site.cards.items():      # 갈래, 달, 이번 주처럼 물건 하나가 아닌 쪽들
        card(dist / f"og/{name}.png", *words)
    for i in site.items:
        s = i["s"]
        c, a, b, t = when.big(site.nxt(s), site.x, site.sales[s]["name"] if s else "", site.short(i))
        card(dist / f"og/p-{i['id']}.png", f"{i['name']}, 지금 살까요?", c, a, b, t)
    for m in site.makers:
        c, a, b, t = when.big(site.nxt(m["s"]), site.x, site.sales[m["s"]]["name"] if m["s"] else "", m["name"])
        card(dist / f"og/b-{m['key']}.png", f"{m['name']} 세일, 언제 해요?", c, a, b, t)
    for s, S in site.sales.items():
        c, a, b, t = when.sale(site.nxt(s), site.x, S["name"])
        card(dist / f"og/s-{s}.png", f"{S['name']}, 언제 해요?", c, a, b, t)
