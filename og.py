"""공유 그림(1200x630). 점 하나가 한 시간인 30일과 숫자만."""
import pathlib

from PIL import Image, ImageDraw, ImageFont

import month

ROOT = pathlib.Path(__file__).parent
INK, SUB, RED, DOT, BAND = (20, 23, 26), (82, 91, 100), (217, 43, 26), (183, 190, 197), (243, 245, 246)
X, Y, DX, DY = 64, 196, 20.4, 13.4


def font(size, bold=True):
    return ImageFont.truetype(str(ROOT / "fonts" / ("ExtraBold.ttf" if bold else "Medium.ttf")), size)


def fit(d, text, size, width):
    while size > 34 and d.textlength(text, font=font(size)) > width:
        size -= 2
    return font(size)


def card(path, small, title, cells, big="", under=(), known=0):
    im = Image.new("RGB", (1200, 630), "white")
    d = ImageDraw.Draw(im)
    d.text((64, 42), small, font=font(32, False), fill=SUB)
    d.text((64, 84), title, font=fit(d, title, 68, 1072), fill=INK)
    d.rectangle((X, Y + 9 * DY, X + 30 * DX, Y + 18 * DY), fill=BAND)
    for h in range(720):
        cx, cy = X + (h // 24 + .5) * DX, Y + (h % 24 + .5) * DY
        r, c = (6.2, RED) if h in cells else (2.6, DOT)
        if h >= known:
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=c)
    x = 740
    if big:
        f = fit(d, big, 132, 396)
        d.text((x, 214), big, font=f, fill=RED)
        w = d.textlength(big, font=f)
        d.text((x + w + 8, 214 + f.size * .56), "시간", font=font(int(f.size * .42)), fill=RED)
    for i, t in enumerate(under):
        d.text((x + 4, (388 if big else 250) + i * 46), t, font=font(32, False) if big else font(48), fill=INK if big else (INK, RED)[i % 2])
    d.text((64, 552), "나만 안 돼요?", font=font(34), fill=INK)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.quantize(32).save(path, optimize=True)


def days(path, small, title, rows, n):
    """하루가 한 칸인 띠. rows: [(이름, 기록)]. 빨간 칸이 고장 난 날."""
    im = Image.new("RGB", (1200, 630), "white")
    d = ImageDraw.Draw(im)
    d.text((64, 42), small, font=font(32, False), fill=SUB)
    d.text((64, 84), title, font=fit(d, title, 68, 1072), fill=INK)
    rows = rows[:9]
    step = min(74, 344 / max(1, len(rows)))
    x0, wide, tall = 300, 700, step * .62
    f = font(int(min(34, step * .74)))
    for i, (name, rec) in enumerate(rows):
        y = 196 + i * step
        d.text((64, y + tall / 2), name, font=fit(d, name, f.size, 220) if d.textlength(name, font=f) > 220 else f, fill=INK, anchor="lm")
        for k in range(n):
            x = x0 + k * wide / n
            d.rectangle((x, y, x + wide / n - 4, y + tall), fill=RED if rec["min"].get(k, 0) >= month.RED else (230, 234, 237))
        d.text((1136, y + tall / 2), f"{month.days(rec)}일", font=f, fill=RED, anchor="rm")
    d.text((64, 556), "나만 안 돼요?", font=font(34), fill=INK)
    d.text((1136, 562), f"빨간 칸이 고장 난 날, 일하는 {n}일", font=font(28, False), fill=RED, anchor="ra")
    path.parent.mkdir(parents=True, exist_ok=True)
    im.quantize(32).save(path, optimize=True)


def only(path, names):
    """첫 화면: 물음 하나, 답 하나, 안 되는 것을 누르는 칸들."""
    im = Image.new("RGB", (1200, 630), "white")
    d = ImageDraw.Draw(im)
    d.text((60, 58), "나만", font=font(104), fill=INK)
    d.text((60 + d.textlength("나만 ", font=font(104)), 58), "안 돼요?", font=font(104), fill=RED)
    d.text((62, 214), "아니요, 다 안 돼요.", font=font(58), fill=INK)
    for k, t in enumerate(("지금 고장인지 바로 물어보고", "대신 쓸 곳을 열어 드려요")):
        d.text((62, 318 + k * 48), t, font=font(35, False), fill=SUB)
    d.text((62, 540), "챗GPT, 노션, 줌이 갑자기 안 될 때", font=font(33), fill=INK)
    for k, n in enumerate(names[:12]):
        x, y, down = 706 + k % 2 * 226, 60 + k // 2 * 87, n == "챗GPT"
        d.rectangle((x, y, x + 214, y + 76), fill=RED if down else "white", outline=RED if down else INK, width=3)
        d.text((x + 15, y + 11), n, font=font(26), fill="white" if down else INK)
        d.text((x + 15, y + 44), "고장" if down else "정상", font=font(20, False), fill="white" if down else SUB)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.quantize(32).save(path, optimize=True)


