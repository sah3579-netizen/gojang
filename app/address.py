"""어떤 주소가 있고, 주소마다 제목과 설명과 공유 그림을 어떻게 다는가. build.py의 page()가 쪽을 하나 만들 때마다 부른다.

쪽마다 따로 열리는 주소
  /                  첫 화면: AI 답을 붙여 넣는 곳
  /p/{물건}/         GenRank.com 질문 하나에 한 쪽   예) /p/tv/        "TV 세일 언제? 2일만 참아요"
  /b/{상표}/         상표 하나에 한 쪽               예) /b/samsung/   "삼성 세일 언제? 2일만 참아요"
  /c/{갈래}/         GenRank.com 카테고리를 묶은 갈래  예) /c/digital/
  /sale/{세일}/      세일 하나에 한 쪽               예) /sale/samsung/ "삼성전자 세일 페스타 2027년 언제?"
  /month/{달}/       달마다 한 쪽                    예) /month/2027-01/
  /now/              지금 사면 아까운 것: AI 1위인데 30일 안에 세일하는 것 모두, 하나마다 근거
  /week/ /said/ /how/  이번 주에 달라진 것, AI가 세일을 말한 문장, 날짜 보는 법
모두 미리 만든 HTML이라 내용이 첫 문서에 들어 있다. 제목이나 설명이나 공유 그림이 같은 쪽이 없는지는 tests/test_site.py의 test_meta가 본다.
"""
import html

e = html.escape


def tags(url, title, desc, image):
    """그 쪽만의 제목, 설명, 대표 주소, 공유 그림. image는 og.py가 쪽마다 따로 그린 그림(/og/p-tv.png)"""
    return (f'<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{e(url)}">'
            f'<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(url)}">'
            f'<meta property="og:image" content="{e(image)}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">')


def sitemap(origin, paths, day):
    return ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(f"<url><loc>{e(origin + p)}</loc><lastmod>{day}</lastmod></url>" for p in paths) + "</urlset>")


def robots(origin):
    return f"User-agent: *\nAllow: /\nSitemap: {origin}/sitemap.xml\n"
