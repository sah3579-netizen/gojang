"""붙여 넣은 AI 답에서 물건 이름을 제대로 찾는지. 답의 생김새(번호, 표, 줄글, 이모지, 영어)를 바꿔 가며 본다."""
import datetime as dt
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import build

NODE = shutil.which("node")
B = [["samsung", "삼성|samsung|갤럭시"], ["gram", "그램"], ["lg", "(?:^|[^0-9a-z가-힣])lg|엘지"], ["dyson", "다이슨|dyson"], ["steam", "steam|스팀"], ["uniqlo", "유니클로"]]
D = {"brands": B, "shop": {"samsung": "삼성전자", "gram": "LG전자", "lg": "LG전자", "dyson": "다이슨", "steam": "스팀", "uniqlo": "유니클로"},
     "items": {"tv": ["TV", "TV"], "phone": ["스마트폰", "스마트폰"], "robot": ["로봇청소기", "로봇청소기"], "padding": ["경량패딩", "경량패딩"], "inner": ["발열내의", "발열내의"], "buds": ["무선 이어폰", "무선이어폰"], "laptop": ["노트북", "노트북"], "aircon": ["에어컨", "에어컨"]},
     "names": [["삼성 Neo QLED 75QN70F", "a", "tv", 2, "samsung"], ["LG OLED 77형 C6", "b", "tv", 7, "lg"], ["삼성 갤럭시 S26 울트라", "c", "phone", 1, "samsung"], ["iPhone 18 Pro", "d", "phone", 3, ""], ["삼성 비스포크 AI 스팀", "e", "robot", 5, "samsung"],
               ["COS", "k", "inner", 4, ""], ["유니클로", "f", "inner", 1, "uniqlo"], ["유니클로", "f", "padding", 2, "uniqlo"], ["탑텐", "g", "padding", 6, ""], ["Samsung Galaxy Buds 4 Pro", "h", "buds", 1, "samsung"], ["LG 그램", "i", "laptop", 1, "gram"], ["LG전자", "l", "aircon", 2, "lg"]]}


