# 그거 곧 세일해요

AI가 골라 준 거, 지금 사도 돼요? AI 답을 붙여 넣으면 이름마다 실이 늘어지고 그 끝에 세일 날짜를 적은 가격표가 달립니다. **실 길이가 참을 날입니다.** 세일 날을 한 번도 말해 주지 않던 그 AI가, 그날 아침에는 먼저 말을 걸게 합니다.

**열어 보기: https://sah3579-netizen.github.io/sale/**

![휴대폰 화면 넷: "2주쯤 참아요", 가격표를 1월 18일까지 당기면 "이 무렵 세일해요", 가위로 끊으면 가격표가 떨어지고 "대신 이건 지금 세일", 걸이와 AI에게 맡길 말](docs/phone.png)

## 넣은 답이 다르면 나오는 답도 다릅니다 (`app/answer.js`)

추천을 받고 결제하려던 참에 엽니다. 1월 1일에 넣어 본 넷입니다.

| 붙여 넣은 AI 답 | 이름마다 달린 가격표 | 큰 답 하나 |
|---|---|---|
| 로봇청소기 셋 | 1월 중순 무렵 · 세일 중 ~2/15 · 1월 중순 무렵 | **2주쯤 참아요** (로보락) |
| 유모차 셋 | 모두 13일 뒤 세일 | **13일만 참아요** (리안) |
| TV 셋 | 모두 세일 중 ~2/15 | **지금이 세일이에요** (삼성) |
| 선크림 셋 | 모두 59일쯤 뒤 | **그냥 사도 돼요** |

```js
const L = await Notice.watch(oops, async () => { await names(); return Paste.find(text, NAMES).map(line) }, () => read(text));
if (L.length) show(L);      // 찾은 이름으로 며칠 참을지 다시 셈한다(see.js의 best)
```

무엇을 살지는 GenRank.com 순위가, 언제 살지는 세일 날짜가 정합니다. 순위를 다시 보여 주는 곳이 아니라서 답은 언제나 "며칠"입니다. 날짜는 세일 42가지의 공지와 기사를 하나씩 열어 모은 191개이고(`data/dates.csv`), 어림한 날은 "쯤", "무렵"이라고 다르게 적습니다.

답 아래에서 바로 이어 합니다: 그날 아침 알림 받기, 가격표 그림을 단톡방에 보내기, 지금이 세일이면 [세일하는 곳 열기], 걸어 두기, AI에게 맡기기.

## 처음 보는 것 셋

1. **실을 당기면 날이 지나갑니다**(`app/thread.js`). 가격표를 손가락으로 당기면 실이 감기고, 세일 날이 된 것부터 이름에 닿으며 빨개집니다. 큰 답도 "13일만 참아요"에서 "지금이 세일이에요"로 뒤집힙니다. 하루가 지날 때마다 휴대폰이 톡 울리고, 휴대폰을 기울이면 가격표가 기운 쪽으로 흔들립니다(안드로이드).
2. **못 참겠으면 가위로 실을 끊습니다**(`app/cut.js`). 기다려야 하는 가격표는 뚝 떨어지고 지금 세일 중인 것만 남습니다. "대신 이건 지금 세일: 삼성 비스포크 AI 스팀 울트라."
3. **그날 아침, AI가 먼저 말을 겁니다**(`app/see.js`의 `ask`). "1월 14일 아침 9시에 나한테 먼저 알려 줘. 그날 리안 세일이 시작해"가 채워진 채로 챗GPT가 열립니다. 예약 알림이 되는 다른 AI에는 복사해 붙입니다.

## 다시 여는 까닭: 걸어 두면 실이 짧아져 있습니다 (`app/again.js`)

![12월 23일에 걸면 "9일 뒤 세일", 27일에 다시 열면 "지난번보다 4일 짧아졌어요", 1월 1일에는 빨간 "9일 참기 성공"](docs/back.png)

걸어 둔 물건은 그 기기에 남아, 다시 열면 첫 화면 맨 위와 "내 걸이"에 나옵니다. 열 때마다 새로 셈한 것을 적습니다.

```js
box.set("wait", JSON.stringify(L))   // 물건, 건 날 t, 그때의 1위 first
T - seen.was                         // "지난번보다 4일 짧아졌어요"
a.slug !== o.first                   // 새 주의 순위와 견줘 "그새 스마트워치 1위가 바뀌었어요: 애플워치 SE 3"
p[0] - o.t                           // 그날이 오면 "9일 참기 성공"
```

`tests/test_again.py`가 네 날짜로 차례로 열어 보며 이 말들이 나오는지 봅니다.

## 느린 응답, 빈 결과, 오류를 화면에 알립니다 (`app/error.js`)

```js
const late = setTimeout(() => say(Notice.slow), 1000);                   // "물건 이름표를 받고 있어요. 인터넷이 느린 것 같아요."
try { const found = await job(); if (!found.length) say(Notice.none) }   // "아는 물건 이름을 못 찾았어요."
catch { say(Notice.failed, again) }                                      // "물건 이름표를 못 받았어요." + [다시 하기]
finally { clearTimeout(late) }
```

![느린 응답, 오류, 빈 결과, 끊긴 인터넷일 때의 화면 넷](docs/states.png)

인터넷이 끊기거나 GenRank.com 오류로 두 주 넘게 새 자료를 못 받으면 맨 위 띠에 적습니다. `tests/phones.py`가 하나씩 일부러 일으켜 봅니다.

## 여기서만 알 수 있는 사실

