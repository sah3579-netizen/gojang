"""AI 답 원문에서 두 가지 말만 찾는다: '안정적'이라는 말과, 추천한 서비스의 고장 이야기.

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
RULE = 2
# 고장 이야기로 치는 말. 장애인, 선택 장애, 장애 접수 기능, 답변 약속 시간(SLA)은 추천한 서비스의 고장이 아니다
OUTAGE = re.compile(r"장애|먹통|다운 ?타임|다운(?:되|됐|이 잦)|서버 ?(?:다운|오류|문제|불안)|접속 ?(?:불|이 안|장애|오류)|서비스 ?중단|중단(?:된 적|되는 일|되곤)|가동률|업타임|상태 ?페이지|\buptime\b|\bdowntime\b|\boutages?\b|멈(?:추|춤|췄)|(?:서비스|서버|접속)[이가]? ?불안정", re.I)
NOT = re.compile(r"장애(?:인|우|물| ?(?:학생|아동|를 가진|가 있는 (?:사람|분)|유형|등급))|(?:선택|결정) ?장애|장애 ?(?:대응|관리|접수|처리|추적|알림|및 인시던트|·|보고|티켓)|인시던트|직접 ?호스팅|멈추지 않|멈춤 없")
# 고장까지는 아닌 불편. 화면에는 안 쓰고 사람이 읽어 보려고 남긴다
ROUGH = re.compile(r"오류가 (?:잦|발생|나|날|생)|에러|버그|끊(?:기|김|겨)(?! ?없)|느려|느릴|느리|지연|\b렉")
STABLE = re.compile(r"안정적|안정성|안정된")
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
        said = list(lines(t))
        k += any(talks(s) for s in said)
        m += bool(STABLE.search(t))
        for s in said:
            kind = "outage" if talks(s) else "feature" if OUTAGE.search(s) else "stable" if STABLE.search(s) else "rough" if ROUGH.search(s) else None
            if kind:
                got.append({"k": kind, "ai": name.get(r["model_id"], r["model_id"]), "w": r["week_start"], "ids": [i for i, p in find if p.search(s)], "t": s[:160]})
    return [n, k, m], got


def talks(line):
    """추천한 서비스의 고장을 말하는 문장인가. 고장 접수 기능이나 '선택 장애' 같은 말은 아니다."""
    return bool(OUTAGE.search(line)) and not NOT.search(line)


def save(weeks):
    OUT.write_text(json.dumps({"weeks": weeks}, ensure_ascii=False, separators=(",", ":")).replace('{"q":"', '\n{"q":"') + "\n", encoding="utf-8")


def main():
    slugs = [q for c in json.loads((ROOT / "data/categories.json").read_text(encoding="utf-8")) for q in c["questions"]]
    old = json.loads(OUT.read_text(encoding="utf-8"))["weeks"] if OUT.exists() else {}
    last = dt.date.fromisoformat(api.latest_week())
    want = [(last - dt.timedelta(days=7 * i)).isoformat() for i in range(4)]
    weeks = {w: old[w] for w in want if w in old}
    find = finder()
    for w in want:
        have = weeks.get(w, {})
        have = have if have.get("rule") == RULE else {"rule": RULE, "q": {}, "lines": []}      # 찾는 말이 바뀌었으면 그 주를 다시 읽는다
        left = [s for s in slugs if s not in have["q"]]
        if not left:
            continue
        new = api.questions(left) if w == want[0] else {}      # 가장 새 주는 질문 50개를 한 번에 준다
        for s in left:
            res = new.get(s)
            if not res or res["week_start"] != w:
                res = api.question(s, w)
            c, got = read(res, find)
            have["q"][s] = c
            have["lines"] += [{"q": s, **g} for g in got]
        weeks[w] = have
        save({k: weeks[k] for k in want if k in weeks})        # 한 주를 다 읽을 때마다 남긴다
        print(w, [sum(x[i] for x in have["q"].values()) for i in range(3)])


if __name__ == "__main__":
    try:
        main()
    except api.GenRankError as e:
        print("::warning::AI 답을 못 받았어요:", e)
        sys.exit(3)
