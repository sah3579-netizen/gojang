# 그거, 고장 안 나요?

AI가 골라 준 가전을 결제하기 직전에 여는 사이트예요. AI 여섯 곳이 네 주 동안 많이 부른 제품마다, 먼저 산 사람들 후기 1,000개에 고장 이야기가 몇 개인지 보여 줘요. 숫자를 보기 전에 먼저 맞혀 봐요.

- 사이트: https://sah3579-netizen.github.io/gojang/
- 추천 이름과 횟수 출처: [GenRank.com](https://www.genrank.com/ko-kr)
- 고장 이야기: 우리가 후기를 읽고 센 수 (`data/counts.csv`)

<!-- 화면 그림: docs/phone.png (진짜 자료로 만든 뒤 넣기) -->

## 바로 돌려 보기

파이썬 3.12와 Pillow만 있으면 돼요.

```sh
pip install pillow
GENRANK_API_KEY=... python3 fetch_week.py      # 새 측정 주 받기 (없으면 저장해 둔 data/week.json으로)
python3 build.py --origin http://localhost:8000 --base ""
python3 -m http.server 8000 -d dist
python3 -m unittest discover -s tests
```

## GenRank.com API를 부르는 곳

부르는 코드는 맨 위 [`genrank_api.py`](genrank_api.py)에 있어요. [`weekly.yml`](.github/workflows/weekly.yml)을 돌리면 새 측정 주를 받고, 시험을 거쳐 사이트를 다시 만들어요. 마지막으로 받은 때와 결과는 `data/status.json`에 남아요.

| 주소 (`https://www.genrank.com/api/v2`) | 무엇에 쓰나 |
|---|---|
| `GET /runs?language=ko` | 다 끝난 가장 새 측정 주 |
| `GET /questions/{slug}/results?language=ko` | 질문마다 AI 여섯 곳의 네 주 답 수(`cells_4w.trials`)와 이름이 불린 횟수(`mentions`) |

이 응답이 정하는 것: 어떤 제품을 보여 줄지, 어떤 차례로 놓을지, 다음에 무엇을 셀지, "이보다 덜 불렸는데 고장 이야기는 더 적은 제품" 문장. 답변 전문은 저장하지 않아요. 키는 깃허브 비밀 칸에만 있어요.

## 고장 이야기를 세는 법

1. AI가 많이 부른 제품부터 골라요.
2. 파는 곳에서 별 1개와 2개 후기를 읽어요. 다 못 읽으면 읽은 수를 적고 그만큼에서 어림해요.
3. 작동이 안 됨, 에러, 깨짐, 물이 샘처럼 물건이 고장 난 이야기만 세요. 냄새, 소음, 배송은 세지 않아요. 무엇을 고장으로 칠지는 사람이 정했고, 읽고 가르는 일은 AI(클로드)가 했어요.
4. 전체 후기 수로 나눠 1,000개에 몇 개인지 적어요.

후기 문장은 저장하거나 싣지 않아요. 이 숫자는 고장률도 품질 순위도 아니에요.

## 이런 때는 이렇게 보여요

| 때 | 화면 |
|---|---|
| 새 주 자료를 못 받음 | 위에 "새 주 자료를 아직 못 받았어요"와 자료 날짜 (`?state=stale`로 볼 수 있어요) |
| 아직 못 센 제품 | 숫자 자리에 "셀 차례" |
| 품목의 AI 답이 비었음 | "이 품목은 이번 주 AI 답을 아직 못 받았어요" |
| 자바스크립트가 꺼짐 | "맞히지 않고 바로 보기"에 센 수가 글로 있어요 |

## 만든 것

파이썬으로 HTML을 미리 만들고, 화면에서는 작은 자바스크립트 하나만 써요. 서버로 보내는 것도, 방문자를 세는 것도 없어요. 글꼴은 Pretendard를 이 사이트에 쓰는 글자만 남겨 줄인 것이에요(SIL OFL, `fonts/OFL.txt`). 코드는 클로드 코드와 함께 썼어요.
