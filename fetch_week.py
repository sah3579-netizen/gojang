"""새 측정 주의 답을 받아 이름과 횟수만 data/week.json에 남긴다. 답변 전문은 저장하지 않는다.

    GENRANK_API_KEY=... python3 fetch_week.py
"""
import csv
import datetime
import json
import pathlib
import re
import sys

import genrank_api as api

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "data" / "week.json"
RULE = 3            # 남기는 규칙이 바뀌면 올린다. 숫자가 다르면 다시 받는다
STATUS = ROOT / "data" / "status.json"


def note(ok, why=""):
    """마지막으로 받아 본 때와 결과를 남긴다. 키와 전체 주소는 적지 않는다."""
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M")
    STATUS.write_text(json.dumps({"tried": now, "ok": ok, "why": why}, ensure_ascii=False) + "\n", encoding="utf-8")


def ours():
    """우리가 보여 주는 서비스의 이름들. 한 번만 불려도 남긴다."""
    rows = csv.DictReader((ROOT / "data/services.csv").read_text(encoding="utf-8").splitlines())
    return {norm(m) for r in rows for m in r["match"].split("|")}


def norm(s):
    return re.sub(r"[^0-9a-z가-힣]", "", s.lower())


def count_question(res, keep=()):
    """질문 하나: 네 주 동안 답이 몇 개였고, 그 가운데 몇 개가 이름을 불렀는지."""
    names = {e["id"]: e for e in res["entities"]}
    cells = res["cells_4w"]["cells"]
    trials, by = {}, {}
    for c in cells:
        trials[c["model_id"]] = max(trials.get(c["model_id"], 0), c["trials"])
        if c["mentions"] and c["entity_id"] in names:
            by[c["entity_id"]] = by.get(c["entity_id"], 0) + c["mentions"]
    many = sorted(by.items(), key=lambda x: -x[1])
    return {
        "from": res["cells_4w"]["from_week"], "to": res["cells_4w"]["to_week"],
        "text": res["question"]["text"], "answers": sum(trials.values()),
        "names": [{"slug": names[i]["slug"], "name": names[i]["name"], "n": n} for k, (i, n) in enumerate(many) if norm(names[i]["name"]) in keep or (k < 20 and n >= 3)],
    }


def main():
    cats = json.loads((ROOT / "data/categories.json").read_text(encoding="utf-8"))
    week = api.latest_week()
    if OUT.exists() and "--force" not in sys.argv:
        old = json.loads(OUT.read_text(encoding="utf-8"))
        have = {q["slug"] for c in old["categories"].values() for q in c["questions"]}
        if old.get("to") == week and old.get("rule") == RULE and have >= {q for c in cats for q in c["questions"]} - set(old.get("gone", [])):
            print("이미 받은 주예요:", week)
            return
    keep = ours()
    out = {"rule": RULE, "to": week, "from": None, "categories": {}}
    all_ = api.questions([q for c in cats for q in c["questions"]])
    for c in cats:
        q = []
        for slug in c["questions"]:
            if slug not in all_:                     # 없어진 질문은 건너뛴다
                print("없는 질문:", slug)
                continue
            r = count_question(all_[slug], keep)
            r["slug"] = slug
            q.append(r)
            out["from"] = r["from"]
        out["categories"][c["key"]] = {"questions": q}
        print(c["name"], sum(x["answers"] for x in q), "답")
    out["gone"] = [q for c in cats for q in c["questions"] if q not in all_]
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace('{"from"', '\n{"from"') + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
        note(True)
    except api.GenRankError as e:
        note(False, str(e))
        # 새 자료를 못 받으면 지난 자료를 그대로 두고, 화면에는 며칠 자료인지 보인다
        print("새 자료를 못 받았어요:", e, file=sys.stderr)
        sys.exit(3)
