# 그거 곧 세일해요

AI가 골라 준 거, 지금 사도 돼요? AI 답을 붙여 넣으면 이름마다 세일 날짜를 달아 드려요.

**열어 보기: https://sah3579-netizen.github.io/sale/**

![휴대폰 화면 셋: 오늘은 "2일만 참아요", 가격표를 1월 1일까지 당기면 "지금이 세일이에요", 줄자를 당기면 그날 세일하는 27가지가 빨갛게](docs/phone.png)

## 이럴 때 열어요

챗GPT에게 "스마트워치 추천해 줘"라고 물어 이름 셋을 받았고, 이제 결제하려던 참입니다. 그 답을 통째로 붙여 넣으면 이름마다 실이 늘어지고 그 끝에 가격표가 달립니다. 적힌 것은 값이 아니라 세일 날짜입니다.

| 붙여 넣은 이름 | 가격표 | 실 | 옆에 적힌 것 |
|---|---|---|---|
| 갤럭시 워치9 | **2일 뒤 세일** | 아주 짧다 | GenRank 새 1위, AI 5곳 추천 |
| 애플 워치 SE 3 | 6월 말 무렵 | 끝까지 | GenRank 2위, AI 3곳 추천 |

답은 하나로 나옵니다. **"2일만 참아요."** 무엇을 살지는 GenRank.com 순위가, 언제 살지는 세일 날짜가 정합니다. 그 자리에서 그날 아침 알림을 받거나, 가격표 그림을 단톡방에 보내거나, 지금이 세일이면 파는 곳을 엽니다.

## 처음 보는 것: 실 길이가 참을 날입니다

이틀이면 가격표가 이름 바로 아래 매달리고, 반년이면 화면 끝까지 늘어집니다. **가격표를 손가락으로 당기면 실이 감기면서 날이 지나갑니다.** 세 이름의 실이 함께 짧아지다가 세일 날이 된 것부터 이름에 닿으며 빨간 "세일 시작!"으로 바뀌고, 큰 답도 "2일만 참아요"에서 "지금이 세일이에요"로 뒤집힙니다. 화면 전체가 그날로 가는 것입니다. 손을 놓으면 오늘로 풀립니다.

**휴대폰을 기울이면 가격표가 기운 쪽으로 흔들립니다.** 진짜 실에 매달린 것처럼, 화면을 넘겨도 넘긴 힘만큼 흔들리다 멎습니다(안드로이드 크롬은 기울기 센서, 아이폰은 넘김만). 감기와 흔들림은 모두 `static/thread.js`에 있습니다.

## 다시 여는 까닭: "9일 참기 성공" (`static/waits.js`)

![12월 23일에 걸어 두면 "9일 뒤 세일", 27일에 다시 열면 "지난번보다 4일 짧아졌어요", 1월 1일에는 빨간 "9일 참기 성공"](docs/back.png)

알림을 받은 물건은 맨 위에 걸립니다. 다시 열 때마다 실이 짧아져 있고, 그날이 오면 "9일 참기 성공"이 됩니다. 단톡방에 보내는 그림도 그 말로 바뀝니다. 첫 화면의 보기와 "AI 1위가 바뀌었어요"는 매주 바뀝니다.

## 여기서만 알 수 있는 사실

GenRank.com이 12월 27일 주에 AI 여섯에게 물건 질문 714개를 묻고 받은 답 4,283개의 원문을 다 뒤졌습니다.

| AI가 골라 준 상표 | 답 수 | 그 상표의 세일 | 그 날짜를 말해 준 답 |
|---|---:|---|---:|
| 삼성 | **310** | 닷새 뒤인 1월 1일 시작 | **0** |
| LG | 200 | 이미 하는 중, 1월 31일까지 | 0 |
| 모든 상표 | 4,283 | 다음 세일이 시작하는 날 | 0 |

