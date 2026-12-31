"""살 것 목록을 놓고 며칠 참을지 정하는 곳(app/see.js). 큰 가격표, 급할 때 살 것, 보내는 말을 본다."""
import datetime as dt
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
NODE = shutil.which("node")
T = (dt.date(2026, 12, 30) - dt.date(1970, 1, 1)).days
D = {"lim": 30, "malls": ["far", "gr"], "of": 6, "six": "여섯", "base": "", "tail": "", "things": {"tab": "태블릿"},
     "sales": {"ss": {"n": "삼성전자 세일 페스타", "p": [[T + 2, T + 47, "알림"]]}, "ap": {"n": "애플 신학기 행사", "w": "대학생과 교직원만 돼요", "p": [[T + 7, T + 71, "쯤"]]},
               "lg": {"n": "라이프 쇼핑대축제", "p": [[T - 12, T + 32, "알림"]]}, "far": {"n": "올영세일", "p": [[T + 61, T + 67, "쯤"]]}, "gr": {"n": "그램 신학기", "p": [[T + 2, T + 85, "무렵"]]}}}
o = lambda say, sale, no=1, ai=6: {"say": say, "sale": sale, "no": no, "item": "tab", "slug": say, "ai": ai}
m = lambda say, sale, no=1, ai=6: dict(o(say, sale, no, ai), item=say)      # 저마다 다른 물건
N = [{"name": "갤럭시탭", "slug": "갤럭시탭", "item": "tab", "no": 1, "sale": "ss"}, {"name": "LG 울트라탭", "slug": "u", "item": "tab", "no": 4, "sale": "lg"}, {"name": "LG 지패드", "slug": "g", "item": "tab", "no": 9, "sale": "lg"}]


