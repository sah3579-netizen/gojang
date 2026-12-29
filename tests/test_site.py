"""python3 -m unittest discover -s tests"""
import datetime as dt
import html
import json
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

DIST = ROOT / "dist"
SAMPLE = not (ROOT / "data/incidents.json").exists()
FILES = ("week.sample.json", "incidents.sample.json") if SAMPLE else ("week.json", "incidents.json")


def rec(*spans, since="2026-11-01T00:00Z", read="2026-12-29T02:30Z"):
    return {"since": since, "read": read, "ok": True, "how": "", "from": "", "items": [[str(i), a, b, "t", ""] for i, (a, b) in enumerate(spans)]}


class Hours(unittest.TestCase):
    """점 하나는 한국 시각의 한 시간. 창은 11월 29일 0시부터 12월 29일 0시까지."""
    w = build.Window("2026-12-29 11:30")

    def hours(self, *spans, **k):
        return build.read_record(rec(*spans, **k), self.w)

    def test_window(self):
        self.assertEqual((self.w.days[0], self.w.days[-1]), (dt.date(2026, 11, 29), dt.date(2026, 12, 28)))
        self.assertEqual(self.w.label, "11월 29일~12월 28일")

    def test_one_minute_lights_one_dot(self):
        self.assertEqual(self.hours(("2026-12-01T03:10Z", "2026-12-01T03:11Z"))["hours"], 1)
        self.assertEqual(self.hours(("2026-12-01T03:59Z", "2026-12-01T04:01Z"))["hours"], 2)

    def test_overlap_counts_once(self):
        r = self.hours(("2026-12-01T03:00Z", "2026-12-01T06:00Z"), ("2026-12-01T05:00Z", "2026-12-01T07:00Z"))
        self.assertEqual(r["hours"], 4)

    def test_edges_are_cut(self):
        r = self.hours(("2026-11-20T00:00Z", "2026-11-28T17:00Z"), ("2026-12-28T13:00Z", None))
        self.assertEqual(sorted(r["cells"]), [0, 1, 718, 719])

    def test_workday(self):
        # 월요일 낮 10시(한국)는 일하는 시간, 토요일과 성탄절 낮은 아니다
        self.assertEqual(self.hours(("2026-12-07T01:00Z", "2026-12-07T02:00Z"))["work"], 1)
        self.assertEqual(self.hours(("2026-12-05T01:00Z", "2026-12-05T02:00Z"), ("2026-12-25T01:00Z", "2026-12-25T02:00Z"))["work"], 0)

    def test_too_little_known_is_not_counted(self):
        self.assertIsNone(self.hours(since="2026-12-20T00:00Z"))
        self.assertFalse(self.hours(since="2026-12-10T00:00Z")["full"])
        self.assertTrue(self.hours(since="2026-12-01T00:00Z")["full"])
        self.assertIsNone(build.read_record({"since": None, "items": []}, self.w))
        self.assertIsNone(self.hours(read="2026-12-20T00:00Z"))

    def test_open_incident_ends_where_reading_ended(self):
        self.assertEqual(self.hours(("2026-12-27T03:00Z", None), read="2026-12-27T06:00Z")["hours"], 3)

    def test_the_30_days_before(self):
        r = self.hours(("2026-11-10T00:00Z", "2026-11-10T05:00Z"), ("2026-11-28T14:00Z", "2026-11-28T16:00Z"), since="2026-10-01T00:00Z")
        self.assertEqual((r["hours"], r["before"]), (1, 6))
        self.assertIsNone(self.hours(since="2026-11-20T00:00Z")["before"])

    def test_without_the_longest(self):
        r = self.hours(("2026-12-01T00:00Z", "2026-12-04T00:00Z"), ("2026-12-03T23:00Z", "2026-12-04T02:00Z"))
        self.assertEqual((r["hours"], r["top"], r["rest"]), (74, 72, 3))

    def test_kind(self):
        for t, k in (("Users unable to log in", "로그인"), ("Elevated errors on Claude Opus", "AI 답변"), ("Zoom Phone call quality", "통화와 회의"), ("Some plugin API calls are failing", "개발자 기능"), ("Kling video generations failing", "그림과 영상 만들기"),
                     ("Slower response in some helpdesks", "느려짐"), ("Email notifications delayed", "메일과 알림"), ("Something odd", "그 밖")):
            self.assertEqual(build.kind(t), k, t)


