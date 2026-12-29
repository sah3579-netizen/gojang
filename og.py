"""공유 그림(1200x630). 점 하나가 한 시간인 30일과 숫자만."""
import pathlib

from PIL import Image, ImageDraw, ImageFont

from band import LINE, SCORE, SEAT, spans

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


def score(path, small, title, rows):
    """악보 그림. rows: [(이름, 악기 번호, 기록)]. 검은 줄이 음표, 빨간 칸이 망가진 시간."""
    im = Image.new("RGB", (1200, 630), "white")
    d = ImageDraw.Draw(im)
    d.text((64, 42), small, font=font(32, False), fill=SUB)
    d.text((64, 84), title, font=fit(d, title, 68, 1072), fill=INK)
    rows = rows[:10]
    step = min(84, 344 / max(1, len(rows)))
    x0, wide, tall = 300, 836, step * .7
    f = font(int(min(34, step * .72)))
    for i, (name, n, rec) in enumerate(rows):
        y = 196 + i * step
        d.text((64, y + tall / 2), name, font=fit(d, name, f.size, 220) if d.textlength(name, font=f) > 220 else f, fill=INK, anchor="lm")
        d.rectangle((x0, y, x0 + wide, y + tall), fill=BAND)
        at = lambda h: x0 + h / 720 * wide
        thick = max(2, tall / 12)
        for t, v, long in SCORE[n]["notes"]:
            a, b = at(t * 24), at((t + long) * 24) - 1
            yy = y + tall * (.9 - v * .8)
            quiet = t * 24 < rec["known"]
            d.rectangle((a, yy - thick / 2, max(a + 1.5, b), yy + thick / 2), fill=DOT if quiet else INK)
        for a, b in spans(rec["cells"]):
            d.rectangle((at(a), y, max(at(a) + 2, at(b)), y + tall), fill=RED)
    d.text((64, 556), "그거, 고장 안 나요?", font=font(34), fill=INK)
    d.text((1136, 562), "빨간 칸은 고장 나서 노래가 망가진 시간", font=font(28, False), fill=RED, anchor="ra")
    path.parent.mkdir(parents=True, exist_ok=True)
    im.quantize(32).save(path, optimize=True)


def icon(path, size):
    """홈 화면과 탭에 쓰는 표시: 음표 몇 줄 사이에 빨간 칸 하나."""
    k = size / 192
    im = Image.new("RGB", (size, size), "white")
    d = ImageDraw.Draw(im)
    box = lambda x, y, w, h, c: d.rectangle((x * k, y * k, (x + w) * k - 1, (y + h) * k - 1), fill=c)
    for x, y, w in ((30, 106, 26), (58, 82, 22), (136, 94, 26), (112 + 24, 122, 14)):
        box(x, y, w, 15, INK)
    box(86, 38, 42, 116, RED)
    im.save(path, optimize=True)


def draw(site, out):
    for n in (192, 512):
        icon(out.parent / f"icon-{n}.png", n)
    c0 = next(c for c in site.data if any(r["s"]["rec"] for r in c["rows"]))
    lead = lambda c: max((r["s"]["rec"] for r in c["rows"] if r["s"]["rec"] and r["s"]["rec"]["full"]), key=lambda x: x["hours"], default=None)
    ask = ("30일 720시간", "몇 시간일까?")
    some = next(r["s"]["rec"] for r in c0["rows"] if r["s"]["rec"])
    top = lambda c: next(r for r in c["rows"] if r["s"]["rec"])
    score(out / "home.png", "AI가 많이 추천한 서비스들의 30일을 30초 노래로", "고장 나면 탁 치세요", [(top(c)["s"]["name"], SEAT[c["key"]], top(c)["s"]["rec"]) for c in site.data if any(r["s"]["rec"] for r in c["rows"])])
    card(out / "facts.png", "AI 답에 나온 횟수와 고장 시간을 나란히", "이번에 알게 된 것", some["cells"], under=ask, known=some["known"])
    card(out / "how.png", "회사가 스스로 올린 고장 글을 시간으로", "이렇게 세요", some["cells"], under=ask, known=some["known"])
    card(out / "said.png", "AI 답에 나온 말과 회사가 올린 기록을 나란히", "‘안정적’이라던 곳, 정말 고장 안 났을까?", some["cells"], under=ask, known=some["known"])
    card(out / "now.png", "갑자기 안 될 때 여는 곳", "지금 고장 난 곳 있나요?", some["cells"], under=("상태 페이지에", "바로 물어요"), known=some["known"])
    first, n = site.stack()
    card(out / "mine.png", "품목마다 AI 답에 가장 많이 나온 것을 다 쓴다면", "내가 쓰는 것, 하나라도 고장?", set().union(*[s["rec"]["cells"] for s in first]), str(n), ("30일 720시간 가운데", "하나라도 고장이던 시간"))
    line = lambda rows: [(r["s"]["name"], LINE[i], r["s"]["rec"]) for i, r in enumerate([r for r in rows if r["s"]["rec"]][:10])]
    for c in site.data:
        for q in c["qs"]:
            score(out / f"q-{q['slug']}.png", "AI에게 이렇게 물으면 나오는 곳들의 지난 30일", f"“{q['text']}”", line(q["rows"]))
        r = lead(c)
        if len(line(c["rows"])) > 1:
            score(out / f"{c['key']}.png", "AI가 추천한 곳들이 연주하는 지난 30일", f"{c['name']}, 고장은 몇 시간?", line(c["rows"]))
            continue
        card(out / f"{c['key']}.png", "AI가 많이 추천한 서비스끼리", f"{c['name']} 고장 시간", r["cells"] if r else set(), under=ask, known=r["known"] if r else 0)
    for c, r in site.services.values():
        rec = r["s"]["rec"]
        card(out / f"{r['s']['id']}.png", f"{c['name']}, {site.w.label}", r["s"]["name"], rec["cells"], str(rec["hours"]), ("30일 720시간 가운데" if rec["full"] else f"기록이 있는 {rec['span']}일 가운데", "고장 글이 걸려 있던 시간"), rec["known"])
