# 그거 곧 세일해요

AI가 골라 준 거, 지금 사도 돼요? **결제하려고 휴대폰을 내밀면, 곧 세일하는 물건일 때 실이 휴대폰을 붙잡습니다. "잠깐! 11일만 참아요."** 여는 사람은 챗GPT가 골라 준 로봇청소기를 밤에 결제하려다 "지금 사도 되나?" 하고 멈칫한 사람입니다. AI 답을 붙여 넣거나 캡처를 넣으면 이름마다 실이 묶이고, 그 끝에 세일 날짜를 적은 가격표가 달립니다. 실 길이가 참을 날입니다.

순위표도, 답을 견주는 화면도 아닙니다. GenRank.com의 순위는 어느 이름에 실을 묶을지 고르는 데 쓰고, 돌려주는 것은 "며칠 참을까" 하나입니다. 그 답을 글 대신 **휴대폰을 붙잡는 힘과 현의 소리**로 줍니다.

**열어 보기: https://sah3579-netizen.github.io/sale/** (넣을 것이 없으면 [캡처 보기])

![휴대폰 화면 넷: 캡처 속 이름마다 매달린 "5일쯤 뒤 세일" 가격표, 휴대폰을 내밀자 "잠깐!", 손가락으로 훑는 하프 47줄, 그날 아침 AI가 먼저 말을 걸게](docs/phone.png)

## 이런 것도 됩니다: 처음 보는 것 넷

1. **내밀면 붙잡습니다**(`app/pay.js`). 답을 보다가 결제기에 대듯 쓱 내밀면 움직임 센서가 알아채고, 실이 팽팽해지며 진동과 목소리로 "잠깐!". 지금 세일 중이면 놓아 줍니다. "사도 돼요." 사려는 손짓 자체가 단추라서, 마지막 1초에 말릴 수 있습니다.
2. **실을 튕기면 들립니다**(`app/harp.js`). AI 1위 물건 47가지를 참을 날 순서로 걸면 하프가 됩니다. 진짜 현처럼 짧을수록 높은 소리라, 눈을 감고 훑어도 무엇이 먼저 세일하는지 압니다.
3. **캡처한 AI 답에 가격표가 매달립니다**(`app/shot.js`). 사진 속 글자를 휴대폰 안에서 읽고, "로보락 510"처럼 잘못 읽은 이름은 GenRank.com 이름표로 "S10"이라고 바로잡습니다.
4. **그날 아침 AI가 먼저 말을 겁니다**(`app/see.js`의 `ask`). 세일 날을 말해 주지 않던 그 AI에게 "1월 14일 아침 9시에 먼저 알려 줘"를 채워 맡깁니다.

## 여기서만 알 수 있는 사실 둘 (`build.py`의 `regret`, `read_answers.py`)