class Merge(unittest.TestCase):
    w = build.Window("2026-12-29 11:30")

    def make(self, names, records):
        week = {"categories": {"a": {"questions": [{"slug": "q", "text": "t", "answers": 24, "names": [{"slug": s, "name": n, "n": k} for s, n, k in names]}]}}}
        services = [{"id": i, "name": i, "en": i, "match": m, "record": r} for i, m, r in (("one", "One|One Pro", "r1"), ("two", "Two (둘)", "r2"), ("none", "None", ""))]
        return build.merge([{"key": "a", "name": "품목", "genrank": ["x"], "questions": ["q"]}], week, services, [{"id": "r1"}, {"id": "r2"}], {"records": records}, self.w)[0]

    def test_no_record_is_never_zero_hours(self):
        c = self.make([("n", "None", 9), ("t", "Two (둘)", 3)], {"r2": rec()})
        self.assertIsNone(c["rows"][0]["s"]["rec"])
        self.assertIn("아직 못 붙였어요", build.facts(c)[0]["t"])

    def test_same_answer_not_counted_twice(self):
        # 한 답이 'One'과 'One Pro'를 함께 불러도 한 번으로 친다
        c = self.make([("o", "One", 9), ("p", "One Pro", 4)], {"r1": rec()})
        self.assertEqual(c["rows"][0]["n"], 9)

    def test_other_products_of_the_same_company_are_left_out(self):
        week = {"categories": {"a": {"questions": [{"slug": "q", "text": "t", "answers": 24, "names": [{"slug": "c", "name": "Chat", "n": 9}, {"slug": "k", "name": "Kode", "n": 8}]}]}}}
        base = {"en": "", "record": "r"}
        services = [{"id": "chat", "name": "챗", "match": "Chat", "own": "Chat", "other": "Kode|API", **base}, {"id": "kode", "name": "코드", "match": "Kode", "own": "Kode", "other": "Chat|API", **base}]
        items = [["1", "2026-12-01T00:00Z", "2026-12-01T03:00Z", "Errors in Chat", ""], ["2", "2026-12-02T00:00Z", "2026-12-02T05:00Z", "Kode is slow", ""], ["3", "2026-12-03T00:00Z", "2026-12-03T01:00Z", "Errors in Kode and Chat", ""],
                 ["4", "2026-12-04T00:00Z", "2026-12-04T02:00Z", "Elevated errors", ""], ["5", "2026-12-05T00:00Z", "2026-12-05T09:00Z", "API usage page", ""], ["6", "2026-12-06T00:00Z", "2026-12-08T00:00Z", "PHP security release", ""]]
        c = build.merge([{"key": "a", "name": "품목", "genrank": ["x"], "questions": ["q"]}], week, services, [{"id": "r"}], {"records": {"r": {**rec(), "items": items}}}, self.w)[0]
        self.assertEqual({r["s"]["id"]: r["s"]["rec"]["hours"] for r in c["rows"]}, {"chat": 3 + 1 + 2, "kode": 5 + 1 + 2})

    def test_empty_category(self):
        c = self.make([], {})
        self.assertEqual((c["rows"], build.facts(c)), ([], []))


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, "build.py", "--origin", "https://example.org/gojang", "--week", FILES[0], "--incidents", FILES[1]], cwd=ROOT, check=True, capture_output=True)
        cls.html = {f: f.read_text(encoding="utf-8") for f in DIST.rglob("*.html")}

    def test_each_page_has_own_words(self):
        titles = []
        for f, t in self.html.items():
            if f.name == "404.html":
                continue
            titles.append(re.search(r"<title>(.*?)</title>", t).group(1))
            self.assertRegex(t, r'<meta name="description" content=".{20,}?"')
            og = re.search(r'og:image" content="https://example\.org/gojang/(.*?)"', t).group(1)
            self.assertTrue((DIST / og).exists(), og)
        self.assertEqual(len(titles), len(set(titles)))

    def test_links_inside(self):
        for f, t in self.html.items():
            for h in re.findall(r'href="/gojang(/[^"#?]*)"', t):
                g = DIST / h.strip("/")
                self.assertTrue(g.is_file() or (g / "index.html").is_file(), (f.name, h))

    def test_source_and_period_on_every_page(self):
        for f, t in self.html.items():
            self.assertRegex(t, r'출처: <a href="https://www\.genrank\.com/ko-kr"[^>]*>GenRank\.com</a>')
            self.assertIn("네 주", t)

    def test_dots_match_the_written_number(self):
        """처음 받은 글에 켜져 있는 점, 화면이 켜는 점, 글로 적은 시간이 모두 같다."""
        seen = 0
        for f, t in self.html.items():
            if f.parent.parent.name != "s":
                continue
            d = json.loads(re.search(r'id="d">(.*?)</script>', t, re.S).group(1))
            (r,) = d["recs"].values()
            on = {h for i in r["h"] for h in range(i[0], i[1])}
            self.assertEqual(len(on), int(re.search(r'<span id="n">(\d+)</span>', t).group(1)), f)
            self.assertEqual(len(on), re.search(r'id="lit" d="([^"]*)"', t).group(1).count("h0"), f)
            self.assertTrue(all(0 <= h < 720 for h in on))
            seen += 1
        self.assertGreater(seen, 20)

    def test_band_drops_out_for_exactly_the_written_hours(self):
        """밴드의 빈칸, 소리를 끄는 시간, 글로 적은 시간이 모두 같다."""
        for t in (t for t in self.html.values() if 'id="band"' in t):
            d = json.loads(re.search(r'id="d">(.*?)</script>', t, re.S).group(1))
            on, rows = set(), re.findall(r'<li class="seat[^"]*".*?</li>', t, re.S)
            self.assertEqual(len(rows), len(d["band"]["seats"]))
            for s, li in zip(d["band"]["seats"], rows):
                h = {x for a, b, *_ in d["recs"][d["cats"][s["c"]]["items"][s["pick"]]["r"]]["h"] for x in range(a, b)}
                self.assertEqual(len(h), int(re.search(r'class="h" href="[^"]+"><b>(\d+)</b>', li).group(1)))
                drawn = {x for a, w in re.findall(r"M(\d+) 0h(\d+)v40", li.split('class="real"')[1].split("</svg>")[0]) for x in range(int(a), int(a) + int(w))}
                self.assertTrue(h <= drawn and len(drawn - h) <= len(d["recs"]) * 40)
                on |= h
            if on:
                self.assertEqual(len(on), int(re.search(r"720시간 가운데 <b>(\d+)시간", t).group(1)))

    def test_words_come_before_drawings(self):
        """첫 글의 앞 5,000자 안에 제목, AI 답의 0개, 바꾸기 단추, 자료 옆 GenRank.com 링크가 있다. 악보와 악기 그림은 뒤에 온다."""
        t = (DIST / "index.html").read_text(encoding="utf-8")
        front = t[:5000]
        for w in ("<h1>", 'class="zero"', 'id="bp"', 'id="one"', "네 주"):
            self.assertIn(w, front)
        self.assertGreaterEqual(len(re.findall(r'href="https://www\.genrank\.com/ko-kr/e/[^"]+"', front)), 3)
        for f, t in self.html.items():
            self.assertLess(t.index("<h1"), 2600, f)
            self.assertNotIn("<symbol", t[:t.index("</main>")], f)

    def test_there_is_a_calmer_seat_to_slap_to(self):
        """고장 난 자리를 탁 치면 옮겨 갈 곳: 같은 품목에서 AI 답에 나온 곳이고, 30일 치 기록이 있고, 고장 시간이 더 짧다."""
        d = json.loads(re.search(r'id="d">(.*?)</script>', (DIST / "index.html").read_text(encoding="utf-8"), re.S).group(1))
        size = lambda x: len({h for a, b, *_ in d["recs"][x["r"]]["h"] for h in range(a, b)})
        whole = lambda x: d["recs"][x["r"]]["z"] - d["recs"][x["r"]]["k"] >= 624
        broken = [c for c in d["cats"] if size(c["items"][0])]
        calmer = [c for c in broken if any(whole(x) and x["n"] > 0 and x["j"] == c["items"][0]["j"] and size(x) < size(c["items"][0]) for x in c["items"][1:])]
        self.assertGreaterEqual(len(calmer), 3)

    def test_a_stand_in_does_the_same_job(self):
        """대신 쓸 곳은 같은 일을 하는 곳이다: 재피어(자동화) 자리에 글라이드(앱 만들기)를 권하지 않는다."""
        cats = {c["key"]: c for c in json.loads((ROOT / "data/categories.json").read_text(encoding="utf-8"))}
        mixed = {k: c["jobs"] for k, c in cats.items() if "jobs" in c}
        d = json.loads(re.search(r'id="d">(.*?)</script>', (DIST / "index.html").read_text(encoding="utf-8"), re.S).group(1))
        for c in d["cats"]:
            key = c["url"].strip("/").split("/")[-1]
            for x in c["items"]:
                self.assertEqual(x["j"], mixed.get(key, {}).get(x["id"], ""))
                self.assertTrue(key not in mixed or x["j"], (key, x["id"], "무슨 일을 하는 곳인지 안 적혀 있음"))

    def test_row_height_is_the_same_rule_on_both_sides(self):
        """고장이 길수록 줄이 굵다. 미리 만든 글과 화면이 같은 셈을 쓴다."""
        import band
        js = (ROOT / "static/band.js").read_text(encoding="utf-8")
        a, top, k = re.search(r"Math\.round\((\d+) \+ Math\.min\((\d+), ([\d.]+) \* Math\.sqrt\(h\)\)\)", js).groups()
        for h in (0, 1, 2, 8, 39, 96, 300):
            self.assertEqual(band.tall(h), int(int(a) + min(int(top), float(k) * h ** .5) + .5))
        self.assertLess(band.tall(0), band.tall(96))

    def test_home_screen_icon(self):
        m = json.loads((DIST / "manifest.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual(m["start_url"], "/gojang/now/")
        for i in m["icons"]:
            self.assertTrue((DIST / i["src"].removeprefix("/gojang/")).exists())

    def test_one_swap_is_the_best_single_swap(self):
        """'하나만 바꾸면'의 시간이, 열 자리에서 한 자리만 바꾸는 모든 경우 가운데 가장 짧다."""
        t = (DIST / "index.html").read_text(encoding="utf-8")
        a, b, n, m = re.search(r'id="one">(.+?)만 (.+?)(?:으로|로) 바꾸면 <i>(\d+)→(\d+)시간', t).groups()
        d = json.loads(re.search(r'id="d">(.*?)</script>', t, re.S).group(1))
        on = lambda x: {h for i in d["recs"][x["r"]]["h"] for h in range(i[0], i[1])}
        whole = lambda x: d["recs"][x["r"]]["z"] - d["recs"][x["r"]]["k"] >= 624
        seats = [[x for x in c["items"] if x["j"] == c["items"][0]["j"]] for c in d["cats"]]        # 같은 일을 하는 곳끼리만
        every = {(s[0]["name"], x["name"]): len(set().union(on(x), *[on(o[0]) for j, o in enumerate(seats) if j != i])) for i, s in enumerate(seats) for x in s[1:] if whole(x)}
        self.assertEqual(every[a, b], int(m))
        self.assertEqual(min(every.values()), int(m))
        self.assertLess(int(m), int(n))

    def test_where_to_ask_now(self):
        """지금 괜찮은지 물을 길이 서비스마다 있거나, 없으면 직접 열어 볼 링크가 있다."""
        for f, t in self.html.items():
            if 'id="d">' in t:
                d = json.loads(re.search(r'id="d">(.*?)</script>', t, re.S).group(1))
                for r in (d.get("recs") or d["items"]).values():
                    if "l" in r:
                        self.assertRegex(r["l"], r"^(page|slack|better|google:.+)?$", f)
                        self.assertTrue(r["url"].startswith("https://"), f)
            if f.parent.parent.name == "s":
                self.assertRegex(t, r'id="still" role="status">[^<]*<a href="https://', f)

    def test_share_written_once_is_the_same_everywhere(self):
        """악보 줄의 비율이 화면에 넘긴 자료로 셈한 것과 같다(반은 올린다)."""
        for f, t in self.html.items():
            if 'id="band"' not in t:
                continue
            d = json.loads(re.search(r'id="d">(.*?)</script>', t, re.S).group(1))
            for s, li in zip(d["band"]["seats"], re.findall(r'<li class="seat[^"]*".*?</li>', t, re.S)):
                c = d["cats"][s["c"]]
                self.assertIn(f'>{int(c["items"][s["pick"]]["n"] / c["total"] * 100 + .5)}%</a>', li, f)

    def test_now_page_has_every_recorded_service_and_a_way_on(self):
        """지금 고장 난 곳: 기록이 있는 서비스가 모두 있고, 저마다 상태 페이지 링크와 대신 쓸 곳을 고를 품목이 있다."""
        t = (DIST / "now/index.html").read_text(encoding="utf-8")
        d = json.loads(re.search(r'id="d">(.*?)</script>', t, re.S).group(1))
        self.assertEqual(set(d["items"]), {f.parent.name for f in self.html if f.parent.parent.name == "s"})
        self.assertEqual(set(re.findall(r'id="lamp-([^"]+)"', t)), set(d["items"]))
        self.assertTrue(all(any(i == j for c in d["cats"] for j, *_ in c["ids"]) for i in d["items"]))

    def test_official_price_link(self):
        """서비스 쪽마다 그 회사의 공식 요금 쪽으로 가는 길이 있다."""
        for f, t in self.html.items():
            if f.parent.parent.name == "s":
                self.assertRegex(t, r'<a href="https://[^"]+" rel="noopener">[^<]+ 요금 보러 가기', f)

    def test_calmer_choice_is_really_calmer(self):
        t = (DIST / "index.html").read_text(encoding="utf-8")
        n, m = map(int, re.search(r'id="least">.*?<i>(\d+)→(\d+)시간', t).groups())
        d = json.loads(re.search(r'id="d">(.*?)</script>', t, re.S).group(1))
        size = lambda x: len({h for a, b, *_ in d["recs"][x["r"]]["h"] for h in range(a, b)})
        whole = lambda x: d["recs"][x["r"]]["z"] - d["recs"][x["r"]]["k"] >= 624
        pick = [min([x for x in c["items"] if whole(x) and x["j"] == c["items"][0]["j"]] or c["items"][:1], key=size) for c in d["cats"]]
        self.assertEqual(len({h for x in pick for a, b, *_ in d["recs"][x["r"]]["h"] for h in range(a, b)}), m)
        self.assertLess(m, n)

    def test_song(self):
        notes = json.loads((ROOT / "data/score.json").read_text(encoding="utf-8"))
        self.assertEqual(len(notes), 10)
        self.assertTrue(all(0 <= t < 30 and 0 <= y <= 1 and 0 < d < 5 for x in notes for t, y, d in x["notes"]))
        self.assertTrue(all((DIST / f"static/band/{i}.mp3").stat().st_size > 100_000 for i in range(11)))

    def test_every_question_has_a_page(self):
        for c in json.loads((ROOT / "data" / FILES[0]).read_text(encoding="utf-8"))["categories"].values():
            for q in c["questions"]:
                t = (DIST / "q" / q["slug"] / "index.html").read_text(encoding="utf-8")
                self.assertIn(f'https://www.genrank.com/ko-kr/q/{q["slug"]}"', t)

    def test_a_link_to_the_source_beside_every_count(self):
        """AI 답에 나온 수가 적힌 줄마다 그 자료가 나온 GenRank.com 쪽으로 가는 링크가 있다."""
        for f, t in self.html.items():
            for li in re.findall(r"<li>(?:(?!</li>).)*?\d+/\d+</span>.*?</li>", t, re.S) + re.findall(r'<li class="seat[^"]*".*?</li>', t, re.S):
                self.assertRegex(li, r'href="https://www\.genrank\.com/ko-kr/e/', f)

    def test_quotes_are_said_word_for_word(self):
        p = ROOT / "data/said.json"
        if not p.exists():
            self.skipTest("아직 없음")
        said = {l["t"] for v in json.loads(p.read_text(encoding="utf-8"))["weeks"].values() for l in v["lines"]}
        t = (DIST / "index.html").read_text(encoding="utf-8")
        for q in re.findall(r'class="quote">“(.*?)”</p>', t):
            self.assertIn(html.unescape(q), said)
        # 'N개 중 n개'의 n은 그 품목의 질문에서 나온 답만 센 것
        cats = {q: c["key"] for c in json.loads((ROOT / "data/categories.json").read_text(encoding="utf-8")) for q in c["questions"]}
        lines = [{**l, "w": w} for w, v in json.loads(p.read_text(encoding="utf-8"))["weeks"].items() for l in v["lines"]]
        for s, total, n in re.findall(r'이렇게 말한 답이 (\d+)개 중 (\d+)개.*?href="/gojang/s/([^/]+)/"', t, re.S) and [(m[2], int(m[0]), int(m[1])) for m in re.findall(r'이렇게 말한 답이 (\d+)개 중 (\d+)개.*?href="/gojang/s/([^/]+)/"', t, re.S)]:
            by = {}
            for l in lines:
                if l["k"] == "stable" and l["ids"] == [s] and re.search("안정적|안정성|안정된", l["t"]):
                    by.setdefault(cats[l["q"]], set()).add((l["q"], l["w"], l["ai"]))
            self.assertIn(n, {len(v) for v in by.values()})

    def test_all_of_mine(self):
        """내 것만: 품목마다 AI 답에 가장 많이 나온 것을 합친 시간이 화면의 점과 같다."""
        t = (DIST / "mine/index.html").read_text(encoding="utf-8")
        d = json.loads(re.search(r'id="d">(.*?)</script>', t, re.S).group(1))
        item = {i["id"]: i for i in d["items"]}
        on = {h for i in d["first"] for a, b, *_ in d["recs"][item[i]["r"]]["h"] for h in range(a, b)}
        self.assertEqual(len(on), int(re.search(r'id="n2">(\d+)시간', t).group(1)))
        self.assertEqual(len(on), re.search(r'id="lit" d="([^"]*)"', t).group(1).count("h0"))
        self.assertGreater(len(d["first"]), 5)
        self.assertEqual(set(re.findall(r'data-i="([^"]+)"', t)), set(item))

    def test_no_key_anywhere(self):
        for f in [x for x in ROOT.rglob("*") if x.is_file() and x.suffix in {".py", ".js", ".json", ".html", ".md", ".yml", ".csv", ".css"}]:
            self.assertIsNone(re.search(r"grk_[A-Za-z0-9]{8,}", f.read_text(encoding="utf-8")), f)


if __name__ == "__main__":
    unittest.main()
