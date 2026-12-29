"""공유 그림(1200x630)을 그린다. 점 천 개와 빨간 점, 제품 이름, 숫자만."""
import pathlib

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).parent
INK, RED, DOT = (20, 23, 26), (217, 43, 26), (183, 190, 197)


def font(size, bold=True):
    for p in ([ROOT / "fonts" / ("ExtraBold.ttf" if bold else "Medium.ttf")] + ["/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]):
        if pathlib.Path(p).exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default(size)


def fit(d, text, size, width):
    while size > 34 and d.textlength(text, font=font(size)) > width:
        size -= 2
    return font(size)


def card(path, small, title, rate=None, spots=(), fmt=str):
    im = Image.new("RGB", (1200, 630), "white")
    d = ImageDraw.Draw(im)
    d.text((64, 50), small, font=font(32, False), fill=(82, 91, 100))
    d.text((64, 96), title, font=fit(d, title, 68, 1072), fill=INK)
    p = 14.4
    x0, y0 = 64, 214
    for y in range(20):
        for x in range(50):
            cx, cy = x0 + (x + .5) * p, y0 + (y + .5) * p
            d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=DOT)
    for x, y in spots:
        cx, cy = x0 + (x + .5) * p, y0 + (y + .5) * p
        d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=RED)
    if rate is not None:
        d.text((832, 240), fmt(rate) + "개", font=font(120), fill=RED)
        d.text((836, 392), "후기 1,000개 가운데", font=font(32, False), fill=INK)
        d.text((836, 434), "고장 이야기", font=font(32, False), fill=INK)
    else:
        d.text((832, 262), "후기 1,000개", font=font(48), fill=INK)
        d.text((832, 326), "고장은 몇 개?", font=font(48), fill=RED)
    d.text((64, 548), "그거, 고장 안 나요?", font=font(34), fill=INK)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.quantize(32).save(path, optimize=True)


def draw(data, out, fmt):
    from build import spots
    guess = spots(8, "home")
    card(out / "home.png", "AI가 골라 준 가전, 결제하기 전에", "그거, 고장 안 나요?", spots=guess)
    card(out / "facts.png", "AI가 부른 횟수와 고장 이야기를 나란히", "이번 주에 알게 된 것", spots=guess)
    card(out / "how.png", "후기에서 고장만 골라 세는 법", "이렇게 세요", spots=guess)
    for c in data:
        card(out / f"{c['key']}.png", "AI가 많이 추천한 제품끼리", f"{c['name']} 고장 이야기", spots=guess)
        for p in [r["p"] for r in c["rows"] if r["p"]] + c["silent"]:
            card(out / f"{p['id']}.png", c["name"], p["name"], p["rate"], spots(p["rate"], p["id"]), fmt)
