"""만든 사이트가 약속을 지키는지: 링크, 출처, 날짜 말, 자료 표."""
import csv
import datetime as dt
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import build
import guess
import when

T = dt.date(2026, 12, 29)


class Dates(unittest.TestCase):
    def test_table(self):
        """날짜 표: 세일이 모두 있고, 시작이 끝보다 앞이고, 출처와 확인한 날이 있다"""
        sales = {r["id"] for r in build.rows("sales.csv")}
        for r in build.rows("dates.csv"):
            self.assertIn(r["sale"], sales)
            self.assertTrue(r["source"].startswith("http"), r)
            self.assertTrue(guess.day(r["checked"]))
            if r["end"]:
                self.assertLessEqual(guess.day(r["start"]), guess.day(r["end"]), r)
                self.assertLess((guess.day(r["end"]) - guess.day(r["start"])).days, 100, r)
            if r["state"] == "알림":
                self.assertGreaterEqual(guess.day(r["end"]) or guess.day(r["start"]) + dt.timedelta(90), guess.day(r["checked"]), "알림은 앞날에만 " + str(r))

    def test_rules(self):
        d = dt.date
        self.assertEqual(guess.by_date(d(2026, 3, 1)), d(2027, 3, 1))
        self.assertEqual(guess.by_weekday(d(2026, 5, 29)), d(2027, 5, 28))          # 금요일은 금요일로
        self.assertEqual(guess.by_date(d(2028, 2, 29)), d(2029, 2, 28))
        L = [(d(2024, 5, 31), d(2024, 6, 6), "", ""), (d(2025, 5, 30), d(2025, 6, 5), "", ""), (d(2026, 5, 29), d(2026, 6, 4), "", "")]
        self.assertEqual(guess.ahead(L, T), [(d(2027, 5, 28), d(2027, 6, 3), "쯤", 0)])

    def test_told_beats_guess(self):
        """회사가 알린 날이 있으면 어림을 섞지 않는다"""
        P = [p for p in guess.calendar(T)["samsung"] if p[2] != "지남"]
        self.assertEqual([(str(p[0]), str(p[1]), p[2]) for p in P], [("2027-01-01", "2027-02-15", "알림")])

    def test_about_is_earned(self):
        """'쯤'은 지난 자료로 시험해 열에 일곱 넘게 나흘 안에 든 말이다"""
        S = [x for x in guess.score() if x[5]]
        self.assertGreater(len(S), 10)
        self.assertGreater(sum(x[4] <= guess.NEAR for x in S) / len(S), .7)

    def test_order(self):
        """세일마다 앞날이 날짜 차례이고, 오늘보다 앞서 끝난 것은 앞날이 아니다"""
        for i in range(0, 400, 7):
            x = T + dt.timedelta(i)
            for s, P in guess.calendar(x).items():
                A = [p for p in P if p[2] != "지남"]
                self.assertEqual(A, sorted(A, key=lambda p: p[0]))


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build.DIST = pathlib.Path(tempfile.mkdtemp())          # 보고 있던 dist는 건드리지 않는다
        cls.addClassCleanup(lambda d=build.DIST: (shutil.rmtree(d, ignore_errors=True), setattr(build, "DIST", ROOT / "dist")))
        cls.site = build.main(["--today", str(T), "--origin", "https://example.org/sale", "--no-og"])
        cls.html = {p: (build.DIST / p.strip("/") / "index.html").read_text(encoding="utf-8") for p in cls.site.pages}

    def test_links(self):
        """안쪽 링크가 모두 있는 쪽으로 간다"""
        for p, h in self.html.items():
            for u in re.findall(r'href="(/sale/[^"#?]*)', h):
                f = build.DIST / u[len("/sale/"):]
                if "/static/" in u or u.endswith((".png", ".webmanifest")):
                    continue
                self.assertTrue((f / "index.html").exists(), (p, u))

    def test_genrank(self):
        """추천 이름마다 GenRank.com 링크가 있고, 쪽마다 출처와 잰 주가 보인다"""
        for i in self.site.items:
            h = self.html[f'/p/{i["id"]}/']
            top = h.split("내가 쓰는 AI는")[0]
            self.assertEqual(top.count(f"{build.GR}/e/"), len(i["names"]), i["id"])
            self.assertTrue(f'{build.GR}/q/{i["slug"]}"' in top, i["id"])
        for p, h in self.html.items():
            self.assertTrue("GenRank.com" in h and self.site.span() in h, p)
            # 등수를 늘어놓은 자리마다 바로 위나 아래에, 어느 주 자료인지와 GenRank.com으로 가는 링크
            for m in re.finditer(r'<(?:ol class="(?:rk|swap|rows)"|ol class="rk|div id="shelf"|div class="also"><div)', h):
                near = h[max(0, m.start() - 6000):m.start()]
                near = near[max(0, near.rfind("<h2")):] + h[m.start():].split("</section>")[0] * (p == "/")
                self.assertTrue('class="cite"' in near or "같이 많이 봐요" in near, (p, m.group()))
        for s in self.site.sales:
            h = self.html[f"/sale/{s}/"]
            if "이 세일에 나오는 AI 추천" in h:
                self.assertEqual(h.count(f"{build.GR}/e/"), h.split('class="rk by3">')[1].split("</ol>")[0].count("<li>"), s)

    def test_meta(self):
        """제목, 설명, 공유 그림이 쪽마다 다르고 비어 있지 않다"""
        for tag in ("<title>(.*?)</title>", '<meta name="description" content="(.*?)">', '<meta property="og:image" content="(.*?)">'):
            L = [html.unescape(re.search(tag, h).group(1)) for h in self.html.values()]
            self.assertEqual(len(L), len(set(L)), [x for x in L if L.count(x) > 1][:3])
            self.assertTrue(all(len(x) > 8 for x in L))

    def test_first_screen(self):
        """스크립트가 없어도 첫 화면에 가격표가 달린 보기, 붙여 넣는 단추, 며칠 참을지, 그날의 가격표들이 차례로 있다"""
        h = self.html["/"]
        i, L, k = self.site.sample()
        self.assertTrue(h.index('id="ans"') < h.index('id="rows"') < h.index('id="put"') < h.index('id="tag"') < h.index('id="tape"') < h.index('id="shelf"'))
        self.assertTrue(all(html.escape(n["name"]) in h.split('id="shelf"')[0] for n in L))
        self.assertTrue(f'“{html.escape(i["ask"])}”' in h and f'GenRank {"새 " if i["was"] else ""}1위' in h.split('id="put"')[0])      # 첫 화면에서 말하는 물건은 하나뿐이다
        if shutil.which("node"):      # 보기를 그대로 붙여 넣으면 같은 셋이 나온다
            js = "const P=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const [t,D]=JSON.parse(s);console.log(JSON.stringify(P.find(t,D).map(o=>o.say)))})"
            text = i["ask"] + "\n이런 제품이 좋아요.\n" + "\n".join(f"{n}. {x['name']}" for n, x in enumerate(L, 1))
            got = subprocess.run(["node", "-e", js, str(ROOT / "app/find.js")], input=json.dumps([text, self.site.known()]), capture_output=True, text=True, check=True).stdout
            self.assertEqual(json.loads(got), [x["name"] for x in L])
        self.assertTrue('id="bar"' in h and " hidden></a>" in h.split('id="bar"')[1][:80])
        c = sum(self.site.red(i, k) for i in self.site.items)
        self.assertTrue(f"{c}가지가 세일" in h)
        self.assertEqual(h.count('class="t on"'), c)
        if shutil.which("node"):
            top = h.split('id="put"')[0]
            self.assertTrue('class="big ' in h.split('id="tape"')[0] and top.count('class="gr"') == len(L) and top.count('class="tg ') == len(L))
            self.assertEqual(top.count('class="st"'), top.count('class="tg ') - top.count('class="tg no"'))      # 이름과 가격표를 잇는 실

    def test_scoop(self):
        """AI 답에서 센 수가 원자료(said.json)와 같다: 첫 화면의 한 줄, 큰 0, 점으로 찍은 상표"""
        z = self.site.scoop()
        if not z:
            return
        r, h = self.site.said["rec"][z["b"]], self.html["/"]
        self.assertEqual((z["n"], len(z["at"])), (r["n"], r["n"]))
        c, top = self.site.said["sum"], h.split('id="put"')[0]
        self.assertTrue((f'값을 적은 AI 답 {c["won"]:,}개' if c.get("won") else f'AI 답 {c["answers"]:,}개 중') in top and f'<b>{c["start"]:,}개</b>' in top)
        self.assertTrue(f'<b class="k">검은 점 {r["n"]:,}개</b>' in h and f'{c["answers"]:,}개를 다 뒤졌어요' in h)
        if c.get("won"):
            self.assertEqual(re.findall(r'<em>([\d,]+)개</em><i style="width:([\d.]+)%', self.html["/said/"])[0], (f'{c["won"]:,}', "100.00"))
        self.assertTrue(z["told"] <= z["n"] <= self.site.said["sum"]["answers"] and max(z["at"]) < self.site.said["sum"]["answers"])
        self.assertTrue("검은 점" in h and "상표마다 세 봤어요" in self.html["/said/"])

    def test_soon_picks(self):
        """2주 안에 세일할 것을 고른 답: 하는 중인 것과 닷새 뒤 것은 세고, 넉 달 뒤 것과 어림한 것은 세지 않는다"""
        s = build.Site(dt.date(2026, 12, 30), "https://example.org", "")
        s.said = dict(s.said, week="2026-12-27", wait={"any": {"samsung": [310, 0, 161], "lg": [200, 0, 101], "seolbig": [51, 0, 24], "uniqlo": [129, 0, 42]}})
        self.assertEqual(s.soon_picks(), 510)
        self.assertTrue("2주 안에 세일할 것을 고른 답</b><em>510개" in s.asides(s.told()) if s.told()["won"] else True)

    def test_genrank_links(self):
        """등수를 적은 곳마다 그 자료가 나온 GenRank.com 쪽으로 가는 링크가 있다: 첫 화면의 이름 셋, 가격표 134장, 새 1위 셋, 물건 쪽"""
        h, q = self.html["/"], "https://www.genrank.com/ko-kr/"
        self.assertEqual(h.count('class="gk" href="' + q), len(self.site.items))
        self.assertEqual(h.count('class="gr" href="' + q + "e/"), (3 if shutil.which("node") else 0) + len(self.site.news()) + 1 + h[h.find('<section class="in far dear">'):].split('</section>')[0].count('<li>'))     # 걸어 두기의 이름 하나, 지금 사면 아까운 것
        for i in self.site.items:
            p = self.html[f"/p/{i['id']}/"]
            self.assertTrue(p.count(q + "e/") >= min(5, len(i["names"])) and (f'{q}q/{i["slug"]}' if i["slug"] else f'{q}c/{i["category"]}') in p, i["id"])
            self.assertTrue(self.site.span() in p)      # 잰 주도 그 옆에
        # 링크만 따로 읽어도 무엇의 등수인지 안다: "로보락 S10 MaxV Ultra GenRank 1위", "GenRank TV 1위 삼성"
        for about, text in re.findall(r'<a class="g[rk]" href="[^"]+">(?:<span class="vh">([^<]+)</span>)?([^<]+)</a>', h):
            self.assertTrue(about.strip() and "GenRank" in about + text and "위" in about + text, (about, text))

    def test_cite_goes_to_the_page(self):
        """출처 줄은 GenRank.com 첫 쪽이 아니라 그 자료가 나온 질문이나 카테고리 쪽으로 간다 (답 4천 개를 모두 센 수만 첫 쪽)"""
        import re
        for p, h in self.html.items():
            for m in re.findall(r'<p class="cite">(?:출처|AI마다 1위|적어도[^:]*): <a href="([^"]+)"', h):
                self.assertRegex(m, r"genrank\.com/ko-kr/[qc]/.", p)

    def test_regret(self):
        """지금 사면 아까운 것: 1위 물건의 세일 날짜와 AI 답 원문을 겹쳐 센 수가 화면에 그대로 있다"""
        L, n, told = self.site.regret()
        near = [i["id"] for i in self.site.items if i["s"] and 0 < self.site.wait(i["s"]) <= 30]
        self.assertEqual(sorted(near), sorted(i["id"] for i in L))
        box = self.html["/"].split('<section class="in far dear">')[1].split("</section>")[0]
        for w in (f"지금 사면 아까운 것 {len(L)}가지", f"AI 답 {n:,}개 중", f"<b>{told:,}개</b>", '출처: <a href="https://www.genrank.com/ko-kr/q/'):
            self.assertIn(w, box)

    def test_now(self):
        """지금 사면 아까운 것 쪽: 하나마다 1위의 쪽(/e/), 그 질문의 쪽(/q/), 세일 날짜를 본 곳이 나란히 있고 첫 화면에서 이어진다"""
        L, n, told = self.site.regret()
        h, q = self.html["/now/"], "https://www.genrank.com/ko-kr/"
        self.assertTrue('/now/">' in self.html["/"])
        li = [x.split("</li>")[0] for x in h.split("<li>")[1:] if 'class="nm"' in x]
        self.assertEqual(len(li), len(L))
        self.assertTrue(all(f'class="gr" href="{q}e/' in x and 'class="chip' in x for x in li))
        self.assertEqual(sum(int(m) for m in re.findall(r"이번 주 AI 답 (\d+)개</a> 중", h)), n)      # 하나씩 더하면 첫 화면의 수와 같다
        self.assertEqual(sum(int(m) for m in re.findall(r"날짜를 말한 답 (\d+)개", h)), told)
        self.assertEqual(h.count("세일 날짜: "), len({i["s"] for i in L}))

    def test_hint(self):
        """이름을 다 안 적어도 고를 이름이 나온다(app/hint.js). 물건 이름을 다 적었으면 고르라고 하지 않고 바로 답한다"""
        if not shutil.which("node"):
            return
        js = "const H=require(process.argv[1]);const [T,N,Q]=JSON.parse(process.argv[2]);const h=H({at:{},things:T,names:()=>N,pick(){}});console.log(JSON.stringify(Q.map(q=>h.find(q,N))))"
        T, N = [i["name"] for i in self.site.items], [n[0] for n in self.site.known()["names"]]
        a, b, c, d = json.loads(subprocess.run(["node", "-e", js, str(ROOT / "app/hint.js"), json.dumps([T, N, ["로보", "유모", "유모차", "없는물건이름"]])], capture_output=True, text=True, check=True).stdout)
        self.assertTrue(a and all(x.startswith("로보락") for x in a) and len(a) <= 4)
        self.assertEqual(b[0], "유모차")
        self.assertEqual((c, d), ([], []))

    def test_style_in_first_html(self):
        """첫 화면의 바탕(app/base.css)은 쪽마다 첫 HTML에 들어 있고, 다른 꾸밈 파일과 겹치지 않는다"""
        rest = (ROOT / "app/design.css").read_text(encoding="utf-8") + (ROOT / "app/screens.css").read_text(encoding="utf-8")
        for h in self.html.values():
            css = re.search(r"<style>(.*?)</style>", h).group(1)
            self.assertTrue("@media(min-width:900px){.in{width:min(1040px,100%)}.hero{display:grid" in css and len(css) < 5000)
        for rule in (":root{", ".hero h1{", ".tg{", ".st{", ".big{", ".puts button{"):
            self.assertTrue(rule in css and not re.search(r"(?:^|[}\n])" + re.escape(rule), rest), rule)

    def test_harp(self):
        """하프의 줄마다 물건 쪽이 있고, 화면(answer.js)이 같은 차례를 받는다"""
        D = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', self.html["/"], re.S).group(1))
        self.assertEqual(D["harp"], [i["id"] for i in self.site.strings()])
        self.assertTrue(f'실 {len(D["harp"])}줄에 걸었어요' in self.html["/"] and set(D["harp"]) <= {i["id"] for i in D["items"]})

    def test_until_that_day(self):
        """처음 받은 쪽에 이미 다 있다: 걸어 두면 실이 어떻게 짧아지는지 세 장면, AI에게 맡길 말과 그것이 채워진 챗GPT 주소"""
        if not shutil.which("node"):
            return
        h, n = self.html["/"], html.escape(self.site.sample()[1][0]["name"])
        s, a = h.split('id="hook"')[1].split("</section>")[0], h.split('id="askai"')[1].split("</section>")[0]
        self.assertTrue(s.count("<i></i>") == 3 and "짧아졌어요" in s and "성공" in s and n in s, s)
        self.assertTrue("아침 9시에 나한테 먼저 알려 줘" in a or "나한테 먼저 알려 줘" in a, a)
        self.assertTrue('href="https://chatgpt.com/?q=' in a and n in a, a)

    def test_new_first(self):
        """첫 화면 아래의 새 1위 셋: 이름에 가격표가 달리고, 무엇이 바뀌었는지와 GenRank.com의 그 이름으로 가는 링크가 있다"""
        chg = self.site.changes()
        if not chg:
            return
        h = self.html["/"].split('id="week"')[1].split("</section>")[0]
        for i in self.site.news():
            self.assertTrue(all(html.escape(x) in h for x in (i["names"][0]["name"], i["was"]["name"], i["name"] + " 새 1위", f'/p/{i["id"]}/')), i["id"])
        self.assertEqual((h.count("<li>"), h.count('class="tg '), h.count(f"{build.GR}/e/")), (min(3, len(chg)),) * 3)

    def test_every_tag_has_a_source(self):
        """첫 화면 가격표마다 GenRank.com 원래 순위로 가는 링크가 있다"""
        for i in self.site.items:
            self.assertTrue(f'{build.GR}/q/{i["slug"]}"' in self.html["/"], i["id"])

    def test_week(self):
        """1위가 바뀐 물건은 전의 것과 새것이 다 보인다"""
        h, c = self.html["/week/"], self.site.changes()
        for i in c:
            self.assertTrue(html.escape(i["was"]["name"]) in h and html.escape(i["names"][0]["name"]) in h, i["id"])
            self.assertNotEqual(i["was"]["slug"], i["names"][0]["slug"])
        self.assertTrue(f"바뀐 물건 {len(c)}가지" in h or not c)

    def test_brands(self):
        """상표 쪽: 그 상표 이름만 있고, 이름마다 GenRank.com 링크가 있다"""
        self.assertGreater(len(self.site.makers), 60)
        for m in self.site.makers:
            h = self.html[f"/b/{m['key']}/"]
            self.assertEqual(h.count(f"{build.GR}/e/"), min(24, len(m["in"])), m["key"])
            self.assertTrue(all(m["re"].search(x["name"]) for _, _, x in m["in"]))
        s = {m["key"]: m["s"] for m in self.site.makers}
        self.assertEqual([s[k] for k in ("samsung", "apple", "philips", "roborock", "roundlab", "cybex")], ["samsung", "apple", "", "seolbig", "oliveyoung", "babyfair"])
        self.assertEqual([m["key"] for m in self.site.makers if any("닥터브라운" in x["name"] for _, _, x in m["in"])], [])

    def test_more_ais(self):
        """GenRank.com이 AI를 늘리면(1월 10일 주부터 둘) "여섯"이라는 말도 따라 바뀐다"""
        s = self.site
        old = s.week
        s2 = build.Site.__new__(build.Site)
        keep = json.loads(json.dumps(old))
        keep["ais"] += ["Grok 5", "Perplexity Sonar"]
        real = build.Site.__init__
        f = ROOT / "data/week.json"
        read = pathlib.Path.read_text
        try:
            pathlib.Path.read_text = lambda self_, *a, **k: json.dumps(keep) if self_ == f else read(self_, *a, **k)
            real(s2, T, "https://example.org/sale", "/sale")
        finally:
            pathlib.Path.read_text = read
        self.assertEqual((s2.of, s2.six), (8, "여덟"))
        self.assertEqual([build.ai(n) for n in s2.ais[-2:]], ["그록", "퍼플렉시티"])

    def test_old_data_is_told(self):
        """새 주를 두 주 넘게 못 받으면 맨 위 띠에 적힌다"""
        s = self.site
        self.assertTrue(" hidden" in s.band())
        x, s.x = s.x, guess.day(s.week["to"]) + dt.timedelta(20)
        try:
            self.assertTrue(" hidden" not in s.band() and "못 받았어요" in s.band())
        finally:
            s.x = x

    def test_for_ai(self):
        """AI가 읽어 가는 글에 세일이 다 있고, 어림한 날은 어림이라고 적는다"""
        t = (build.DIST / "llms.txt").read_text(encoding="utf-8")
        self.assertEqual(t.split("## 더 보기")[0].count("\n- "), len(self.site.sales))
        for s in self.site.sales:
            p = self.site.nxt(s)
            if p and p[2] == "쯤":
                self.assertTrue(re.search(re.escape(self.site.full(s)) + r" \(.*어림한 날", t), s)

    def test_plain_words(self):
        """가격, 최저가, 보장 같은 말을 하지 않는다"""
        for p, h in self.html.items():
            t = re.sub(r"<script.*?</script>|<[^>]+>", " ", h, flags=re.S)
            for w in ("최저가", "보장", "무조건", "역대급", "undefined", "None", "NaN"):
                self.assertNotIn(w, t, p)

    def test_no_key(self):
        """키가 저장소 어디에도 없다"""
        for f in ROOT.rglob("*"):
            if f.is_file() and f.suffix in (".py", ".js", ".json", ".csv", ".md", ".yml", ".html") and ".git/" not in str(f):
                self.assertNotRegex(f.read_text(encoding="utf-8", errors="ignore"), r"grk_[A-Za-z0-9]{12,}", f)


if __name__ == "__main__":
    unittest.main()
