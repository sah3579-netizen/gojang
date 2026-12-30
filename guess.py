"""아직 안 알려진 다음 세일 날짜를 지난 해들로 어림한다. 어림이 얼마나 맞는지도 지난 자료로 스스로 재 본다.

어림하는 법은 셋이다.
  같은 날짜  해마다 3월 1일에 시작했으면 다음도 3월 1일
  같은 요일  해마다 5월 마지막 금요일쯤이면, 지난해 날짜에서 요일만 맞춘 가장 가까운 날
  설날       계절 이름이 "설"인 세일만. 설날에서 며칠 앞이었는지를 다음 설날에 옮기고 요일을 맞춘다
세일마다 지난 자료를 더 잘 맞힌 쪽을 쓴다. 얼마나 어긋났는지에 따라 말끝이 달라진다.
  쯤      지난 해들을 나흘 안으로 맞힌 세일. 며칠 남았는지까지 적는다
  무렵    그보다 많이 어긋났거나, 지난 자료가 한 해뿐인 세일. "3월 초 무렵"처럼 넓게만 적는다
"""
import csv
import datetime as dt
import pathlib
from collections import defaultdict

ROOT = pathlib.Path(__file__).parent
DAY = dt.timedelta(days=1)
NEAR = 4                    # 이만큼 안으로 맞혔으면 "쯤"


def day(s):
    return dt.date.fromisoformat(s) if s else None


def move(d, year):
    """같은 달 같은 날을 그해로. 2월 29일은 28일로."""
    try:
        return d.replace(year=year)
    except ValueError:
        return d.replace(year=year, day=28)


def by_date(prev):
    return move(prev, prev.year + 1)


def by_weekday(prev):
    t = move(prev, prev.year + 1)
    return t + DAY * ((prev.weekday() - t.weekday() + 3) % 7 - 3)


# 한국의 설날(음력 1월 1일). 시차 때문에 중국과 하루 다른 해가 있다
SEOL = {d.year: d for d in map(dt.date.fromisoformat, "2022-02-01 2023-01-22 2024-02-10 2025-01-29 2026-02-17 2027-02-07 2028-01-27 2029-02-13 2030-02-03".split())}


def by_seol(prev):
    if prev.year + 1 not in SEOL:
        return by_weekday(prev)
    t = SEOL[prev.year + 1] + (prev - SEOL[prev.year])
    return t + DAY * ((prev.weekday() - t.weekday() + 3) % 7 - 3)


RULES = {"같은 날짜": by_date, "같은 요일": by_weekday, "설날": by_seol}


def edition(p):
    """해를 넘기는 세일(12월에 시작해 1월에 끝남)은 끝나는 해의 것으로 센다."""
    s, e = p[0], p[1]
    return s.year + (1 if s.month == 12 and (e is None or e.year > s.year) else 0)


def pairs(L):
    """이어진 두 해의 (앞 해 시작일, 다음 해 시작일)"""
    L = sorted(L, key=lambda p: p[0])
    return [(a[0], b[0]) for a, b in zip(L, L[1:]) if edition(b) - edition(a) == 1]


def newyear(d):
    return d.month == 1 and d.day <= 2


def best_rule(L, season=""):
    """(법 이름, 가장 크게 어긋난 날수). 이어진 두 해가 없으면 어긋난 날수는 None"""
    P = pairs(L)
    if season == "설":
        return "설날", max((abs((by_seol(a) - b).days) for a, b in P), default=None)
    if not P:
        return ("같은 날짜" if newyear(L[-1][0]) else "같은 요일"), None
    miss = {k: [abs((RULES[k](a) - b).days) for a, b in P] for k in ("같은 날짜", "같은 요일")}
    a, b = P[-1]
    if newyear(b) or (a.month, a.day) == (b.month, b.day):      # 새해 첫날에 맞추거나 두 해 내리 같은 날이면 날짜에 박힌 세일
        k = "같은 날짜"
    else:
        k = min(miss, key=lambda k: (max(miss[k]), sum(miss[k])))
    return k, max(miss[k])


