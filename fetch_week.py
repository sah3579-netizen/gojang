"""GenRank.com에 새 주가 나왔으면, 물건마다 AI가 많이 추천한 차례와 AI가 세일 날을 말해 준 적이 있는지를 한 번에 받는다.

    GENRANK_API_KEY=... python3 fetch_week.py          # 이미 받은 주면 아무것도 하지 않는다
    GENRANK_API_KEY=... python3 fetch_week.py --force

남기는 것은 물건마다 앞 열 이름과 불린 횟수, 지난번 1위(data/week.json), 답을 센 수와 세일 때를 말한 문장(data/said.json)뿐이다.
AI 답 전문은 저장하지 않는다.
"""
import csv
import datetime
import json
import math
import pathlib
import re
import sys
from collections import Counter

import genrank_api as api
import read_answers
import try_paste

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "data" / "week.json"
RULE = 5            # 남기는 방법이 바뀌면 올린다. 다르면 다시 받는다
KEEP = 10           # 물건마다 남길 이름 수


def wanted():
    """items.csv에 적힌 질문들. 물건 하나에 질문이 여럿이면 앞의 것부터 쓴다."""
    rows = csv.DictReader((ROOT / "data/items.csv").read_text(encoding="utf-8").splitlines())
    return list(dict.fromkeys(q for r in rows for q in r["questions"].split("|") if q))


def asks():
    """답을 읽어 볼 질문들: 물건 질문과, 사람들이 사는 물건을 묻는 나머지 질문(asks.txt)"""
    f = ROOT / "data/asks.txt"
    return list(dict.fromkeys(wanted() + (f.read_text(encoding="utf-8").split() if f.exists() else [])))


def gain(rank):
    """GenRank.com 공개 방법론의 순위 감쇠: 1위 1.000, 2위 0.769, 10위 0.500"""
    return 1 / (1 + math.log10(max(1, rank)))


def points(res):
    """(AI, 이름)마다 네 주의 점수 몫. 응답에는 이번 주 자리와 네 주 평균 자리가 온다.
    이번 주 것은 그 자리 그대로 세고, 나머지 주는 평균에서 이번 주를 뺀 자리로 센다."""
    now, out = {}, {}
    for a in res.get("responses") or []:
        for x in a.get("entities") or []:
            if x.get("role", "answer") == "answer" and x.get("rank"):
                now.setdefault((a["model_id"], x["id"]), x["rank"])
    for c in res["cells_4w"]["cells"]:
        n = c["mentions"]
        if n:
            k, mean = (c["model_id"], c["entity_id"]), c.get("mean_rank") or 1
            first = [now[k]] if k in now else []
            rest = n - len(first)
            out[k] = (sum(map(gain, first)) + (rest * gain((mean * n - sum(first)) / rest) if rest else 0)) / c["trials"]
    return out


def order(res):
    """질문 하나를 GenRank.com 질문 쪽과 같은 셈으로 줄 세운다. (답 수, [{slug, name, n}])

    점수는 AI마다의 무게 × 그 AI의 답마다 순위 감쇠를 더한 값, n은 그냥 몇 번 나왔는지."""
    weight = {m["model_id"]: m["weight"] for m in res["models"]}
    names = {e["id"]: e for e in res["entities"]}
    trials, n, score = {}, Counter(), Counter()
    for c in res["cells_4w"]["cells"]:
        trials[c["model_id"]] = max(trials.get(c["model_id"], 0), c["trials"])
        if c["entity_id"] in names:
            n[c["entity_id"]] += c["mentions"]
    for (m, i), p in points(res).items():
        if i in names:
            score[i] += weight.get(m, 0) * p
    top = sorted(score, key=lambda i: (-round(score[i], 6), -n[i], names[i]["name"]))
    return sum(trials.values()), [{"slug": names[i]["slug"], "name": names[i]["name"], "n": n[i]} for i in top[:KEEP]]


def favorite(res):
    """AI마다 가장 높이 친 이름 하나. 점수가 같으면 전체 차례가 앞선 것"""
    names, cell = {e["id"]: e for e in res["entities"]}, {(c["model_id"], c["entity_id"]): c for c in res["cells_4w"]["cells"]}
    rank = {n["slug"]: i for i, n in enumerate(order(res)[1])}
    best = {}
    for (m, i), p in points(res).items():
        if i in names:
            key = (-round(p, 6), rank.get(names[i]["slug"], 99))
            if m not in best or key < best[m][0]:
                c = cell[m, i]
                best[m] = (key, {"slug": names[i]["slug"], "name": names[i]["name"], "n": c["mentions"], "of": c["trials"]})
    return [dict(ai=m["name"], **best[m["model_id"]][1]) for m in res["models"] if m["model_id"] in best]


