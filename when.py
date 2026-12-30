"""날짜로 하는 말. app/when.js와 글자 하나까지 같다(tests/test_when.py가 견준다). 자바스크립트가 없어도, 검색 로봇이 읽어도 같은 답이 나오게 한다."""
import datetime as dt
import math
import re

DAY = dt.timedelta(days=1)


def md(d):
    return f"{d.month}월 {d.day}일"


def sl(d):
    return f"{d.month}/{d.day}"


def wd(d):
    return "월화수목금토일"[d.weekday()] + "요일"


def part(d):
    return f"{d.month}월 " + ("초" if d.day <= 10 else "중순" if d.day <= 20 else "말")


def jo(w, a, b):
    c = re.sub(r"[^0-9a-zA-Z가-힣]+$", "", w)[-1:]
    if "가" <= c <= "힣":
        return w + (a if (ord(c) - 44032) % 28 else b)
    return w + (a if c.lower() in "lmnr136780" and c else b)


def half(n):
    """자바스크립트의 Math.round처럼 반은 올린다"""
    return int(n / 30 + .5)


def at(name, p):
    """어디서 하는지가 중요한 박람회는 이름 뒤에 곳을 붙인다"""
    return f"{name}({p[3]})" if p and len(p) > 3 and p[3] else name


def end(p):
    return p[1] or p[0] + DAY * 60


def on(P, x):
    return next((p for p in P if p[2] != "무렵" and p[0] <= x <= end(p)), None)


def nxt(P, x):
    return next((p for p in P if end(p) >= x), None)


def left(p, x):
    return max(0, (p[0] - x).days)


def chip(p, x):
    if not p:
        return "no", "날짜 못 찾음"
    n = left(p, x)
    if p[2] == "무렵":
        return ("soon" if n <= 30 else ""), part(p[0]) + " 무렵"
    if not n:
        return "on", "세일 중" if p[1] is None else "오늘까지" if p[1] == x else f"세일 중 ~{sl(p[1])}"
    z = "쯤" if p[2] == "쯤" else ""
    return ("soon" if n <= 30 else ""), f"{half(n)}달{z or '쯤'} 뒤" if n > 99 else f"내일{z}" if n == 1 else f"{n}일{z} 뒤"


def hang(p, x):
    """AI 답에 다는 가격표에 들어갈 말: 곧 오는 것에는 "세일"까지 적는다"""
    c, t = chip(p, x)
    return c, f"{t} 세일" if c == "soon" and p[2] != "무렵" else t


def far(n):
    """실 길이가 곧 참을 날수다. 이틀과 반년이 한 줄에 들어오게 제곱근으로 줄인다: 이틀이면 10분의 1, 200일이면 끝까지"""
    return min(1, math.sqrt(max(0, n) / 200))


def cord(x):
    """이름에서 늘어져 가격표 구멍까지 가는 실"""
    def r(n):
        return math.floor(n + .5)
    a, s = r(30 - 28 * min(1, x * 3)), r(24 + 12 * min(1, x * 2))
    return f'<svg class="st" viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true"><path d="M{a} 0C{a} {s} {r(55 + 10 * min(1, x * 2))} {s} 100 18" vector-effect="non-scaling-stroke"/></svg>'


def label(P, x, d):
    """줄자 옆의 가격표들: 줄자를 어디로 당기든 헷갈리지 않게 "며칠 뒤"가 아니라 날짜로 적는다"""
    p, now = nxt(P, x), on(P, x + DAY * d)
    if now:
        return True, tag(now)
    if not p:
        return False, "날짜 못 찾음"
    z = "쯤" if p[2] == "쯤" else ""
    if p[2] == "무렵":
        return False, part(p[0]) + " 무렵"
    if p[1] is not None and p[1] < x + DAY * d:
        return False, f"{sl(p[1])}까지만" if p[0] <= x else f"{sl(p[0])}~{sl(p[1])}{z}"
    return False, f"{sl(p[0])}{z}부터"


def tag(p):
    """첫 화면 가격표: 언제까지 세일인지"""
    return "세일 중" if p[1] is None else f"세일 ~{sl(p[1])}" + ("쯤" if p[2] == "쯤" else "")


def about(n):
    """날짜가 아직 안 알려진 세일("1월 중순 무렵")까지 얼마나 참나. 며칠이라고 못 박지 않는다"""
    return "조금만" if n < 4 else "일주일쯤" if n < 11 else f"{int(n / 7 + .5)}주쯤" if n < 25 else "한 달쯤"


def big(p, x, name, who, lim=30):
    if not p:
        return "far", "그냥", "사도 돼요", f"{jo(who, '은', '는')} 해마다 하는 큰 세일을 못 찾았어요"
    n, z, name = left(p, x), "쯤" if p[2] == "쯤" else "", at(name, p)
    if p[2] == "무렵":
        if n <= lim:
            return "soon", about(n), "참아요", f"{part(p[0])} 무렵, {name}. 아직 안 알려진 날이에요"
        return "far", "그냥", "사도 돼요", f"한 달 안에는 큰 세일이 없어요. 다음은 {part(p[0])} 무렵, {name}"
    if not n:
        last = p[1] == x
        return ("on", "오늘이" if last else "지금이", "마지막이에요" if last else "세일이에요",
                f"{name}. 끝나는 날은 아직 안 알려졌어요" if p[1] is None else f"{name}, 오늘 끝나요" if last else f"{name}, {md(p[1])}까지 {(p[1] - x).days + 1}일 남았어요")
    if n <= lim:
        return "soon", f"하루{'쯤' if z else '만'}" if n == 1 else f"{n}일{z or '만'}", "참아요", f"{md(p[0])}{z or ' ' + wd(p[0])}, {name}"
    return "far", "그냥", "사도 돼요", f"한 달 안에는 큰 세일이 없어요. 다음은 {md(p[0])}{z}, {name}"


def sale(p, x, name):
    if not p:
        return "far", "정해진 날이", "없어요", f"{name}, 다음 날짜는 아직 안 알려졌어요"
    n, z = left(p, x), "쯤" if p[2] == "쯤" else ""
    c = "soon" if n <= 30 else "far"
    if p[2] == "무렵":
        return c, part(p[0]), "무렵이에요", "아직 안 알려진 날이라 넓게 적었어요"
    if not n:
        return "on", "지금", "하고 있어요", "끝나는 날은 아직 안 알려졌어요" if p[1] is None else "오늘 끝나요" if p[1] == x else f"{md(p[1])}까지 {(p[1] - x).days + 1}일 남았어요"
    tail = "" if p[1] in (None, p[0]) else f". {md(p[1])}{z or '까지'}{' 끝나요' if z else ' 해요'}"
    tail += f". {p[3]}에서요" if len(p) > 3 and p[3] else ""
    return c, md(p[0]) + z, "시작해요", (f"내일{z}이에요" if n == 1 else f"{n}일{z} 남았어요") + tail
