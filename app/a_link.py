"""화면에 GenRank.com 자료(추천 이름, 등수, 답의 수)를 적는 곳마다 바로 옆에 다는 출처 링크. build.py가 쪽을 만들 때 여기 셋만 쓴다.

첫 화면의 첫 HTML에 실제로 나가는 모습 (1월 2일, 꾸밈용 속성은 뺐다)
  가격표 세 줄       로보락 S10 MaxV Ultra [1월 중순 무렵] <a href="https://www.genrank.com/ko-kr/e/로보락-s10-maxv-ultra">GenRank 1위</a>
                     삼성 비스포크 AI 스팀 울트라 [세일 중 ~2/15] <a href="https://www.genrank.com/ko-kr/e/삼성-비스포크-ai-스팀-울트라">GenRank 2위</a>
  큰 답 아래         출처: <a href="https://www.genrank.com/ko-kr/q/home-vacuums-best-robot-vacuum">GenRank.com 로봇청소기</a> 12월 6일~27일 네 주
  지금 사면 아까운 것  유모차 [12일 뒤] AI 1위 리안 <a href="https://www.genrank.com/ko-kr/e/리안">GenRank 1위</a>
  여러 물건의 목록     출처: <a href="https://www.genrank.com/ko-kr/q/baby-strollers-best-strollers">GenRank.com 유모차</a>, <a href=".../q/...">휴대용 유모차</a>, ... 외 몇 가지 12월 6일~27일 네 주
  가격표 134장       TV [세일 ~2/15] <a href="https://www.genrank.com/ko-kr/q/electronics-tvs-best-general-2">GenRank TV 1위 삼성</a>
어디로 잇나        이름과 등수는 그 제품이나 상표 쪽(/e/), 물건마다의 차례와 답의 수는 그 질문 쪽(/q/), 질문이 여럿이면 카테고리 쪽(/c/)
빠진 곳은 없나      tests/test_site.py의 test_genrank_links, test_now가 만든 HTML을 열어 하나씩 센다
"""
import html
import urllib.parse

SITE = "https://www.genrank.com/ko-kr"


def page_of(kind, key):
    """그 자료가 나온 GenRank.com 쪽의 주소. kind: "e"는 제품과 상표, "q"는 질문, "c"는 카테고리"""
    return f"{SITE}/{kind}/{urllib.parse.quote(key)}"


def source(kind, key, text, cls="gr", about=""):
    """이름이나 등수 바로 옆의 링크. source("e", "리안", "GenRank 1위", about="리안")
    about은 링크만 따로 읽어 주는 기기에서도 무엇의 등수인지 알게 하는 말이라 화면에는 보이지 않는다"""
    return f'<a class="{cls}" href="{page_of(kind, key)}">' + (f'<span class="vh">{html.escape(about)} </span>' if about else "") + f"{html.escape(text)}</a>"


def cite(span, url="", name="", lead="출처", more=(), rest=0):
    """목록이나 수 바로 옆의 한 줄: GenRank.com의 어느 쪽에서 온, 어느 주(span)의 자료인가.
    물건이 여럿이면 more에 그 질문 쪽을 하나씩 더 잇고, 적지 못한 수(rest)를 적는다"""
    also = "".join(f', <a href="{u}">{html.escape(n)}</a>' for u, n in more) + (f" 외\u00a0{rest}가지" if rest > 0 else "")
    return f'<p class="cite">{lead}: <a href="{url or SITE}">GenRank.com{" " + html.escape(name) if name else ""}</a>{also} <span class="nb">{span}</span></p>'