def read():
    """{(세일, 계절): [(시작, 끝, 상태, 곳)]}. 곳은 박람회처럼 가야 하는 데가 있을 때만"""
    out = defaultdict(list)
    for r in csv.DictReader((ROOT / "data/dates.csv").read_text(encoding="utf-8").splitlines()):
        out[r["sale"], r["season"]].append((day(r["start"]), day(r["end"]), r["state"], r["place"]))
    return {k: sorted(v, key=lambda p: p[0]) for k, v in out.items()}


def months(year, month, n):
    m = month - 1 + n
    return year + m // 12, m % 12 + 1


def regular(sale, today, n=13):
    """달력에 박힌 행사: 배스킨라빈스 31데이는 31일이 있는 달마다, 올영데이는 달마다 25~27일,
    블랙프라이데이는 11월 넷째 목요일 다음 날부터 월요일까지"""
    out = []
    for i in range(-2, n):
        y, m = months(today.year, today.month, i)
        if sale == "baskin":
            try:
                d = dt.date(y, m, 31)
            except ValueError:
                continue
            out.append((d, d, "규칙", ""))
        elif sale == "blackfriday" and m == 11:
            d = dt.date(y, 11, 1)
            d += DAY * ((3 - d.weekday()) % 7 + 22)
            out.append((d, d + DAY * 3, "규칙", ""))
        elif sale == "oliveday":
            out.append((dt.date(y, m, 25), dt.date(y, m, 27), "규칙", ""))
    return out


def ahead(L, today, season=""):
    """한 계절의 앞날. 회사가 알린 날이 있으면 그것, 없으면 어림 하나. (시작, 끝, 상태, 어긋난 날수)"""
    told = [(s, e, how, 0) for s, e, how, _ in L if (e or s + DAY * 60) >= today]
    if told:
        return told
    rule, miss = best_rule(L, season)
    s, e = L[-1][0], L[-1][1]
    long = sorted(((b or a) - a).days for a, b, *_ in L)[len(L) // 2]
    while True:
        s = RULES[rule](s)
        if s + DAY * long >= today:
            break
    how = "쯤" if miss is not None and miss <= NEAR else "무렵"
    return [(s, s + DAY * long, how, miss)]


def calendar(today):
    """세일마다 지난날과 앞날. {세일: [(시작, 끝, 상태, 계절, 곳)]}  상태: 지남, 알림, 규칙, 쯤, 무렵"""
    out = defaultdict(list)
    for (sale, season), L in read().items():
        new, place = ahead(L, today, season), {(s, e): w for s, e, _, w in L}
        for s, e, how, w in L:
            if (s, e, how, 0) not in new:
                out[sale].append((s, e, "지남", season, w))
        for s, e, how, _ in new:
            out[sale].append((s, e, how or "알림", season, place.get((s, e), "")))
    for sale in ("baskin", "oliveday", "blackfriday"):
        out[sale] = [(s, e, "지남" if e < today else how, "해마다" if sale == "blackfriday" else "달마다", "") for s, e, how, _ in regular(sale, today)]
    return {k: sorted(v, key=lambda p: p[0]) for k, v in out.items()}


def score():
    """지난 자료로 재 본 성적. 어느 해까지만 안다고 치고 다음 해를 어림했을 때 며칠 어긋났나.
    [(세일, 계절, 어림, 진짜, 어긋난 날수, 그때 '쯤'이라고 적었을까)]"""
    out = []
    for (sale, season), L in read().items():
        for a, b in pairs(L):
            rule, miss = best_rule([p for p in L if p[0] <= a], season)
            g = RULES[rule](a)
            out.append((sale, season, g, b, abs((g - b).days), miss is not None and miss <= NEAR))
    return out


if __name__ == "__main__":
    S = score()
    for name, T in (("모두", S), ("'쯤'이라고 적었을 것만", [x for x in S if x[5]])):
        print(f"{name} {len(T)}번: 나흘 안 {sum(x[4] <= NEAR for x in T)}, 한 주 안 {sum(x[4] <= 7 for x in T)}")
    for k, v in calendar(dt.date.today()).items():
        print(k, *[f"{s}~{e or '?'}({h})" for s, e, h, *_ in v if h != "지남"][:4])