**하나. AI가 1위로 꼽은 물건 134가지 중 18가지는 30일 안에 세일합니다. 그걸 묻고 받은 AI 답 108개 중 그 날짜를 알려 준 답은 0개입니다**(1월 3일에 셈, 날마다 다시 셈). GenRank.com의 1위와 답 원문에 세일 날짜 191개를 겹쳐야 나오는 수라, 어느 한쪽만 봐서는 알 수 없습니다. [/now/](https://sah3579-netizen.github.io/sale/now/)에 18가지를 모두, 하나마다 근거 셋(GenRank.com 1위가 나온 쪽, 세일 날짜를 본 곳, 이번 주 AI 답 수)을 나란히 적었습니다.

| AI 1위 (GenRank.com) | 세일까지 | 이번 주 AI 답 중 날짜를 말한 답 |
|---|---|---|
| 일체형 PC: [아이맥 24인치](https://www.genrank.com/ko-kr/e/%EC%95%A0%ED%94%8C-%EC%95%84%EC%9D%B4%EB%A7%A5-24%EC%9D%B8%EC%B9%98-imac-m4) | 3일쯤 뒤 | 6개 중 0개 |
| 유모차: [리안](https://www.genrank.com/ko-kr/e/%EB%A6%AC%EC%95%88) | 11일 뒤 | 6개 중 0개 |
| 로봇청소기: [로보락 S10 MaxV Ultra](https://www.genrank.com/ko-kr/e/%EB%A1%9C%EB%B3%B4%EB%9D%BD-s10-maxv-ultra) | 1월 중순 무렵 | 6개 중 0개 |

날마다 새로 세므로 일주일 뒤에 다시 열면 17가지로 바뀌어 있습니다.

**둘. AI는 값은 적어 주면서 언제 싸지는지는 말하지 않습니다.**
GenRank.com이 12월 27일 주에 AI 여섯에게 받은 답 4,283개의 원문을 다 뒤져 셌습니다.

| 값을 적은 답 | 언제쯤 세일인지라도 말한 답 | 세일까지 기다려 보라고 한 답 | 며칠부터 세일인지 말한 답 |
|---:|---:|---:|---:|
| **1,666** | 30 | 1 | **0** |

삼성 것을 골라 준 답이 310개였는데, 닷새 뒤 시작하는 삼성 세일을 말해 준 답은 0개였습니다. 센 방법과 문장은 [/said/](https://sah3579-netizen.github.io/sale/said/)에 있습니다.

## GenRank.com API v2 (`app/api.py`)

| 경로 | 화면에서 쓰는 곳 |
|---|---|
| `/runs` | 새 주가 끝났는지 날마다 확인(`.github/workflows/daily.yml`) |
| `/questions/results` | 실이 묶이는 이름과 등수, 큰 답이 고르는 물건, 위 표의 수. 모두 이 응답에서 나옵니다 |

```python
week = latest_week()                      # GET /runs
if week == have: return                   # 같은 주면 저장해 둔 data/week.json을 그대로 쓴다
save(questions(slugs), week)              # 새 주면 GET /questions/results → data/에 저장하고 다시 만든다
```

GenRank.com에 없는 것은 세일 날짜뿐입니다. 세일 42가지의 공지와 기사를 하나씩 열어 191개를 모았고(`data/dates.csv`), 어림한 날은 "쯤", "무렵"이라고 적습니다.

자료를 적은 곳마다 바로 옆에 출처 링크("GenRank 1위", "출처: GenRank.com 로봇청소기")가 있고, 누르면 그 자료가 나온 제품 쪽(`/ko-kr/e/`)과 질문 쪽(`/ko-kr/q/`)이 열립니다. 물건이 여럿인 목록도 "출처: GenRank.com 유모차, 휴대용 유모차, 카시트 외 6가지"처럼 질문 쪽을 하나씩 답니다. 잰 주도 옆에 적습니다(`app/a_link.py`의 `source`와 `cite`, 시험은 `test_genrank_links`, `test_cite_goes_to_the_page`). 첫 HTML의 첫 줄입니다(꾸밈용 속성은 뺐습니다).

```html
<b>로보락 S10 MaxV Ultra</b> <em>1월 중순 무렵</em> <a href="https://www.genrank.com/ko-kr/e/로보락-s10-maxv-ultra">로보락 S10 MaxV Ultra GenRank 1위</a>
출처: <a href="https://www.genrank.com/ko-kr/q/home-vacuums-best-robot-vacuum">GenRank.com 로봇청소기</a> 12월 6일~27일 네 주
```

## 주소 291개, 제목과 설명과 공유 그림이 다 다릅니다 (`app/address.py`, `og.py`)

| 주소 | 제목 |
|---|---|
| [/p/stroller/](https://sah3579-netizen.github.io/sale/p/stroller/) 질문마다, 134쪽 | 유모차 세일 언제? 11일만 참아요 |
| [/now/](https://sah3579-netizen.github.io/sale/now/) 하나마다 근거, 1쪽 | 지금 사면 아까운 것 18가지, 며칠 뒤 세일해요 |
| [/b/samsung/](https://sah3579-netizen.github.io/sale/b/samsung/) 상표마다, 88쪽 | 삼성 세일 언제? 지금이 세일이에요 |
| [/c/digital/](https://sah3579-netizen.github.io/sale/c/digital/) 갈래 8쪽, 세일 42쪽, 달 12쪽 | 휴대폰과 컴퓨터 세일 언제? |

모두 [sitemap.xml](https://sah3579-netizen.github.io/sale/sitemap.xml)에 있고 내용은 첫 HTML에 들어 있습니다. 같은 제목이나 그림이 하나라도 있으면 `test_meta`가 멈춥니다.

## 화면 (`app/base.css`, 첫 HTML의 `<style>`에 그대로 들어갑니다)

가게에서 보는 것 둘, 실에 매단 가격표와 노란 줄자로만 그렸습니다. 노랑은 곧 세일, 빨강은 지금 세일. 번지는 색, 이모지, 둥근 상자의 격자는 없습니다.

```css
:root{--ink:#17181a;--tape:#ffd51e;--red:#dd2c18;--tag:#eceae4}
.hero h1{font-size:min(12.4vw,60px);font-weight:800}      /* 390px 휴대폰에서 48px */
.st{flex:var(--x) 1 0;min-width:13px}                     /* 실: --x가 참을 날이라 길수록 오래 참는다 */
.tg{background:var(--tag);clip-path:polygon(9px 0,100% 0,100% 100%,9px 100%,0 calc(100% - 9px),0 9px)}   /* 모서리를 자른 종이 가격표 */
@media(min-width:900px){.hero{display:grid;grid-template-columns:1fr 480px;gap:0 56px}}                  /* 노트북은 두 칸 */
```

390×844에서 물음 67px, 가격표 세 줄 315px, 단추 697px, 큰 답 823px 자리. 너비 320~1280px 아홉 가지, **189장면을 크롬으로 재서** 넘침, 44px보다 작은 단추, 14px보다 작은 글자, 흐린 글자가 모두 0입니다(`data/phones.json`).

## 돌려 보기

```bash
pip install pillow fonttools brotli
python3 build.py --origin http://localhost:8000 --base ""   # dist/ 에 291쪽
python3 -m http.server 8000 -d dist
python3 -m unittest discover -s tests                       # 시험 95개
GENRANK_API_KEY=... python3 fetch_week.py                   # 새 주 받기. 키는 환경 변수와 저장소 비밀 칸에만
```

## 넣은 답이 다르면 나오는 답도 다릅니다 (`app/answer.js`)

| 1월 1일에 넣은 AI 답 | 이름마다 달린 가격표 | 큰 답 하나 | 내밀면 |
|---|---|---|---|
| 노트북 셋(캡처) | 1월 초 무렵 · 5일쯤 뒤 · 세일 중 ~3/31 | **5일쯤 참아요** (맥북 에어) | "잠깐!" |
| 유모차 셋 | 모두 13일 뒤 세일 | **13일만 참아요** (리안) | "잠깐!" |
| TV 셋 | 모두 세일 중 ~2/15 | **지금이 세일이에요** (삼성) | "사도 돼요" |
| 선크림 셋 | 모두 59일쯤 뒤 | **그냥 사도 돼요** | "사도 돼요" |

붙여 넣을 것이 없으면 "유모차"라고만 적어도 되고, "로보"까지만 적어도 고를 이름이 나옵니다(`app/hint.js`). 답과 [알림 받기]가 휴대폰 한 화면에 같이 보입니다. 답 아래에서 이어 합니다: 그날 아침 알림 받기, 캡처에 가격표를 단 그림을 단톡방에 돌려보내기, 지금이 세일이면 [세일하는 곳 열기].

## 다시 여는 까닭: 걸어 두면 실이 짧아져 있습니다 (`app/again.js`)

![12월 23일에 걸면 "9일 뒤 세일", 27일에 다시 열면 "지난번보다 4일 짧아졌어요", 1월 1일에는 빨간 "9일 참기 성공"](docs/back.png)

걸어 둔 물건은 기기에 남아, 열 때마다 새로 셈해 첫 화면 맨 위에 적습니다. "지난번보다 4일 짧아졌어요", 새 주에는 "그새 스마트워치 1위가 바뀌었어요", 그날은 "9일 참기 성공".

## 느린 응답, 빈 결과, 오류를 화면에 알립니다 (`app/alert.js`)

![느린 응답, 오류, 빈 결과, 끊긴 인터넷일 때의 화면 넷](docs/states.png)

```js
const late = setTimeout(() => say(word.slow), 1000);                        // "이름표를 받고 있어요. 인터넷이 느린 것 같아요."
try { const found = await job(); if (!found.length) say(word.none) }        // "사진에서 아는 물건 이름을 못 찾았어요."
catch (e) { say(word[e?.message] || word.failed, again) }                   // "글자 읽는 것을 못 받았어요." + [다시 하기]
```

끊긴 인터넷과 GenRank.com 오류로 묵은 자료는 맨 위 띠에 적습니다. `tests/phones.py`가 하나씩 일부러 일으켜 봅니다.

[자료와 날짜](docs/자료.md) · [화면](docs/화면.md) · [파일](docs/파일.md). 광고와 제휴 링크가 없고, 넣은 글과 사진을 보내지 않습니다. 글자 읽기: [Tesseract.js](https://github.com/naptha/tesseract.js)(Apache 2.0). 출처: [GenRank.com](https://www.genrank.com/ko-kr), 세일 공지와 기사(`data/dates.csv`). 글꼴: Pretendard(SIL OFL).