def backers(res, ais):
    """이름마다 어느 AI가 추천했는지. ais 차례대로 한 자리씩, 추천했으면 1"""
    who = {m["model_id"]: 1 << ais.index(m["name"]) for m in res["models"]}
    names, out = {e["id"]: e["slug"] for e in res["entities"]}, Counter()
    for c in res["cells_4w"]["cells"]:
        if c["mentions"] and c["entity_id"] in names:
            out[names[c["entity_id"]]] |= who.get(c["model_id"], 0)
    return out


def twin(a, b):
    """같은 물건을 다르게 적은 이름인가: 모델 번호가 같거나, 한쪽 이름이 다른 쪽에 다 들어 있거나"""
    code = lambda s: {w for w in re.findall(r"[a-z0-9]+", s.lower().replace("-", "")) if len(w) > 4 and re.search(r"\d", w) and re.search("[a-z]", w)}
    flat = lambda s: re.sub(r"[^0-9a-z가-힣]", "", s.lower())
    return bool(code(a) & code(b)) or flat(a) in flat(b) or flat(b) in flat(a)


def since(old, slug, first, week):
    """지난번 자료와 견줘: 1위가 바뀌었으면 전의 1위(was), 그대로면 몇 주째인지(run). 처음 보는 질문은 비워 둔다"""
    p = old.get("questions", {}).get(slug)
    if not p or not p.get("names"):
        return {}
    if old.get("to") == week:          # 같은 주를 다시 받은 것
        return {k: p[k] for k in ("was", "run", "over") if k in p}
    was = p["names"][0]
    if was["slug"] == first["slug"] or twin(was["name"], first["name"]):
        return {"run": p.get("run", 1) + 1} | ({"over": 1} if p.get("over") else {})
    return {"was": {"slug": was["slug"], "name": was["name"]}, "run": 1}


def save(got, week):
    """받은 결과 {질문: 결과}를 두 파일로 남긴다."""
    slugs = wanted()
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    some = next(r for r in got.values() if r and r.get("models"))
    ais = [m["name"] for m in sorted(some["models"], key=lambda m: -m["weight"])]
    same = old.get("to") == week
    out = {"rule": RULE, "from": None, "to": week, "prev": old.get("prev") if same else old.get("to"), "method": some.get("methodology_version"), "before": old.get("before") if same else old.get("method"), "ais": ais, "gone": [], "questions": {}}
    for s in slugs:
        r = got.get(s)
        if not r or not (r.get("cells_4w") or {}).get("cells"):       # 없어졌거나 아직 답이 없는 질문은 건너뛴다
            out["gone"].append(s)
            continue
        answers, names = order(r)
        out["from"] = r["cells_4w"]["from_week"]
        back = backers(r, ais)
        names = [dict(n, ai=back[n["slug"]]) for n in names]
        out["questions"][s] = {"slug": s, "text": r["question"]["text"], "answers": answers, **since(old, s, names[0], week), "names": names, "by": favorite(r)}
    if len(out["questions"]) < len(slugs) * .7:       # 반쯤만 온 자료로 사이트를 바꾸지 않는다
        raise api.GenRankError(f"질문 {len(slugs)}개 가운데 {len(out['questions'])}개만 왔어요")
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace('{"slug":"', '\n{"slug":"') + "\n", encoding="utf-8")
    print(week, len(out["questions"]), "질문", sum(q["answers"] for q in out["questions"].values()), "답. 없는 질문:", out["gone"])
    import build      # 이름을 상표로 바꾸는 일은 화면을 만드는 것과 같은 것을 쓴다
    site = build.Site(datetime.date.fromisoformat(week), "https://example.org", "")
    read_answers.save(got, week, set(slugs), lambda name: site.tie({"sale": ""}, name), site.days)
    try_paste.save(got, week)


def main(force=False):
    week = api.latest_week()
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    if not force and old.get("to") == week and old.get("rule") == RULE and set(wanted()) <= set(old["questions"]) | set(old.get("gone", [])):
        print("이미 받은 주예요:", week)
        return
    save(api.questions(asks()), week)


if __name__ == "__main__":
    try:
        main("--force" in sys.argv)
    except api.GenRankError as e:
        print("::warning::새 자료를 못 받아 지난 자료를 그대로 써요:", e)
        sys.exit(3)
