"""AI 답 원문에서 하나만 센다: 언제 세일하는지 말해 준 답이 몇 개인가. fetch_week.py가 새 주를 받을 때 부른다.

네 칸으로 센다.
  word   세일이나 할인이라는 말이 한 번이라도 나온 답
  when   "11월 블랙프라이데이 때", "신학기 행사 때"처럼 언제쯤인지라도 말한 답
  start  "1월 1일부터"처럼 며칠에 하는지 말한 답
  end    "1월 1일까지"처럼 지금 하는 할인이 며칠까지인지만 말한 답
답 전문은 저장하지 않고, when에 든 문장만 사람이 읽어 확인할 수 있게 짧게 남긴다.

상표마다도 센다(rec). "삼성 것을 골라 준 답 310개 가운데 1월 1일에 시작하는 삼성 세일을 말해 준 답은 0개"가 여기서 나온다.
답마다 고른 것이 며칠 뒤 세일하는지도 센다(wait). "값은 적어 주면서 그 값이 닷새 뒤 내려간다는 말은 안 한 답이 몇 개인가"가 여기서 나온다.
어느 답이 어느 상표를 골랐는지는 GenRank.com이 답마다 붙여 주는 추천 이름(entities)으로 안다.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "data" / "said.json"
KEYS = ("answers", "word", "when", "start", "end")
MANY = 40            # 골라 준 답이 이만큼은 되는 상표만 남긴다
SALE = re.compile(r"세일(?!즈)|할인|특가|블랙 ?프라이데이|(?<![가-힣])블프|삼세페|감사제|빅스마일데이|십일절|쓱데이|기획전|프로모션")
# 언제인지: 달, 철, 명절, 이름 있는 세일
WHEN = re.compile(r"(?<!\d)(?:1[0-2]|[1-9]) ?월|연말|연초|새해|신년|설 ?(?:날|연휴|명절)|추석|명절|신학기|블랙 ?프라이데이|(?<![가-힣])블프|사이버 ?먼데이|크리스마스|(?:봄|여름|가을|겨울)(?:철)? ?(?:정기 ?)?세일|시즌 ?오프|올영세일|감사제|삼세페|빅스마일데이|십일절|쓱데이|코리아 ?세일 ?페스타")
DATE = re.compile(r"(?<!\d)(?:1[0-2]|[1-9]) ?월 ?\d{1,2} ?일|(?<![\d/.])(?:1[0-2]|[1-9])/(?:[12]?\d|3[01])(?= ?(?:부터|까지|~|에 |\(|세일|할인|행사|특가))")
UNTIL = re.compile(r"(?:일|\d) ?(?:\([월화수목금토일]\) ?)?까지|마감|종료")
FROM = re.compile(r"부터|시작|~|열려|열리|열립|오픈")
# "2026년 12월 26일 확인 기준"은 값을 본 날이지 세일 날이 아니다
WON = re.compile(r"\d ?[만천백]{0,2} ?원(?!룸|심|형|화|인|소|격)|₩ ?\d")            # 값을 적은 답
STAY = re.compile(r"기다(?:렸|려|리)|미루|참았|급하지 않")            # "세일 때까지 기다렸다 사세요"
ASOF = re.compile(r"(?:\d{4} ?년 ?)?\d{1,2} ?월(?: ?\d{1,2} ?일)?[^.,]{0,8}기준")


def clean(s):
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"[*_`#>|]+|\[\d+\]|https?://\S+", " ", s)
    return re.sub(r"\s+", " ", s).strip(" -·:•\t")


def sentences(text):
    for para in text.splitlines():
        for s in re.split(r"(?<=[.!?])\s+", para):
            s = clean(s)
            if 4 <= len(s) <= 400 and not s.startswith("["):      # "[12월 특가] 무슨 부츠" 같은 상품 제목은 AI가 한 말이 아니다
                yield s


def read(res):
    """질문 하나의 이번 주 답들 → 센 수, AI마다 센 수, 남길 문장들"""
    name = {m["model_id"]: m["name"] for m in res["models"]}
    c, by, kept = dict.fromkeys(KEYS, 0), {}, []
    for r in res.get("responses") or []:
        t = r.get("response_text") or ""
        if r.get("status") != "ok" or not t:
            continue
        L = [s for s in sentences(t) if SALE.search(s)]
        nth = c["answers"]
        W = [(s, ASOF.sub("", s)) for s in L]
        W = [(s, "date" if DATE.search(x) else "when") for s, x in W if WHEN.search(x)]
        W = [(s, "end" if k == "date" and UNTIL.search(s) and not FROM.search(s) else "start" if k == "date" else k) for s, k in W]
        kinds = {k for _, k in W}
        one = (1, bool(L), bool(W), "start" in kinds, "end" in kinds and "start" not in kinds)
        a = by.setdefault(name.get(r["model_id"], r["model_id"]), [0] * 5)
        for i, k in enumerate(KEYS):
            c[k] += one[i]
            a[i] += one[i]
        kept += [{"ai": name.get(r["model_id"], r["model_id"]), "k": k, "t": s[:200], "n": nth} for s, k in sorted(W, key=lambda w: w[1] == "when")[:2]]
    return c, by, kept


def waits(answer, days):
    """이 답이 골라 준 것들이 며칠 뒤 세일하나: (가장 빠른 것, 맨 앞에 적은 것). days는 이름을 (날수, 어림인지)로 바꿔 주는 함수(build.py)"""
    L = sorted((x for x in answer.get("entities") or [] if x.get("role", "answer") == "answer"), key=lambda x: x.get("rank") or 99)
    D = [days(x["name"]) for x in L]
    return min((d for d in D if d), default=None), D[0] if D else None


def picked(answer, tie):
    """이 답이 골라 준 상표들. tie는 이름을 우리가 세일을 아는 상표로 바꿔 주는 함수(build.py)"""
    return {tie(x["name"]) for x in answer.get("entities") or [] if x.get("role", "answer") == "answer"} - {""}


def save(got, week, items=(), tie=None, days=None):
    """items에 든 질문은 하나씩 센 수도 남긴다. tie를 주면 상표마다도, days를 주면 며칠 뒤 세일하는 것을 골랐는지도 센다"""
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    before = [b for b in old.get("before", []) + ([dict(week=old["week"], **old["sum"])] if old.get("sum") else []) if b["week"] != week][-12:]
    out = {"week": week, "asked": 0, "sum": dict.fromkeys(KEYS, 0), "ai": {}, "q": {}, "before": before, "rec": {}, "wait": {"any": {}, "first": {}, "none": 0, "won": 0}, "stay": [], "lines": []}
    for s, r in got.items():
        c, by, kept = read(r)
        if not c["answers"]:
            continue
        out["asked"] += 1
        first = out["sum"]["answers"]
        kept = [dict(k, n=k["n"] + first) for k in kept]      # 모든 답 가운데 몇째 답인지
        for n, a in enumerate(a for a in r.get("responses") or [] if a.get("status") == "ok" and a.get("response_text")) if tie else ():
            one, won = read(dict(r, responses=[a]))[0], bool(WON.search(a["response_text"]))
            out["wait"]["won"] += won
            for b in picked(a, tie):
                x = out["rec"].setdefault(b, {"n": 0, "start": 0, "end": 0, "won": 0, "at": []})
                x["n"], x["start"], x["end"], x["won"] = x["n"] + 1, x["start"] + one["start"], x["end"] + one["end"], x["won"] + won
                x["at"].append(first + n)
            for k, d in zip(("any", "first"), waits(a, days) if days else (None, None)):      # "5"는 닷새 뒤, "17~"은 17일 뒤 무렵
                if d:
                    h = out["wait"][k].setdefault(f"{d[0]}{d[1]}", [0, 0, 0])      # 답 수, 세일 날짜를 말한 답, 값을 적은 답
                    h[:] = h[0] + 1, h[1] + (one["start"] or one["end"]), h[2] + won
            out["wait"]["none"] += not (a.get("entities") or [])
            out["stay"] += [{"q": s, "ask": r["question"]["text"], "ai": next((m["name"] for m in r["models"] if m["model_id"] == a["model_id"]), ""), "t": t[:200], "n": first + n} for t in sentences(a["response_text"]) if STAY.search(t) and SALE.search(t)][:1]
        if s in items:
            out["q"][s] = [c[k] for k in KEYS]
        for k in KEYS:
            out["sum"][k] += c[k]
        for n, v in by.items():
            out["ai"][n] = [a + b for a, b in zip(out["ai"].get(n, [0] * 5), v)]
        out["lines"] += [{"q": s, "ask": r["question"]["text"], **k} for k in kept]
    out["rec"] = dict(sorted(((b, x) for b, x in out["rec"].items() if x["n"] >= MANY), key=lambda x: (-x[1]["n"], x[0])))
    out["lines"].sort(key=lambda x: x["k"] == "when")
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace('{"q":"', '\n{"q":"') + "\n", encoding="utf-8")
    print(week, out["asked"], "질문", out["sum"])
    return out