닷새만 기다리면 세일인 것을 310번 권하면서 그 말은 한 번도 하지 않았습니다. 상표마다 센 표와 걸린 문장은 [/said/](https://sah3579-netizen.github.io/sale/said/)에 있고, 새 주마다 다시 셉니다(`read_answers.py`).

## 돌려 보기

```bash
pip install pillow fonttools brotli
python3 build.py --origin http://localhost:8000 --base ""   # dist/ 에 290쪽을 만든다
python3 -m http.server 8000 -d dist                         # http://localhost:8000
python3 -m unittest discover -s tests                       # 시험 66개
GENRANK_API_KEY=... python3 fetch_week.py                   # 새 주가 나왔으면 받아서 data/에 저장
```

파이썬 3.12면 됩니다. 키는 환경 변수에서만 읽고, 깃허브에서는 저장소의 비밀 칸에만 있습니다.

## 쓴 GenRank.com API (v2, GET, `genrank_api.py`)

| 경로 | 무엇에 |
|---|---|
| `/runs` | 끝난 측정 주가 새로 나왔는지 |
| `/questions/results?slugs=...` | 질문마다 추천 이름과 횟수, AI의 무게, 이번 주 답 원문 |

받은 것은 `data/week.json`, `data/said.json`에 저장해 두고 쓰고, 새 주가 끝났을 때만 다시 받습니다. `.github/workflows/daily.yml`이 날마다 새벽에 확인합니다.

**등수나 이름을 적은 곳마다 그 자료가 나온 GenRank.com 쪽으로 가는 링크**가 바로 옆에 있습니다(`page_of`). 첫 화면의 첫 줄은 이렇습니다.

```html
<b>갤럭시 워치9</b> <a href="https://www.genrank.com/ko-kr/e/samsung-galaxy-watch9">GenRank 새 1위</a> AI 5곳 추천
```

가격표 134장마다 질문 쪽 `/q/`, 물건 쪽 134곳의 이름 열 개마다 제품 쪽 `/e/`로 갑니다. 옆에는 "12월 6일~27일 네 주"처럼 잰 주를 적습니다. 빠진 곳이 없는지 `test_genrank_links`가 다 봅니다.

## 쪽마다 다른 주소, 제목, 설명, 공유 그림 (`head.py`, `og.py`)

| 주소 | 쪽 수 | 제목 |
|---|---:|---|
| [/p/tv/](https://sah3579-netizen.github.io/sale/p/tv/) 물건, 질문 하나에 한 쪽 | 134 | TV 세일 언제? 2일만 참아요 |
| [/b/samsung/](https://sah3579-netizen.github.io/sale/b/samsung/) 상표 | 88 | 삼성 세일 언제? 2일만 참아요 |
| [/c/digital/](https://sah3579-netizen.github.io/sale/c/digital/) 갈래 | 8 | 휴대폰과 컴퓨터 세일 언제? |
| [/sale/samsung/](https://sah3579-netizen.github.io/sale/sale/samsung/) 세일 | 42 | 삼성전자 세일 페스타 2027년 언제? |

달마다 12쪽까지 모두 290쪽이고 [sitemap.xml](https://sah3579-netizen.github.io/sale/sitemap.xml)에 있습니다. 내용은 첫 HTML에 들어 있습니다. `/p/tv/`의 머리는 이렇고, 제목이나 설명이나 공유 그림이 같은 쪽은 하나도 없습니다(`test_meta`).

```html
<title>TV 세일 언제? 2일만 참아요 | 그거 곧 세일해요</title>
<meta name="description" content="AI가 가장 많이 추천한 TV, 삼성 QLED 75Q7F는 2027년 1월 1일부터 …">
<meta property="og:image" content="https://sah3579-netizen.github.io/sale/og/p-tv.png">
```

## 휴대폰 화면 (`static/screens.css`, `tests/phones.py`)

가게에서 보는 것 둘, 실로 매단 **가격표**와 노란 **줄자**로만 만들었습니다. 빛깔은 셋이고 곧 답입니다: 노랑은 곧 세일, 빨강은 지금 세일, 먹색은 그냥 사도 됨.

```css
@media(min-width:900px){ .hero{display:grid;grid-template-columns:1fr 480px} }  /* 노트북: 왼쪽에 답, 오른쪽에 붙여 넣는 칸 */
@media(min-width:560px) and (max-width:899px){ .fact{padding:10px 0} }           /* 태블릿 */
@media(max-width:350px){ .t b{font-size:15.5px} .top nav{gap:6px} }              /* 접은 폴더블 */
```

너비 320, 344, 360, 375, 393, 412, 440, 768, 1280px에서 쪽 18가지, **162장면을 진짜 크롬으로 쟀습니다**(`data/phones.json`).

390×844에서 제목 48px, 큰 답 56px, 본문 16~17px. 가격표 세 줄은 위에서 290px, 큰 답은 774px, 줄자는 1,343px에 놓입니다.

| 옆으로 넘침 | 44px보다 작은 단추 | 14px보다 작은 글자 | 대비 4.5 미만 | 손가락으로 실 감기 |
|---:|---:|---:|---:|---|
| 0 | 0 | 0 | 0 | 휴대폰 일곱 가지 모두 됨 |

## 빈 결과, 느린 응답, 오류도 화면에 적습니다 (`static/notice.js`)

![느린 응답, 오류, 빈 결과, 끊긴 인터넷일 때의 화면 넷](docs/states.png)

| 무슨 일 | 화면에 나오는 말 |
|---|---|
| 느린 응답(1초 넘음) | "물건 이름표를 받고 있어요. 인터넷이 느린 것 같아요." |
| 오류, 15초 넘음 | "물건 이름표를 못 받았어요." + "다시 하기" 단추 |
| 빈 결과 | "아는 물건 이름을 못 찾았어요." / "날짜 못 찾음" |
| 인터넷 끊김 | "인터넷이 끊겼어요. 12월 30일에 만든 화면을 보고 있어요." |
| GenRank.com API 오류가 두 주 넘게 이어짐 | "AI 추천 차례는 12월 27일 자료예요. 그 뒤로 새 자료를 못 받았어요." |

## 더 읽기

[자료와 세일 날짜](docs/자료.md) · [화면과 다시 올 때](docs/화면.md) · [파일마다 하는 일](docs/파일.md)

값이 얼마라고 적지 않고, 광고와 제휴 링크가 없고, 붙여 넣은 글을 보내거나 저장하지 않습니다. 출처: [GenRank.com](https://www.genrank.com/ko-kr) (추천 차례와 답 원문), 세일마다의 공지와 기사(`data/dates.csv`). 글꼴: Pretendard(SIL OFL).
