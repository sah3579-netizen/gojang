"""AI가 같은 답에 나란히 적은 이름들을 받아 data/pairs.json에 남긴다. 안 될 때 대신 쓸 곳의 차례가 여기서 나온다.

    GENRANK_API_KEY=... python3 fetch_pairs.py

GenRank.com의 품목마다 '함께 나온 이름' 그래프(/categories/{key}/graph, 최근 네 주)를 읽는다.
우리가 보여 주는 서비스끼리의 답 수만 남긴다. 순위표나 다른 이름은 저장하지 않는다.
"""
import csv
import json
import pathlib
import sys

import genrank_api as api
from fetch_week import norm

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "data" / "pairs.json"


def names():
    """GenRank.com에 나온 이름 -> 우리 서비스."""
    rows = csv.DictReader((ROOT / "data/services.csv").read_text(encoding="utf-8").splitlines())
    return {norm(m): r["id"] for r in rows for m in r["match"].split("|")}


def count_pairs(graph, by):
    """그래프 하나 -> {"n": {서비스: 그 이름이 나온 답 수}, "e": [[서비스, 서비스, 둘 다 나온 답 수]]}. 한 서비스가 여러 이름이면 가장 많이 나온 이름 하나만 쓴다."""
    best = {}
    for x in graph["nodes"]:
        s = by.get(norm(x["name"]))
        if s and x["answers"] > best.get(s, ("", 0))[1]:
            best[s] = (x["id"], x["answers"])
    who = {i: s for s, (i, _) in best.items()}
    return {"n": {s: n for s, (_, n) in sorted(best.items())}, "e": sorted([*sorted((who[x["a"]], who[x["b"]])), x["answers"]] for x in graph["edges"] if x["a"] in who and x["b"] in who)}


def main():
    week = api.latest_week()
    if OUT.exists() and json.loads(OUT.read_text(encoding="utf-8")).get("to") == week and "--force" not in sys.argv:
        print("이미 받은 주예요:", week)
        return
    by, out = names(), {"to": week, "from": None, "categories": {}}
    for key in dict.fromkeys(k for c in json.loads((ROOT / "data/categories.json").read_text(encoding="utf-8")) for k in c["genrank"]):
        g = api.graph(key)
        out["from"], out["to"] = g["window"]["from_week"], g["window"]["to_week"]
        out["categories"][key] = count_pairs(g, by)
        print(key, len(out["categories"][key]["n"]), "곳", len(out["categories"][key]["e"]), "쌍")
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace('{"n"', '\n{"n"') + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except api.GenRankError as e:
        print("::warning::함께 나온 이름을 못 받았어요:", e)
        sys.exit(3)
