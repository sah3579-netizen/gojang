"""공유 그림(1200x630). 점 하나가 한 시간인 30일과 숫자만."""
import pathlib

from PIL import Image, ImageDraw, ImageFont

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
    d.text((64, 552), "그거, 고장 안 나요?", font=font(34), fill=INK)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.quantize(32).save(path, optimize=True)


def draw(site, out):
    c0 = next(c for c in site.data if any(r["s"]["rec"] for r in c["rows"]))
    lead = lambda c: max((r["s"]["rec"] for r in c["rows"] if r["s"]["rec"] and r["s"]["rec"]["full"]), key=lambda x: x["hours"], default=None)
    ask = ("30일 720시간", "몇 시간일까?")
    some = next(r["s"]["rec"] for r in c0["rows"] if r["s"]["rec"])
    card(out / "home.png", "AI가 골라 준 서비스, 구독하기 전에 1분만요", "그거, 고장 안 나요?", some["cells"], under=ask, known=some["known"])
    card(out / "facts.png", "AI가 부른 횟수와 고장 시간을 나란히", "이번에 알게 된 것", some["cells"], under=ask, known=some["known"])
    card(out / "how.png", "회사가 스스로 올린 고장 글을 시간으로", "이렇게 세요", some["cells"], under=ask, known=some["known"])
    first, n = site.stack()
    card(out / "mine.png", "AI가 품목마다 가장 많이 부른 것을 다 쓴다면", "내가 쓰는 것, 하나라도 고장?", set().union(*[s["rec"]["cells"] for s in first]), str(n), ("30일 720시간 가운데", "하나라도 고장이던 시간"))
    for c in site.data:
        r = lead(c)
        card(out / f"{c['key']}.png", "AI가 많이 추천한 서비스끼리", f"{c['name']} 고장 시간", r["cells"] if r else set(), under=ask, known=r["known"] if r else 0)
    for c, r in site.services.values():
        rec = r["s"]["rec"]
        card(out / f"{r['s']['id']}.png", f"{c['name']}, {site.w.label}", r["s"]["name"], rec["cells"], str(rec["hours"]), ("30일 720시간 가운데" if rec["full"] else f"기록이 있는 {rec['span']}일 가운데", "고장 글이 걸려 있던 시간"), rec["known"])
