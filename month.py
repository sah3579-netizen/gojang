"""첫 화면의 한 달 달력: AI가 품목마다 가장 많이 추천한 곳들로 한 달을 일했다면 며칠이 고장 난 날(빨간 날)이었을까.

일하는 시간은 평일 9시~18시(공휴일 빼고). 그 시간에 고장 글이 한 시간 넘게 걸려 있던 날이 빨간 날이다.
화면에서 자리를 바꾸면 static/month.js가 같은 셈을 다시 한다.
"""
import datetime as dt
import html

OPEN, CLOSE, RED = 9, 18, 60      # 일하는 시간, 몇 분부터 빨간 날인가
WEEK = "월화수목금"
SEAT = {k: i for i, k in enumerate(("ai-chat", "projects", "ai-coding", "groupware", "design", "website", "meeting", "ai-video", "automation", "support"))}      # 품목마다 맡는 악기(icons.py, song.py의 차례)
e = html.escape


def pct(n, total):
    """백분율. 반은 올린다(화면의 자바스크립트와 같게)."""
    return int(n / total * 100 + .5)


def minutes(hits, w, read):
    """고장 글들이 일하는 시간에 걸려 있던 분. {일하는 날 차례: 분}. 겹친 시간은 한 번만 센다."""
    out = {}
    for i, d in enumerate(w.workdays):
        a0 = w.start + dt.timedelta(days=d, hours=OPEN)
        on = set()
        for h in hits:
            a, b = ((t - a0).total_seconds() / 60 for t in (h["from"], h["to"] or read))
            on.update(range(max(0, int(a)), min((CLOSE - OPEN) * 60, -int(-b // 1))))
        if on:
            out[i] = len(on)
    return out


def days(rec):
    """이 서비스 하나의 빨간 날 수."""
    return sum(m >= RED for m in rec["min"].values())


def reds(services):
    """여럿을 함께 쓸 때의 빨간 날. {일하는 날 차례: [오래 걸린 차례로 서비스]}"""
    out = {}
    for s in services:
        for d, m in s["rec"]["min"].items():
            if m >= RED:
                out.setdefault(d, []).append((m, s))
    return {d: [s for _, s in sorted(out[d], key=lambda x: -x[0])] for d in sorted(out)}


def short(name):
    """달력 칸에 들어갈 이름. 긴 두 낱말 이름은 뒤쪽만 (깃허브 코파일럿 → 코파일럿)."""
    return name.split()[-1] if len(name) > 6 and " " in name else name


def weeks(w):
    """달력의 줄. 월요일부터 금요일까지 (날짜, 일하는 날 차례 | "off" 공휴일 | None 30일 밖)."""
    order = {w.days[d]: i for i, d in enumerate(w.workdays)}
    a = w.days[w.workdays[0]]
    a -= dt.timedelta(days=a.weekday())
    out = []
    while a <= w.days[w.workdays[-1]]:
        five = [a + dt.timedelta(days=i) for i in range(5)]
        out.append([(d, order.get(d, "off" if d in w.days else None)) for d in five])
        a += dt.timedelta(days=7)
    return out


def calendar(w, red, text=None):
    """달력. 빨간 날에는 그날 고장 난 곳의 이름이 적히고, 누르면 무슨 일이었는지 보인다. text(차례)를 주면 그 글을 적고 누를 수 없게 한다."""
    out = "".join(f'<span class="wd">{x}</span>' for x in WEEK)
    seen, k = None, 0
    for row in weeks(w):
        for d, i in row:
            if i is None:
                out += '<span class="day out"></span>'
                continue
            n = f"{d.month}/{d.day}" if d.month != seen else str(d.day)
            seen = d.month
            when = f"{d.month}월 {d.day}일 {WEEK[d.weekday()]}요일"
            if i == "off":
                out += f'<span class="day off"><b>{n}</b> <span>쉬는 날</span></span>'
                continue
            who = red.get(i, [])
            say = "" if not who else text(i) if text else short(who[0]["name"]) + (f" +{len(who) - 1}" if len(who) > 1 else "")
            label = f"{when}, {', '.join(s['name'] for s in who)} 고장 난 날" if who else f"{when}, 별일 없던 날"
            tag, more = ("span", ' role="img"') if text else ("button", f' data-d="{i}"')
            out += f'<{tag} class="day{" red" if who else ""}"{more}{f' style="--i:{k}"' if who else ""} aria-label="{e(label)}"><b>{n}</b> <span>{e(say)}</span></{tag}>'
            k += bool(who)
    return f'<div class="cal"{"" if text else ' id="cal"'} role="group" aria-label="일하는 날 {len(w.workdays)}일">{out}</div>'


def bars(rec, n):
    """한 줄에 하루가 한 칸인 띠. 빨간 칸이 빨간 날."""
    red = "".join(f"M{d * 10} 0h9v8h-9z" for d, m in rec["min"].items() if m >= RED)
    return f'<svg class="bars" viewBox="0 0 {n * 10 - 1} 8" preserveAspectRatio="none" aria-hidden="true"><path class="bg" d="{"".join(f"M{d * 10} 0h9v8h-9z" for d in range(n))}"/><path class="on" d="{red}"/></svg>'


def row(name, c, pct, gr, page, rec, n):
    """AI가 추천한 한 곳: 이름, 무슨 일을 맡았는지, AI 답에 나온 비율, 빨간 날."""
    return (f'<li><span class="who"><b>{e(name)}</b></span> <span class="job">{e(c["name"])}</span> '
            f'<a class="gr" href="{gr}" rel="noopener" aria-label="{e(name)}, AI 답의 {pct}%. GenRank.com에서 보기">{pct}%</a> '
            f'<a class="h" href="{page}"><b>{days(rec)}</b>일</a>{bars(rec, n)}</li>')
