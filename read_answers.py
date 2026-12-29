"""AI 답 원문에서 두 가지 말만 찾는다: '안정적'이라는 말과, 고장(장애) 이야기.

    GENRANK_API_KEY=... python3 read_answers.py

답 전문은 저장하지 않는다. 남기는 것은 답의 수, 그 말이 나온 답의 수, 서비스 이름이 든 짧은 한 문장뿐이다.
한 번 센 주는 다시 받지 않는다(data/said.json).
"""
import csv
import datetime as dt
import json
import pathlib
import re
import sys

import genrank_api as api

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "data" / "said.json"
RULE = 1
# 장애인, 장애 학생 같은 말은 고장이 아니다
OUTAGE = re.compile(r"장애(?!인|우|물| ?(?:학생|아동|를 가진|가 있는 (?:사람|분)))|먹통|다운 ?타임|서버 ?다운|접속 ?불가|서비스 ?중단|가동률|업타임|상태 ?페이지|\buptime\b|\bdowntime\b|\boutage|\bSLA\b", re.I)
STABLE = re.compile(r"안정적|안정성|안정된|끊김 ?없")
SAFE_KO = set("챗GPT 클로드 제미나이 퍼플렉시티 코파일럿 뤼튼 노션 슬랙 트렐로 아사나 클릭업 지라 컨플루언스 피그마 캔바 채널톡 재피어 젠데스크 프레시데스크 네이버웍스 카카오워크 다우오피스 하이웍스 아임웹 웹플로우 스퀘어스페이스 쇼피파이 프레이머 호스팅어 헤이젠 디스크립트 일레븐랩스 신세시아 허브스팟 인터콤 두레이".split())


def finder():
    """서비스마다, 글 속에서 그 이름을 찾는 식. 한 글자나 흔한 말(줌, 미로, 커서)은 영어 이름으로만."""
    out = []
    for r in csv.DictReader((ROOT / "data/services.csv").read_text(encoding="utf-8").splitlines()):
        pats = [r"(?<![A-Za-z])" + re.escape(r["en"]) + r"(?![A-Za-z])"] + ([re.escape(r["name"])] if r["name"] in SAFE_KO else [])
        out.append((r["id"], re.compile("|".join(pats), re.I)))
    return out


def clean(s):
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    s = re.sub(r"[*_`#>|]+|\[\d+\]|https?://\S+", " ", s)
    return re.sub(r"\s+", " ", s).strip(" -·:•\t")


def lines(text):
    for para in text.splitlines():
        for s in re.split(r"(?<=[.!?])\s+", para):
            s = clean(s)
            if 6 <= len(s) <= 220:
                yield s


def read(res, find):
    """질문 하나의 한 주 답 여섯 개쯤 → [답 수, 고장을 말한 답, 안정적이라고 한 답], 문장들"""
    n = k = m = 0
    got = []
    name = {x["model_id"]: x["name"] for x in res["models"]}
    for r in res["responses"]:
        t = r.get("response_text") or ""
        if r.get("status") != "ok" or not t:
            continue
        n += 1
        k += bool(OUTAGE.search(t))
        m += bool(STABLE.search(t))
        for s in lines(t):
            kind = "outage" if OUTAGE.search(s) else "stable" if STABLE.search(s) else None
            if kind:
                got.append({"k": kind, "ai": name.get(r["model_id"], r["model_id"]), "w": r["week_start"], "ids": [i for i, p in find if p.search(s)], "t": s[:160]})
    return [n, k, m], got


def main():
    slugs = [q for c in json.loads((ROOT / "data/categories.json").read_text(encoding="utf-8")) for q in c["questions"]]
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    if old.get("rule") != RULE:
        old = {"rule": RULE, "weeks": {}}
    last = dt.date.fromisoformat(api.latest_week())
    want = [(last - dt.timedelta(days=7 * i)).isoformat() for i in range(4)]
    find = finder()
    for w in want:
        have = old["weeks"].get(w, {"q": {}, "lines": []})
        for s in slugs:
            if s in have["q"]:
                continue
            c, got = read(api.question(s, w), find)
            have["q"][s] = c
            have["lines"] += [{"q": s, **g} for g in got]
        old["weeks"][w] = have
        print(w, [sum(x[i] for x in have["q"].values()) for i in range(3)])
    old["weeks"] = {w: old["weeks"][w] for w in want}
    OUT.write_text(json.dumps(old, ensure_ascii=False, separators=(",", ":")).replace('{"q":"', '\n{"q":"') + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except api.GenRankError as e:
        print("AI 답을 못 받았어요:", e, file=sys.stderr)
        sys.exit(3)
