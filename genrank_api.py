"""GenRank.com API v2를 부르는 곳. 이 사이트의 추천 이름과 횟수는 모두 여기서 온다.

부르는 주소 (모두 GET, https://www.genrank.com/api/v2)
  /runs?language=ko                                  끝난 측정 주 찾기
  /questions/results?slugs=...&language=ko           질문 50개까지 한 번에: 네 주 답 수, 이름마다의 언급과 평균 자리(cells_4w), AI의 무게(models),
                                                     가장 새 주의 답 원문과 거기 추천된 이름(responses)
이 둘뿐이다.

키는 환경 변수 GENRANK_API_KEY에서만 읽는다. 화면, 파일, 기록에 남기지 않는다.
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

SITE = "https://www.genrank.com/ko-kr"


def page_of(kind, key):
    """그 자료가 나온 GenRank.com 쪽의 주소. 화면에 추천 이름이나 등수를 적는 곳마다 바로 옆에 이 링크를 단다(빠진 곳이 없는지 tests/test_site.py의 test_genrank_links가 본다).
    kind: "e"는 제품과 상표, "q"는 질문, "c"는 카테고리"""
    return f"{SITE}/{kind}/{urllib.parse.quote(key)}"


BASE = "https://www.genrank.com/api/v2"
GAP = 2.2  # 분당 30번 한도 안에서 천천히


class GenRankError(RuntimeError):
    """화면에 보여 줄 수 있는 까닭만 담는다. 키나 전체 주소는 담지 않는다."""


def get(path, **params):
    key = os.environ.get("GENRANK_API_KEY")
    if not key:
        raise GenRankError("GENRANK_API_KEY가 없어요")
    params.setdefault("language", "ko")
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                time.sleep(GAP)
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and b"QUOTA" in e.read():      # 오늘 몫을 다 썼으면 기다려도 소용없다
                raise GenRankError("오늘 부를 수 있는 횟수를 다 썼어요") from None
            if e.code in (429, 503) and attempt < 3:
                time.sleep(min(int(e.headers.get("Retry-After") or 20), 90))
                continue
            raise GenRankError(f"{path} 응답 {e.code}") from None
        except (urllib.error.URLError, TimeoutError):
            if attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            raise GenRankError(f"{path} 연결 안 됨") from None


def latest_week():
    """다 끝난 가장 새 측정 주(일요일 날짜)."""
    runs = get("/runs").get("runs", [])
    done = sorted(r["week_start"] for r in runs if r.get("status") == "completed" and r.get("scope", "national") == "national")
    if not done:
        raise GenRankError("끝난 측정 주가 없어요")
    return done[-1]


def questions(slugs):
    """질문 50개까지 한 번에. {slug: 결과}"""
    got = {}
    for i in range(0, len(slugs), 50):
        got |= {r["question"]["slug"]: r for r in get("/questions/results", slugs=",".join(slugs[i:i + 50]))["results"]}
    return got