@unittest.skipUnless(NODE, "node가 없으면 건너뛴다")
class See(unittest.TestCase):
    def run_(self, call, L):
        js = f"const S=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{{const [L,D,T,N]=JSON.parse(s);console.log(JSON.stringify({call}))}})"
        return json.loads(subprocess.run([NODE, "-e", js, str(ROOT / "app/see.js")], input=json.dumps([L, D, T, N]), capture_output=True, text=True, check=True).stdout)

    def test_tag(self):
        """여러 물건을 살 거면 한 달 안에서 가장 많이 세일하는 첫날을 고른다"""
        t = lambda *L: self.run_("S.tag(L,D,T)", L)
        self.assertEqual(t(o("갤럭시탭", "ss")), ["soon", "2일만", "참아요", "1월 1일 금요일, 삼성전자 세일 페스타"])
        self.assertEqual(t(m("갤럭시탭", "ss"), m("맥북", "ap")), ["soon", "7일쯤", "참아요", "1월 6일쯤, 둘 다 세일해요. 1가지는 대학생과 교직원만 돼요"])
        self.assertEqual(t(o("울트라탭", "lg")), ["on", "지금이", "세일이에요", "라이프 쇼핑대축제. 1월 31일까지 해요"])
        self.assertEqual(t(o("선크림", "far")), ["far", "그냥", "사도 돼요", "한 달 안에는 큰 세일이 없어요. 가장 빠른 것이 3월 1일쯤이에요"])
        self.assertEqual(t(o("모르는 것", ""))[3], "해마다 하는 큰 세일을 못 찾았어요")

    def test_lead(self):
        """같은 물건 여럿을 견주는 목록이면, 적힌 차례가 아니라 GenRank.com 순위가 가장 앞선 것 하나를 놓고 답한다"""
        t = lambda *L: self.run_("S.tag(L,D,T)", L)
        L = [o("아이패드", "ap", 5, 2), o("갤럭시탭", "ss", 1, 6)]
        self.assertEqual(t(*L), ["soon", "2일만", "참아요", "갤럭시탭, 1월 1일부터 세일해요. AI 여섯이 모두 추천, 합쳐서 1위"])
        b = self.run_("S.best(L,D,T)", L)
        self.assertEqual([b["k"], b["top"], [x["say"] for x in b["hot"]]], [2, 1, ["갤럭시탭"]])
        self.assertEqual(t(o("울트라탭", "lg", 2, 4), o("갤럭시탭", "ss", 3, 5)), ["on", "지금이", "세일이에요", "울트라탭, 1월 31일까지 해요. AI 여섯 중 4곳이 추천, 합쳐서 2위"])
        self.assertEqual(t(o("그램탭", "gr", 1, 3), o("갤럭시탭", "ss", 2, 5)), ["soon", "조금만", "참아요", "그램탭, 1월 초 무렵 세일해요. AI 여섯 중 3곳이 추천, 합쳐서 1위"])
        self.assertEqual(t(o("아이패드", "ap", 1, 6), o("갤럭시탭", "ss", 2, 5))[1:], ["7일쯤", "참아요", "아이패드, 1월 6일쯤부터 세일해요. 대학생과 교직원만 돼요. AI 여섯이 모두 추천, 합쳐서 1위"])
        self.assertEqual(self.run_("S.tell(L,D,T)", L), "AI가 골라 준 갤럭시탭, 오늘 샀으면 2일 차이로 세일 놓칠 뻔. 1월 1일부터 세일해. AI 여섯이 다 추천했고 합치면 태블릿 1위래.")
        self.assertIsNone(self.run_("S.lead(L,D)", [m("갤럭시탭", "ss"), m("버즈", "ss")]))

    def test_lead_in_a_real_answer(self):
        """진짜 답에는 모르는 이름과 다른 물건이 섞인다. 무엇을 물은 답인지 알면(top) 그 물건에서, 모르면 절반 넘게 나온 물건에서 고른다"""
        who = lambda *L: (self.run_("S.lead(L,D)", L) or {}).get("say")
        self.assertEqual(who(o("아이패드", "ap", 5), dict(o("모르는 탭", ""), slug=""), dict(o("또 모르는 탭", ""), slug=""), o("갤럭시탭", "ss", 1), m("버즈", "ss")), "갤럭시탭")
        self.assertEqual(who(dict(o("갤럭시탭", "ss", 3), top=1), dict(o("모르는 탭", ""), slug="")), "갤럭시탭")
        self.assertIsNone(who(o("갤럭시탭", "ss", 3), dict(o("모르는 것", ""), slug="")))
        self.assertEqual(who(m("버즈", "ss"), m("버즈", "ss"), dict(o("갤럭시탭", "ss", 3), top=1)), "갤럭시탭")
        self.assertIsNone(who(o("갤럭시탭", "ss")))

    def test_one(self):
        """무엇을 보고 골랐는지와 나머지는 어떤지. 앞선 것이 한 달 안에 세일하지 않으면 기다리지 말라고 한다"""
        h = lambda *L: self.run_("S.one(L,D,T)", L).replace("\u00a0", " ")
        a = h(o("아이패드", "ap", 5, 2), o("갤럭시탭", "ss", 1, 6))
        self.assertTrue('href="https://www.genrank.com/ko-kr"' in a and "AI 추천이 가장 앞선 것으로 골랐어요. 둘 다 세일하는 날은 <b>1월 6일쯤</b>이에요. 1가지는 대학생과 교직원만 돼요." in a and "GenRank.com 태블릿</a>" in a, a)
        self.assertTrue("나머지 2가지도 그날 세일해요." in h(o("갤럭시탭", "ss", 1), o("갤럭시탭 라이트", "ss", 2), o("갤럭시탭 울트라", "ss", 3)))
        self.assertTrue("나머지 2가지 중 1가지도 그날 세일해요." in h(o("갤럭시탭", "ss", 1), o("가", "", 2), o("갤럭시탭 울트라", "ss", 3)))
        self.assertTrue("나머지는 한 달 안에 찾은 세일이 없어요." in h(o("갤럭시탭", "ss", 1), o("가", "", 2), o("나", "far", 3)))
        self.assertTrue("나머지는 날이 달라요." in h(o("그램탭", "gr", 1), o("울트라탭", "lg", 2)))
        # 앞선 것이 곧 세일하지 않으면: 답은 그것 그대로, 곧 세일하는 것이 있으면 그것도 알려 준다
        self.assertTrue("기다릴 수 있으면 <b>갤럭시탭</b>(2위), 1월 1일부터 세일해요." in h(o("소니", "", 1), o("갤럭시탭", "ss", 2)))
        self.assertTrue("지금 세일 중인 것은 <b>울트라탭</b>(2위)예요." in h(o("소니", "", 1), o("울트라탭", "lg", 2)))
        self.assertEqual(self.run_("S.tag(L,D,T)", [o("소니", "", 1, 5), o("갤럭시탭", "ss", 2)]), ["far", "그냥", "사도 돼요", "소니, 해마다 하는 큰 세일을 못 찾았어요. AI 여섯 중 5곳이 추천, 합쳐서 1위"])
        self.assertEqual(self.run_("S.tag(L,D,T)", [o("선탭", "far", 1), o("갤럭시탭", "ss", 2)])[1:], ["그냥", "사도 돼요", "선탭, 한 달 안에 큰 세일이 없어요. AI 여섯이 모두 추천, 합쳐서 1위"])
        self.assertEqual(self.run_("S.tell(L,D,T)", [o("소니", "", 1), o("갤럭시탭", "ss", 2)]), "AI가 골라 준 소니는 곧 하는 세일이 없으니 그냥 사도 된대. AI 여섯이 다 추천했고 합치면 태블릿 1위래.")
        self.assertEqual(h(o("갤럭시탭", "ss")), "")
        self.assertEqual(h(m("갤럭시탭", "ss"), m("버즈", "ss")), "")
        self.assertEqual(self.run_("S.tell(L,D,T)", [m("갤럭시탭", "ss"), m("아이패드", "ap")]), "갤럭시탭, 아이패드 살 거면 7일쯤 참자. 1월 6일쯤이면 다 세일이래.")

    def test_hush(self):
        """큰 답 아래의 한 줄: 넣은 물건의 상표로 세고, 상표를 모르면 그 물음으로 센다. 모르면 말하지 않는다"""
        D = dict(wk="12월 27일 주", things={"tv": "TV"}, rec={"samsung": ["삼성", 1310, 0]}, hush={"tv": [6, 1]}, base="", tail="")
        js = 'const S=require(process.argv[1]);console.log(JSON.stringify(JSON.parse(process.argv[2])[0].map(o=>S.hush(o,JSON.parse(process.argv[2])[1]))))'
        a, b, c = json.loads(subprocess.run([NODE, "-e", js, str(ROOT / "app/see.js"), json.dumps([[{"sale": "samsung", "item": "tv"}, {"sale": "lg", "item": "tv"}, {"sale": "lg", "item": "x"}], D])], capture_output=True, text=True, check=True).stdout)
        self.assertTrue("12월 27일 주, 삼성 것을 골라 준 AI 답 1,310개" in a and "<b>0개</b>예요" in a)
        self.assertTrue("TV를 묻고 받은 AI 답 6개 중" in b and "<b>1개</b>뿐이에요" in b)
        self.assertEqual(c, "")

    def test_later(self):
        """한 달 안에 세일이 없으면 다음 세일에 알림을 걸 수 있다"""
        f = lambda *L: self.run_("S.later(L,D,T)", L)
        self.assertEqual(f(o("선탭", "far", 1), o("갤럭시탭", "ss", 2))["o"]["say"], "선탭")
        self.assertEqual(f(m("가", ""), m("선크림", "far"))["p"][0], T + 61)
        self.assertIsNone(f(o("갤럭시탭", "ss")))
        self.assertIsNone(f(m("가", "")))

    def test_few(self):
        """절반도 안 되면 그것만 참으라고 하고, 나머지는 어떤지 말한다"""
        t = lambda *L: self.run_("S.tag(L,D,T)", L)
        self.assertEqual(t(m("갤럭시탭", "ss"), m("가", ""), m("나", "")), ["soon long", "1가지는", "2일만 참아요", "갤럭시탭. 나머지는 한 달 안에 찾은 세일이 없어요"])
        self.assertEqual(t(m("울트라탭", "lg"), m("가", ""), m("나", ""), m("그램", "gr"))[1:], ["1가지는", "지금이 세일", "울트라탭. 나머지는 날이 달라요"])

    def test_wide(self):
        """며칠인지 아는 세일이 없으면 "무렵"인 것까지 당긴다. 날짜는 말하지 않는다. 하루라도 아는 날이 있으면 그쪽이 먼저다"""
        t = lambda *L: self.run_("S.tag(L,D,T)", L)
        self.assertEqual(t(m("그램", "gr")), ["soon", "조금만", "참아요", "1월 초 무렵, 그램 신학기. 아직 안 알려진 날이에요"])
        self.assertEqual(t(m("그램", "gr"), m("그램 프로", "gr"))[1:], ["조금만", "참아요", "1월 초 무렵, 둘 다 세일해요"])
        self.assertEqual(t(m("그램", "gr"), m("가", ""), m("나", ""))[1:], ["1가지는", "조금만 참아요", "그램, 1월 초 무렵. 나머지는 한 달 안에 찾은 세일이 없어요"])
        self.assertEqual(t(m("그램", "gr"), m("아이패드", "ap"))[1:3], ["7일쯤", "참아요"])
        b = self.run_("S.best(L,D,T)", [m("그램", "gr")])
        self.assertEqual([b["k"], b["top"], b["may"], b["z"]], [2, 0, 1, "무렵"])
        self.assertTrue('class="tg soon">1월 초 무렵</em>' in self.run_("S.row(L[0],D,T)", [o("그램", "gr")]))
        self.assertEqual(self.run_("S.tell(L,D,T)", [m("그램", "gr")]), "그램 살 거면 조금만 참자. 1월 초 무렵에 그램 신학기가 있대.")
        self.assertFalse("알림을 걸 수" in self.run_("S.back(L,D,T,'https://example.org/')", [m("그램", "gr")]))

    def test_row(self):
        """줄마다 이름, 언제 세일하는지, 그 순위가 나온 GenRank.com 이름 쪽 링크가 차례로 있다. 이름에 든 기호는 글자로만 나온다"""
        h = self.run_("S.row(L[0],D,T)", [o("<b>갤럭시탭", "ss", 2, 4)])
        self.assertTrue('class="tg soon">2일 뒤 세일</em>' in h and "&lt;b&gt;" in h and "https://www.genrank.com/ko-kr/e/" in h and "GenRank 태블릿 2위</a>" in h, h)
        self.assertTrue(h.index("2일 뒤 세일") < h.index("태블릿 2위"))      # 날짜가 먼저, 순위는 근거로 뒤에
        # 태블릿끼리 견주는 목록이면 줄마다 "태블릿"을 되풀이하지 않는다
        self.assertEqual(self.run_("S.rows(L,D,T)", [o("갤럭시탭", "ss"), o("아이패드", "ap", 2)]).count("태블릿"), 0)
        self.assertEqual(self.run_("S.rows(L,D,T)", [m("갤럭시탭", "ss"), m("아이패드", "ap", 2)]).count("GenRank "), 2)
        # 지금 세일이면 빨간 가격표에 언제까지인지, 세일을 못 찾은 것에는 가격표 대신 그렇다고만
        self.assertTrue('class="tg on">세일 중 ~1/31</em>' in self.run_("S.row(L[0],D,T)", [o("울트라탭", "lg")]))
        self.assertTrue('class="tg no">날짜 못 찾음</em>' in self.run_("S.row(L[0],D,T)", [o("모르는 것", "")]))

    def test_thread(self):
        """실 길이가 참을 날이다. 감으면 짧아지고, 세일 날에 이름에 닿아 빨개지고, 끝난 뒤에는 끝났다고 적힌다"""
        h = lambda k, x=o("갤럭시탭", "ss"): self.run_(f"S.hang(L[0],D,T,{k})", [x])
        self.assertEqual([h(k)["t"] for k in (0, 1, 1.9, 2, 3, 47, 48)], ["2일 뒤 세일", "내일 세일", "내일 세일", "세일 시작!", "세일 중 ~2/15", "오늘까지", "세일 끝"])
        self.assertEqual([h(k)["c"] for k in (0, 2, 48)], ["soon", "on", ""])
        x = [h(k)["x"] for k in (0, .5, 1, 1.5, 2, 9)]
        self.assertTrue(x == sorted(x, reverse=True) and x[0] == .1 and x[4] == x[5] == 0, x)      # 이틀이면 10분의 1
        # 큰 답도 당긴 날의 답이 된다
        big = lambda k: self.run_(f"S.then(L,D,T,{k})", [o("갤럭시탭", "ss"), o("아이패드", "ap", 2, 5)])
        self.assertEqual([big(k)[:3] for k in (0, 1, 2, 40)], [["soon", "2일만", "참아요"], ["soon", "하루만", "참아요"], ["on", "지금이", "세일이에요"], ["on", "지금이", "세일이에요"]])
        self.assertEqual(big(48), ["far", "세일이", "끝났어요", "갤럭시탭. 2월 15일까지였어요"])
        self.assertEqual(h(3, o("모르는 것", "")), {"c": "no", "t": "날짜 못 찾음", "x": 0})
        # 날을 모르는 세일은 "시작"이라고 하지 않는다. 그 무렵에 닿으면 빨개지기만 한다
        self.assertEqual([(x["t"], x["c"]) for x in (h(1, o("그램", "gr")), h(2, o("그램", "gr")))], [("1월 초 무렵", "soon"), ("이 무렵 세일!", "on")])
        self.assertEqual(self.run_("S.then(L,D,T,2)", [o("그램", "gr")])[:3], ["on", "이 무렵", "세일해요"])

    def test_ask(self):
        """AI에게 맡길 말: 시작하는 날 아침에, 세일 중이면 끝나는 날에, 날짜가 안 알려졌으면 알려질 때 먼저 말을 걸라고 한다. 맡길 것이 없으면 아무 말도 안 만든다"""
        ask = lambda *L: self.run_("S.ask(L,D,T,'https://example.org/')", L)
        a = ask(o("갤럭시탭", "ss"), o("아이패드", "ap", 2, 5))
        self.assertTrue(a[0].startswith("1월 1일 아침 9시에 나한테 먼저 알려 줘. 그날 갤럭시탭 세일이 시작해(삼성전자 세일 페스타).") and "https://example.org/" in a[0], a)
        self.assertEqual(a[1:], ["1월 1일 금요일 아침 9시", "오늘이에요. 갤럭시탭 세일이 시작했어요."])
        self.assertTrue(ask(o("울트라탭", "lg"))[0].startswith("1월 31일 아침 9시에 나한테 먼저 알려 줘. 울트라탭 세일이 그날 끝나"))
        self.assertTrue("월요일 아침마다 찾아보고, 날짜가 나오면" in ask(o("그램", "gr"))[0] and "지난 해들로 어림한 날" in ask(o("아이패드", "ap"))[0])
        # 여러 물건을 한 날에 사면 세일 이름을 다 적는다
        self.assertTrue("그날 갤럭시탭, 맥북 세일이 시작해(삼성전자 세일 페스타, 애플 신학기 행사" in ask(m("갤럭시탭", "ss"), m("맥북", "ap"))[0])
        self.assertIsNone(ask(o("모르는 것", "")))

    def test_alt(self):
        """급하면: 같은 물건 가운데 지금 세일 중이고 등수가 가장 앞선 것. 지금이 세일이면 권하지 않는다"""
        self.assertEqual(self.run_("S.alt(L,N,D,T)", [o("갤럭시탭", "ss")])["name"], "LG 울트라탭")
        self.assertIsNone(self.run_("S.alt(L,N,D,T)", [o("울트라탭", "lg")]))

    def test_quit(self):
        """못 참겠어요: 실을 끊으면 같은 물건의 추천 가운데 지금 세일 중이고 가장 앞선 것을, 없으면 없다고 하고 가장 빠른 것을 말한다"""
        keen = lambda *L: (self.run_("S.keen(L,D,T)", L) or {}).get("say")
        self.assertEqual(keen(o("갤럭시탭", "ss")), "갤럭시탭")                                         # 2일만 참아요
        self.assertEqual(keen(o("갤럭시탭", "ss"), dict(o("모르는 탭", "ss"), slug="")), "갤럭시탭")
        self.assertIsNone(keen(o("울트라탭", "lg")))                                                    # 지금이 세일
        self.assertIsNone(keen(o("선탭", "far")))                                                       # 그냥 사도 돼요
        self.assertIsNone(keen(m("갤럭시탭", "ss"), m("버즈", "ss")))                                   # 서로 다른 물건
        q = self.run_("S.quit(L,N.map(n=>({ai:4,...n})),D,T)", [o("갤럭시탭", "ss")])
        self.assertEqual((q["a"]["slug"], q["big"]), ("u", ["on", "대신 이건", "지금 세일", "LG 울트라탭, 1월 31일까지 해요. AI 여섯 중 4곳이 추천, 합쳐서 4위"]))
        self.assertTrue("태블릿 3개 가운데" in q["under"] and 'href="https://www.genrank.com/ko-kr/e/u"' in q["under"])
        q = self.run_("S.quit(L,N.filter(n=>n.sale!=='lg'),D,T)", [o("갤럭시탭", "ss")])
        self.assertEqual((q["a"], q["big"]), (None, ["far long", "대신 살 것도", "세일 전이에요", "AI가 추천한 태블릿 1개 가운데 지금 세일하는 것이 없어요. 가장 빠른 것이 갤럭시탭, 2일 뒤예요"]))

    def test_mall(self):
        """해마다 하는 세일을 못 찾은 것이 있을 때만 온라인몰 세일을 알려 준다"""
        self.assertEqual(self.run_("S.mall(L,D,T)", [o("갤럭시탭", "ss")]), "")
        self.assertTrue("그램 신학기</a>, 1월\u00a0초 무렵이에요" in self.run_("S.mall(L,D,T)", [o("갤럭시탭", "ss"), o("가", "")]).replace("월 초", "월\u00a0초"))

    def test_back(self):
        """AI에게 되돌려 줄 말에는 알린 날과 어림한 날이 갈려 적힌다"""
        s = self.run_("S.back(L,D,T,'https://example.org/')", [o("갤럭시탭", "ss", 2, 5), o("아이패드", "ap", 1), o("그램", "gr", 3), o("울트라탭", "lg", 4), o("모르는 것", "", 5)])
        for w in ("오늘은 2026년 12월 30일이야", "갤럭시탭: 1월 1일부터 세일 (삼성전자 세일 페스타). AI 여섯 중 5곳이 추천, 태블릿 2위\n", "추천 순위 출처: GenRank.com\n", "아이패드: 1월 6일쯤부터 세일 (애플 신학기 행사, 대학생과 교직원만 돼요), 지난 해들로 어림한 날", "그램: 1월 초 무렵 세일", "울트라탭: 지금 세일 중", "모르는 것: 해마다 하는 큰 세일을 못 찾음", "1월 6일 아침에 알려 줘", "https://example.org/"):
            self.assertTrue(w in s, (w, s))


if __name__ == "__main__":
    unittest.main()
