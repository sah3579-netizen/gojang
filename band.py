"""밴드 화면 조각. 하루가 1초, 한 시간이 24분의 1초. 고장 글이 걸려 있던 시간에는 그 악기가 렉 걸리고 노래가 망가진다.
탁 치면 그 자리가 덜 고장 나는 곳으로 바뀐다(static/band.js).

음표는 data/score.json(song.py가 적은 것)에서 온다. 가로 한 칸이 한 시간이라 720칸이 30초다.
"""
import html
import json
import pathlib

import icons

ROOT = pathlib.Path(__file__).parent
HOURS, TALL = 720, 40
SCORE = json.loads((ROOT / "data" / "score.json").read_text(encoding="utf-8"))
SEAT = {k: i for i, k in enumerate(("ai-chat", "projects", "ai-coding", "groupware", "design", "website", "meeting", "ai-video", "automation", "support"))}
LINE = (0, 9, 1, 8, 3, 4, 7, 6, 2, 5)      # 품목이나 질문 하나로 만든 밴드가 앉는 차례: 휘파람, 베이스, 피아노, 드럼, 기타부터
e = html.escape


def notes(i):
    """악기 하나의 음표 줄. [몇 초, 높이, 길이] → 가로줄"""
    return "".join(f"M{t * 24:.4g} {36 - y * 32:.3g}h{max(1.6, d * 24 - 1):.3g}" for t, y, d in SCORE[i]["notes"])


def symbols():
    """한 쪽에 한 번만 넣는 그림: 악기 열 개와 음표 열 줄."""
    return ('<svg width="0" height="0" aria-hidden="true" style="position:absolute">' + icons.symbols()
            + "<defs>" + "".join(f'<path id="n{i}" d="{notes(i)}"/>' for i in range(len(SCORE))) + "</defs></svg>")


def spans(cells):
    """켜진 시간들 → [[시작, 끝], ...]"""
    out = []
    for h in sorted(cells):
        if out and out[-1][1] == h:
            out[-1][1] = h + 1
        else:
            out.append([h, h + 1])
    return out


def rects(cells):
    return "".join(f"M{a} 0h{max(2, b - a)}v{TALL}H{a}z" for a, b in spans(cells))


def pct(n, total):
    """백분율. 반은 올린다(화면의 자바스크립트와 같게)."""
    return int(n / total * 100 + .5)


def tall(hours):
    """고장이 길수록 줄이 굵다. 0시간이면 13, 96시간이면 46(화면의 자바스크립트와 같은 셈)."""
    return int(13 + min(33, 3.4 * hours ** .5) + .5)


def part(i, n, rec, label):
    """한 줄: 검은 음표, 빨간 빈칸. 아래 겹은 흐리게, 위 겹은 연주가 지나간 만큼만 진하게 보인다. 아래 겹의 빨간 칸은 화면에서 채운다."""
    r = rects(rec["cells"])
    svg = lambda cls, inner: f'<svg class="{cls}" viewBox="0 0 {HOURS} {TALL}" preserveAspectRatio="none">{inner}</svg>'
    use = f'<use href="#n{n}"/>'
    left, right = rec["known"], HOURS - rec["last"]
    return (f'<div class="part" role="img" aria-label="{e(label)}">' + svg("ghost", use + '<path class="out"/>')
            + svg("real", f'{use}<path class="out" d="{r}"/><clipPath id="k{i}"><path/></clipPath><g class="miss" clip-path="url(#k{i})">{use}</g>')
            + f'<i class="unk" style="width:{left / HOURS * 100:.2f}%"></i><i class="unk r" style="width:{right / HOURS * 100:.2f}%"></i></div>')


def seat(i, n, c, items, solo=False, alone=False):
    """악기 하나를 맡은 서비스 한 줄. items는 그 품목에서 기록이 있는 것들, 첫째가 앉는다."""
    x = items[0]
    rec, ins = x["rec"], SCORE[n]["name"]
    few = f'{rec["span"]}일 치만' if not rec["full"] else ""
    return (f'<li class="seat{" long" if len(x["name"]) > 6 else ""}" data-n="{n}" style="--w:{1.8 + 2.4 * (1 if alone else x["n"] / x["total"]):.2f};--t:{tall(rec["hours"])}px"><span class="ic"><svg viewBox="0 0 24 24" width="24" height="24"><use href="#i{n}"/></svg></span> '
            f'<span class="who{"" if solo else " can"}"><b>{e(x["name"])}</b></span> <span class="ins"><i>{e(ins)}</i> <i class="few">{few}</i></span> '
            f'<a class="gr" href="{x["gr"]}" rel="noopener" aria-label="{e(x["name"])}, AI 답 {x["total"]}개 중 {x["n"]}개. GenRank.com에서 보기">{pct(x["n"], x["total"])}%</a> '
            f'<a class="h" href="{x["page"]}"><b>{rec["hours"]}</b>시간</a>' + part(i, n, rec, f'{x["name"]} 지난 30일 고장 글 {rec["hours"]}시간') + "</li>")