@unittest.skipUnless(NODE, "node가 없으면 건너뛴다")
class Paste(unittest.TestCase):
    def top(self, text):
        js = "const P=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const [t,D]=JSON.parse(s);console.log(JSON.stringify(P.find(t,D).filter(o=>o.top).map(o=>o.say)))})"
        return json.loads(subprocess.run([NODE, "-e", js, str(ROOT / "app/find.js")], input=json.dumps([text, D]), capture_output=True, text=True, check=True).stdout)

    def find(self, text):
        js = "const P=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const [t,D]=JSON.parse(s);console.log(JSON.stringify(P.find(t,D).map(o=>[o.say,o.sale,o.hit?o.hit.item+o.hit.no:''])))})"
        return json.loads(subprocess.run([NODE, "-e", js, str(ROOT / "app/find.js")], input=json.dumps([text, D]), capture_output=True, text=True, check=True).stdout)

    def test_list(self):
        self.assertEqual(self.find("이런 제품이 좋아요.\n\n1. **삼성 Neo QLED 75QN70F** – 밝은 거실에\n2. **LG 올레드 evo C6 77형**: 영화 볼 때\n\n1번을 추천해요."), [["삼성 Neo QLED 75QN70F", "samsung", "tv2"], ["LG 올레드 evo C6 77형", "lg", "tv7"]])

    def test_table_and_emoji(self):
        self.assertEqual([x[1] for x in self.find("| 제품 | 값 |\n|---|---|\n| 다이슨 V15 디텍트 | 90만 원 |\n| LG 코드제로 A9 | 80만 원 |")], ["dyson", "lg"])
        self.assertEqual(self.find("🥇 갤럭시 버즈4 프로: 소음 차단"), [["갤럭시 버즈4 프로", "samsung", "buds1"]])

    def test_same_name_two_items(self):
        """유니클로는 패딩에도 내의에도 있다. 글에 나온 물건의 등수를 쓴다"""
        self.assertEqual(self.find("경량패딩은 유니클로가 무난하고 탑텐도 좋아요."), [["유니클로", "uniqlo", "padding2"], ["탑텐", "", "padding6"]])
        self.assertEqual(self.find("발열내의라면 유니클로를 추천합니다.")[0][2], "inner1")

    def test_other_model_is_not_it(self):
        """갤럭시 S25와 S26, 프로와 그냥 것은 다른 물건이라 등수를 붙이지 않는다"""
        self.assertEqual(self.find("1. 갤럭시 S25 울트라\n2. 갤럭시 S26 울트라"), [["갤럭시 S25 울트라", "samsung", ""], ["갤럭시 S26 울트라", "samsung", "phone1"]])
        self.assertEqual(self.find("- LG 그램 프로 16"), [["LG 그램 프로 16", "gram", ""]])

    def test_model_number_left_out(self):
        """GenRank.com 이름에만 제품 번호가 붙어 있어도 같은 물건이다. 울트라처럼 다른 물건을 뜻하는 말이면 아니다"""
        D["names"].append(["필립스 라떼고 2300 EP2330/19", "z", "robot", 2, ""])
        try:
            self.assertEqual(self.find("- 필립스 라떼고 2300")[0][2], "robot2")
            self.assertEqual(self.find("- 갤럭시 S26")[0][2], "")
        finally:
            D["names"].pop()

    def test_word_inside_name(self):
        """'비스포크 AI 스팀'의 스팀은 게임 세일이 아니다"""
        self.assertEqual([x[1] for x in self.find("삼성 비스포크 AI 스팀도 편해요.")], ["samsung"])

    def test_side_by_side(self):
        """나란히 적은 이름은 하나씩, 쌍점 앞이 '누구에게'면 뒤가 이름"""
        self.assertEqual([x[1] for x in self.find("- **유니클로 / 다이슨**: 무난해요")], ["uniqlo", "dyson"])
        self.assertEqual(self.find("- **갤럭시 사용자: 갤럭시 버즈4 프로.** 잘 이어져요."), [["갤럭시 버즈4 프로", "samsung", "buds1"]])

    def test_two_scripts(self):
        """영어로 적힌 GenRank.com 이름과 한글로 적힌 답을 같은 것으로 본다. 보여 줄 때는 한글로"""
        D["names"] += [["Bose QuietComfort Ultra Headphones (2nd Gen)", "y", "buds", 2, ""], ["Cetaphil", "x", "buds", 3, ""], ["브람스 (안마의자 브랜드)", "w", "buds", 4, ""]]
        try:
            self.assertEqual(self.find("무선 이어폰 말고\n- 보스 콰이어트컴포트 울트라 헤드폰 2세대")[0][2], "buds2")
            self.assertEqual([x[::2] for x in self.find("무선 이어폰은 세타필이나 브람스가 좋아요.")], [["세타필", "buds3"], ["브람스", "buds4"]])
        finally:
            del D["names"][-3:]

    def test_front_words(self):
        """이름 앞에 붙은 말과 상품 제목의 꺾쇠는 떼고, 이름이 아닌 말은 넣지 않는다"""
        self.assertEqual([x[0] for x in self.find("- 예산을 조금 더 쓸 수 있다면 갤럭시 버즈4 프로")], ["갤럭시 버즈4 프로"])
        self.assertEqual([x[0] for x in self.find("- [1+1] 다이슨 슈퍼소닉]")], ["다이슨 슈퍼소닉"])
        self.assertEqual([x[0] for x in self.find("- 뛰어난 저소음 설계와 깔끔한 삼성 디자인\n- 다이슨 V15")], ["삼성", "다이슨 V15"])

    def test_not_a_pick(self):
        """쓰는 기기, 주소, 다른 낱말 속에 든 이름은 추천이 아니다"""
        self.assertEqual(self.find("갤럭시 사용자라면 편해요. ([news.samsung.com](https://news.samsung.com/kr))\nhttps://www.lg.co.kr/tv"), [])
        self.assertEqual(self.find("macOS에서도 돌아가요."), [])

    def test_company_name_steps_back(self):
        """제품이 적혀 있으면 회사 이름만 적힌 줄은 빼고 보여 준다"""
        self.assertEqual([x[0] for x in self.find("### 삼성\n- 삼성 Neo QLED 75QN70F")], ["삼성 Neo QLED 75QN70F"])

    def test_same_company(self):
        """한 회사의 다른 물건을 나란히 적어도 하나로 합치거나 빠뜨리지 않는다. 옆줄의 에어컨 때문에 그램과 TV까지 에어컨으로 읽지도 않는다"""
        self.assertEqual([x[:2] for x in self.find("1. LG 그램 프로 16\n2. LG 휘센 에어컨\n3. LG 올레드 TV")], [["LG 그램 프로 16", "gram"], ["LG 휘센 에어컨", "lg"], ["LG 올레드 TV", "lg"]])
        self.assertEqual([x[1:] for x in self.find("에어컨 추천이에요.\n1. LG 휘센\n2. LG 그램 프로 16")], [["lg", "aircon2"], ["gram", ""]])
        self.assertEqual([x[0] for x in self.find("1. 삼성 비스포크 냉장고\n2. 삼성 QLED TV")], ["삼성 비스포크 냉장고", "삼성 QLED TV"])      # "고"로 끝나는 물건

    def test_between_two(self):
        """둘 중에 고민하는 말을 그대로 적어도 이름만 남긴다"""
        self.assertEqual([x[0] for x in self.find("갤럭시 S26 울트라, iPhone 18 Pro 중에 고민이야")], ["갤럭시 S26 울트라", "iPhone 18 Pro"])

    def test_what_was_asked(self):
        """무엇을 물은 답인지 안다. 물건을 하나씩 적은 장보기 목록이면 모른다고 한다"""
        self.assertEqual(self.top("에어컨 추천해 줘\n원룸이면 이게 좋아요.\n1. LG전자\n2. 어느 회사 에어컨"), ["LG전자"])
        self.assertEqual(self.top("1. LG 그램\n2. LG전자 에어컨\n3. LG 올레드 TV"), [])

    def test_not_a_name(self):
        """말로 이어진 토막, 제목에 붙은 말은 이름이 아니다"""
        self.assertEqual([x[0] for x in self.find("- 다이슨은 강한 흡입력과 조용한 소음\n- 다이슨 V15 주요 특징\n- 여러 리뷰는 다이슨")], ["다이슨 V15"])

    def test_real_answers(self):
        """진짜 AI 답으로 시험한 결과가 열에 아홉을 넘는다(try_paste.py가 새 주마다 다시 잰다)"""
        t = json.loads((ROOT / "data/paste.json").read_text(encoding="utf-8"))
        self.assertGreater(t["answers"], 500)
        self.assertGreater(t["found"] / t["want"], .9)
        self.assertGreater(t["pick"] / t["answers"], .7)
        self.assertGreater(t["right"] / t["pick"], .85)

    def test_nothing(self):
        self.assertEqual(self.find("여행은 날씨가 좋을 때 가는 것이 좋아요.\n추천 이유\n가격대"), [])
        self.assertEqual(self.find(""), [])


class NewPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.DIST = pathlib.Path(tempfile.mkdtemp())
        cls.s = build.Site(dt.date(2026, 12, 29), "https://example.org", "/sale")
        cls.s.write()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(build.DIST)
        build.DIST = ROOT / "dist"

    def test_months(self):
        self.assertEqual(len(self.s.months), 12)
        t = (build.DIST / "month/2027-01/index.html").read_text(encoding="utf-8")
        self.assertIn("<h1 class=\"h\">1월에 하는 세일</h1>", t)
        self.assertIn("삼성전자 세일 페스타", t)
        self.assertIn('href="/sale/month/2027-02/"', t)

    def test_feed(self):
        """구독 달력: 어림한 날은 '어림'이라고 적고, 다시 만들어도 같은 일정이면 이름표(UID)가 같다. 한 줄은 75바이트까지"""
        f = build.DIST / "sale/oliveyoung/sale.ics"
        a = f.read_bytes()
        self.assertIn("(어림)", a.decode())
        self.assertTrue(all(len(x) <= 75 for x in a.split(b"\r\n")))
        uid = [x for x in a.split(b"\r\n") if x.startswith(b"UID")]
        self.assertEqual(len(uid), len(set(uid)))
        b = build.Site(dt.date(2027, 1, 15), "https://example.org", "/sale")
        b.feed("/sale/oliveyoung/", "올영세일", "oliveyoung")
        self.assertEqual(uid, [x for x in f.read_bytes().split(b"\r\n") if x.startswith(b"UID")][:len(uid)])
        f.write_bytes(a)

    def test_said_page(self):
        """AI가 한 말을 숫자와 함께 그대로 보여 준다"""
        s = build.Site(dt.date(2026, 12, 29), "https://example.org", "/sale")
        s.said = {"week": "2026-12-27", "asked": 2, "sum": {"answers": 12, "word": 5, "when": 2, "start": 0, "end": 1}, "ai": {"GPT-6 Luna": [6, 3, 2, 0, 1], "Claude Haiku": [6, 2, 0, 0, 0]},
                  "lines": [{"q": "q", "ask": "TV 추천해 줘", "ai": "GPT-6 Luna", "k": "when", "t": "급하지 않으면 11월 블랙프라이데이를 노려 보세요."}], "before": [{"week": "2026-12-20", "answers": 12, "word": 4, "when": 1, "start": 0, "end": 0}]}
        s.said_page()
        t = (build.DIST / "said/index.html").read_text(encoding="utf-8")
        for w in ("<b>하나도 없었어요</b>", "챗GPT, <a href", "며칠까지인지 말한 답은 1개", "12월\u00a020일 주"):
            self.assertTrue(w in t, w)
        self.assertTrue(all(w in s.why() for w in ("<b>0개</b>", "12월 27일 주<br>AI 답 12개 중")))      # 어느 주의 답인지 늘 함께 적는다
        s.said["sum"]["start"] = 3
        self.assertTrue("<b>3개</b>" in s.why())
        s.said_page()
        self.assertTrue("<b>3개뿐이었어요</b>" in (build.DIST / "said/index.html").read_text(encoding="utf-8"))

    def test_said_is_current(self):
        """남아 있는 자료: 답을 센 주와 추천 차례를 받은 주가 같고, 물건 질문마다 센 수가 있다"""
        self.assertEqual(self.s.said["week"], self.s.week["to"])
        self.assertGreater(self.s.told()["answers"], 1000)
        self.assertGreater(len(self.s.said["q"]), 100)

    def test_stores(self):
        """상표 자신의 세일이 가게 세일보다 앞서고, 그 가게에 없는 것으로 아는 이름은 잇지 않는다"""
        w = lambda i, n: self.s.who({"sale": i}, n)
        self.assertEqual([w("babyfair", "이케아 스니글라르"), w("babyfair", "리안 드림콧"), w("wine", "몬테스 알파"), w("wine", "코스트코"), w("oliveyoung", "EltaMD UV Clear"), w("", "에어르 더 그램"), w("", "LG 그램 14"), w("", "드리미 T16 Pro Steam"), w("", "Samsung Notes")],
                         ["ikea", "babyfair", "wine", "", "", "", "gram", "seolbig", ""])

    def test_joins(self):
        """제 세일이 없는 상표는 기사에 이름이 나온 가게 세일 가운데 가까운 것에 잇는다. 근거 없는 줄은 없다"""
        for j in self.s.joins:
            self.assertIn(j["sale"], self.s.sales)
            self.assertTrue(j["source"].startswith("https://") and 2023 <= int(j["year"]) <= int(j["checked"][:4]), j)
        at = lambda d, n: build.Site(dt.date.fromisoformat(d), "https://example.org", "").who({"sale": ""}, n)
        self.assertEqual([at("2026-12-30", "로보락 S10 MaxV Ultra"), at("2027-04-20", "로보락 S10 MaxV Ultra"), at("2026-12-30", "삼성 QLED 75Q7F"), at("2026-12-30", "위닉스 제습기"), at("2026-12-30", "에어팟 프로 3"), at("2026-12-30", "맥북 에어 13"), at("2026-12-30", "레드미 패드 2")], ["seolbig", "11st", "samsung", "", "naver", "apple", "mifan"])

    def test_joins_when_pasted(self):
        """같은 가게 세일에 이어진 두 상표를 하나로 뭉치지 않는다"""
        js = "const P=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const [t,D]=JSON.parse(s);console.log(JSON.stringify(P.find(t,D).map(o=>[o.say,o.sale])))})"
        got = json.loads(subprocess.run([NODE, "-e", js, str(ROOT / "app/find.js")], input=json.dumps(["로봇청소기 추천이에요.\n1. 로보락 Q9 새것\n2. 에코백스\n3. 나르왈 플로우", self.s.known()]), capture_output=True, text=True, check=True).stdout)
        self.assertEqual(got, [["로보락 Q9 새것", "seolbig"], ["에코백스", "seolbig"], ["나르왈 플로우", "seolbig"]])
        bag = "기내용 캐리어 추천이에요.\n1. 어디꺼 라이트 캐리어 20인치\n2. 캐리어 에어컨 말고 여행 가방 캐리어"
        got = json.loads(subprocess.run([NODE, "-e", js, str(ROOT / "app/find.js")], input=json.dumps([bag.split("\n2.")[0], self.s.known()]), capture_output=True, text=True, check=True).stdout)
        self.assertEqual(got, [], "여행 가방을 에어컨 회사로 읽지 않는다")


if __name__ == "__main__":
    unittest.main()