def icon(path, size):
    """홈 화면과 탭에 쓰는 표시: 달력에 빨간 날 하나."""
    k = size / 192
    im = Image.new("RGB", (size, size), "white")
    d = ImageDraw.Draw(im)
    box = lambda x, y, w, h, c: d.rectangle((x * k, y * k, (x + w) * k - 1, (y + h) * k - 1), fill=c)
    box(38, 40, 116, 18, INK)
    for r in range(3):
        for c in range(3):
            red = (r, c) == (1, 1)
            box(38 + c * 40, 64 + r * 30, 36, 26, RED if red else (207, 213, 218))
    im.save(path, optimize=True)


def draw(site, out):
    for n in (192, 512):
        icon(out.parent / f"icon-{n}.png", n)
    c0 = next(c for c in site.data if any(r["s"]["rec"] for r in c["rows"]))
    lead = lambda c: max((r["s"]["rec"] for r in c["rows"] if r["s"]["rec"] and r["s"]["rec"]["full"]), key=lambda x: x["hours"], default=None)
    ask = ("30일 720시간", "몇 시간일까?")
    some = next(r["s"]["rec"] for r in c0["rows"] if r["s"]["rec"])
    first, n = site.stack()
    many, named = len(site.w.workdays), site.named()
    only(out / "home.png", [s["name"] for s in sorted((r["s"] for _, r in site.services.values()), key=lambda s: (-named[s["id"]], s["name"]))])
    card(out / "facts.png", "AI 답에 나온 횟수와 고장 시간을 나란히", "이번에 알게 된 것", some["cells"], under=ask, known=some["known"])
    card(out / "how.png", "회사가 스스로 올린 고장 글을 시간으로", "이렇게 세요", some["cells"], under=ask, known=some["known"])
    card(out / "said.png", "AI 답에 나온 말과 회사가 올린 기록을 나란히", "‘안정적’이라던 곳, 정말 고장 안 났을까?", some["cells"], under=ask, known=some["known"])
    card(out / "now.png", "갑자기 안 될 때 여는 곳", "지금 고장 난 곳 있나요?", some["cells"], under=("상태 페이지에", "바로 물어요"), known=some["known"])
    card(out / "mine.png", "품목마다 AI 답에 가장 많이 나온 것을 다 쓴다면", "내가 쓰는 것, 하나라도 고장?", set().union(*[s["rec"]["cells"] for s in first]), str(n), ("30일 720시간 가운데", "하나라도 고장이던 시간"))
    line = lambda rows: [(r["s"]["name"], r["s"]["rec"]) for r in rows if r["s"]["rec"]]
    for c in site.data:
        for q in c["qs"]:
            days(out / f"q-{q['slug']}.png", "AI에게 이렇게 물으면 나오는 곳들의 지난 한 달", f"“{q['text']}”", line(q["rows"]), many)
        r = lead(c)
        if len(line(c["rows"])) > 1:
            days(out / f"{c['key']}.png", "AI가 추천한 곳들과 일한 지난 한 달", f"{c['name']}, 빨간 날은 며칠?", line(c["rows"]), many)
            continue
        card(out / f"{c['key']}.png", "AI가 많이 추천한 서비스끼리", f"{c['name']} 고장 시간", r["cells"] if r else set(), under=ask, known=r["known"] if r else 0)
    for c, r in site.services.values():
        rec = r["s"]["rec"]
        card(out / f"{r['s']['id']}.png", f"{c['name']}, {site.w.label}", f"{r['s']['name']}, 나만 안 돼요?", rec["cells"], str(rec["hours"]), ("30일 720시간 가운데" if rec["full"] else f"기록이 있는 {rec['span']}일 가운데", "고장 글이 걸려 있던 시간"), rec["known"])