GenRank.com이 12월 27일 주에 AI 여섯에게 받은 답 4,283개의 원문을 다 뒤졌습니다.

| AI가 골라 준 상표 | 답 수 | 그 상표의 세일 | 그 날짜를 말해 준 답 |
|---|---:|---|---:|
| 삼성 | **310** | 닷새 뒤인 1월 1일 시작 | **0** |
| LG | 200 | 하는 중, 1월 31일까지 | 0 |

닷새만 기다리면 세일인 것을 310번 권하면서 그 말은 한 번도 하지 않았습니다. 상표마다 센 표는 [/said/](https://sah3579-netizen.github.io/sale/said/)에 있고 새 주마다 다시 셉니다(`read_answers.py`).

## GenRank.com 자료 (`genrank_api.py`)

API v2의 `/runs`로 새 주가 끝났는지 보고, `/questions/results`로 질문마다의 추천과 답 원문을 받아 `data/`에 저장해 씁니다. `.github/workflows/daily.yml`이 날마다 확인합니다. 이름과 등수를 적은 곳마다 그 자료가 나온 쪽 링크와 잰 주("12월 6일~27일 네 주")가 바로 옆에 있습니다(`test_genrank_links`).

| 적힌 곳 | 이어지는 GenRank.com 쪽 |
|---|---|
| 붙여 넣은 이름 옆 "GenRank 1위", 물건 쪽의 이름 열 개, 내 걸이 | 그 이름의 쪽 `/ko-kr/e/로보락-s10-maxv-ultra` |
| 큰 답 아래 "추천 순위", 가격표 134장의 상표 이름 | 그 질문의 쪽 `/ko-kr/q/electronics-tvs-best-general-2` |

## 주소 290개, 제목과 설명과 공유 그림이 다 다릅니다 (`head.py`, `og.py`)

| 주소 | 제목 |
|---|---|
| [/p/stroller/](https://sah3579-netizen.github.io/sale/p/stroller/) 물건 134쪽 | 유모차 세일 언제? 13일만 참아요 |
| [/b/samsung/](https://sah3579-netizen.github.io/sale/b/samsung/) 상표 88쪽 | 삼성 세일 언제? 지금이 세일이에요 |
| [/sale/samsung/](https://sah3579-netizen.github.io/sale/sale/samsung/) 세일 42쪽 | 삼성전자 세일 페스타 2027년 언제? |

달 12쪽, 갈래 8쪽까지 [sitemap.xml](https://sah3579-netizen.github.io/sale/sitemap.xml)에 있고, 내용은 첫 HTML에 들어 있습니다. 같은 것이 하나라도 있으면 `test_meta`가 멈춥니다.

```html
<title>유모차 세일 언제? 13일만 참아요 | 그거 곧 세일해요</title>
<meta name="description" content="AI가 가장 많이 추천한 유모차, 리안은 2027년 1월 14일부터 1월 17일까지 베이비페어 때 세일해요.">
<meta property="og:image" content="https://sah3579-netizen.github.io/sale/og/p-stroller.png">
```

## 화면 (`app/design.css`, `app/screens.css`)

가게에서 보는 것 둘, 실에 매단 가격표와 노란 줄자로만 그렸습니다. 노랑 `#ffd51e`은 곧 세일, 빨강 `#dd2c18`은 지금 세일. 번지는 색, 이모지, 둥근 상자의 격자는 없습니다.

```css
.st{flex:var(--x) 1 0;min-width:13px}      /* 실: --x가 남은 날이라 길수록 오래 참는다 */
.tg{background:var(--tag);clip-path:polygon(9px 0,100% 0,100% 100%,9px 100%,0 calc(100% - 9px),0 9px)}   /* 모서리를 자른 종이 가격표 */
@media(min-width:900px){ .hero{display:grid;grid-template-columns:1fr 480px} }   /* 노트북은 두 칸 */
@media(max-width:350px){ .t b{font-size:15.5px} .top nav{gap:6px} }              /* 접은 폴더블 */
```

| 390×844 휴대폰, 옆 여백 18px | 위에서 | 글자 |
|---|---:|---|
| 물음 "AI가 골라 준 거, 지금 사도 돼요?" | 67px | 48px |
| 붙여 넣는 칸과 가격표 세 줄 | 315px | 19.5px, 17px |
| 큰 답 "2주쯤 참아요" | 823px | 56px |
| 걸이 · AI에게 맡기기 · 줄자 | 1,297 · 1,899 · 2,714px | 32px |

너비 320~1280px 아홉 가지, **162장면을 크롬으로 재서** 넘침, 44px보다 작은 단추, 14px보다 작은 글자, 흐린 글자가 모두 0입니다(`data/phones.json`).

## 돌려 보기

```bash
pip install pillow fonttools brotli
python3 build.py --origin http://localhost:8000 --base ""   # dist/ 에 290쪽
python3 -m http.server 8000 -d dist
python3 -m unittest discover -s tests                       # 시험 72개
GENRANK_API_KEY=... python3 fetch_week.py                   # 새 주 받기. 키는 환경 변수와 저장소 비밀 칸에만
```

[자료와 날짜](docs/자료.md) · [화면](docs/화면.md) · [파일](docs/파일.md). 광고와 제휴 링크가 없고, 붙여 넣은 글을 보내지 않습니다. 출처: [GenRank.com](https://www.genrank.com/ko-kr), 세일 공지와 기사(`data/dates.csv`). 글꼴: Pretendard(SIL OFL).
