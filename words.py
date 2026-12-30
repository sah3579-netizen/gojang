"""말을 맞추는 표와 함수. GenRank.com이 적은 이름을 사람들이 부르는 말로 바꾸고, 물건과 가게와 갈래를 잇는다. 셈과 화면은 build.py에 있다."""
import re

MALLS = ("seolbig", "gmarket", "naver", "coupang", "11st", "ssgday")
SMALL = "oliveday"
SHOPS = MALLS + ("oliveyoung", "ohouse", "29cm", "dept", "abcmart", "wine", "babyfair", "kpet", "catfesta", "camping")      # 여러 상표를 함께 파는 곳
FAMILY = {"galaxybook": "samsung", "gram": "lg", "mifan": "xiaomi"}      # 제 이름의 세일이 따로 있는 물건과 그 상표
READ = {"aestura": "에스트라", "royal canin": "로얄캐닌", "dr. elsey": "닥터엘시", "joolz": "줄즈", "inglesina": "잉글레시나", "hisense": "하이센스", "sidiz": "시디즈", "braun": "브라운", "hp ": "HP", "le creuset": "르크루제", "cetaphil": "세타필", "romand": "롬앤", "häagen": "하겐다즈", "stanley": "스탠리", "sony": "소니", "decathlon": "데카트론", "loro piana": "로로피아나", "steam": "스팀"}
# 어느 상표든 파는 가게의 세일: 온라인몰은 모두에, 백화점과 편집숍은 옷과 신발에
STORES = {"옷과 신발": ("dept", "musinsa", "29cm"), "집과 부엌": ("ohouse",)}
AIS = (("gpt", "챗GPT"), ("gemini", "제미나이"), ("claude", "클로드"), ("google|overview|ai mode", "구글 AI 개요"), ("naver.*(tab|탭)|ai ?tab|ai ?탭", "네이버 AI 탭"), ("naver|브리핑|brief", "네이버 AI 브리핑"), ("grok", "그록"), ("perplexity", "퍼플렉시티"), ("copilot", "코파일럿"))
NUM = dict(enumerate("하나 둘 셋 넷 다섯 여섯 일곱 여덟 아홉 열".split(), 1))
GROUP = {"휴대폰과 컴퓨터": "digital", "가전": "appliance", "집과 부엌": "home", "화장품": "beauty", "옷과 신발": "fashion", "아기와 반려동물": "family", "먹을 것": "food", "여행과 놀이": "fun"}


def ai(name):
    """GenRank.com이 적은 AI 이름을 사람들이 부르는 말로"""
    return next((k for w, k in AIS if re.search(w, name, re.I)), name)


def fold(x):
    """달력 파일은 한 줄이 75바이트를 넘으면 나누고, 이어지는 줄은 빈칸으로 시작한다(RFC 5545)"""
    out, n = "", 0
    for c in x:
        w = len(c.encode())
        if n + w > 74:
            out, n = out + "\r\n ", 1
        out, n = out + c, n + w
    return out


# 물건을 부르는 다른 말. items.csv의 찾는 말 가운데 상표나 너무 넓은 말("갤럭시", "캠핑")을 뺀 것
ALSO = set("티비 텔레비전 휴대폰 핸드폰 자외선차단제 스니커즈 세탁기 건조기 틴트 헤어드라이어 사료 와인 식세기 헤드셋 프로젝터 외장하드 공청기 전기레인지 전기밥솥 면도기 모션데스크 쇼파 후라이팬 폼클렌징 샴푸 내복 티셔츠 스웨터 셔츠 데님 트레이닝복 요가복 책가방 물티슈 모래 패딩 코트 커튼 세럼 청소기 모니터 에어컨 유모차".split())

WIDE = set("브랜드 옷 장비 가구 PC 패드 팩트 크림 오일 매트 의자 침대 스타일러".split())      # 이름 끝에 있지만 그 물건만 뜻하지는 않는 말


# 영어로만 적힌 이름에서 우리말로 부르는 낱말. 제품 번호는 그대로 둔다
KO = {k: v for p in "samsung 삼성, galaxy 갤럭시, buds 버즈, watch 워치, tab 탭, apple 애플, iphone 아이폰, airpods 에어팟, google 구글, pixel 픽셀, sony 소니, bravia 브라비아, bose 보스, quietcomfort 콰이어트컴포트, headphones 헤드폰, sennheiser 젠하이저, momentum 모멘텀, xiaomi 샤오미, redmi 레드미, pad 패드, smart 스마트, band 밴드, active 액티브, monitor 모니터, the 더, freestyle 프리스타일, gen 세대, dyson 다이슨, supersonic 슈퍼소닉, neural 뉴럴, hair 헤어, dryer 드라이어, dreame 드리미, adidas 아디다스, adizero 아디제로, evo 에보, nike 나이키, golf 골프, asics 아식스, novablast 노바블라스트, hoka 호카, clifton 클리프톤, lenovo 레노버, asus 에이수스, hisense 하이센스, panasonic 파나소닉, braun 브라운, series 시리즈, sidiz 시디즈, ikea 이케아, locknlock 락앤락, zojirushi 조지루시, aestura 에스트라, atobarrier 아토베리어, cream 크림, cetaphil 세타필, spao 스파오, decathlon 데카트론, patagonia 파타고니아, orijen 오리젠, acana 아카나, royal 로얄, canin 캐닌, indoor 인도어, inglesina 잉글레시나, joolz 줄즈, sonos 소노스, arc 아크, hp HP, victus 빅터스, canada 캐나다, goose 구스, arc'teryx 아크테릭스, loro 로로, piana 피아나, häagen-dazs 하겐다즈, pro 프로, max 맥스, ultra 울트라, plus 플러스, mini 미니, air 에어, lite 라이트".split(", ") for k, v in [p.split(" ")]}


def ko(n):
    """Samsung Galaxy Buds 4 Pro → 갤럭시 버즈 4 프로. 부르는 말만 바꾸고, 누르면 가는 GenRank.com 쪽은 그대로다"""
    n = re.sub(r"갤럭시(?=탭|북|버즈|워치|핏|링)", "갤럭시 ", n)
    w = n.split(" ")
    if not re.search("[가-힣]", n) and w[0].lower() in KO:
        n = " ".join(re.sub(r"^[A-Za-z]+(?=\d*$)", lambda m: KO.get(m.group().lower(), m.group()), x) for x in w)
        n = re.sub(r"(\d)(?:nd|rd|th) 세대", r"\1세대", n).replace("삼성 Electronics", "삼성전자").replace("헤어 드라이어", "헤어드라이어").replace("로얄 캐닌", "로얄캐닌").replace("캐나다 구스", "캐나다구스").replace("로로 피아나", "로로피아나")
    return re.sub(r"^삼성 (?=갤럭시 )|^애플 (?=아이폰|아이패드|아이맥|에어팟|맥북)", "", n)


def tidy(x):
    """GenRank.com의 이름은 "갤럭시탭"과 "갤럭시 탭", "Galaxy Buds"와 "갤럭시 버즈"가 섞여 있다. 한 화면에서 어긋나 보이지 않게 맞춘다"""
    if isinstance(x, dict):
        return {k: ko(v) if k == "name" and isinstance(v, str) else tidy(v) for k, v in x.items()}
    return [tidy(v) for v in x] if isinstance(x, list) else x
