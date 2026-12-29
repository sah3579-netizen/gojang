"""python3 -m unittest discover -s tests"""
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
SAMPLE = not (ROOT / "data/week.json").exists()


class Counts(unittest.TestCase):
    def setUp(self):
        self.p = {p["id"]: p for p in build.read_counts()}

    def test_rate(self):
        self.assertAlmostEqual(self.p["minix-max"]["rate"], 210 / 27733 * 1000, 6)
        # 다 못 읽은 제품은 읽은 만큼에서 어림: 80개 중 20개를 읽고 8개
        self.assertAlmostEqual(self.p["minix-pro"]["rate"], 8 * 80 / 20 / 16540 * 1000, 6)
        self.assertFalse(self.p["minix-pro"]["all_read"])

    def test_dots_match_number(self):
        for p in self.p.values():
            for shape in ((50, 20), (100, 10)):
                s = build.spots(p["rate"], p["id"], *shape)
                self.assertEqual(len(s), round(p["rate"]))
                self.assertEqual(len(set(s)), len(s))
                self.assertEqual(shape[0] * shape[1], 1000)

    def test_kinds_not_over(self):
        for p in self.p.values():
            for k in p["kinds"]:
                if k["n"]:
                    self.assertLessEqual(k["n"], p["broken"])


class Merge(unittest.TestCase):
    def test_unknown_product_waits(self):
        week = {"categories": {"a": {"questions": [{"slug": "q", "text": "t", "answers": 24, "names": [{"slug": "s", "name": "모르는 제품", "n": 9}]}]}}}
        d = build.merge([{"key": "a", "name": "품목", "genrank_category": "x", "questions": ["q"]}], week, [])
        self.assertIsNone(d[0]["rows"][0]["p"])
        self.assertIn("아직 못 셌어요", build.facts(d[0])[0])

    def test_empty_category(self):
        d = build.merge([{"key": "a", "name": "품목", "genrank_category": "x", "questions": ["q"]}], {"categories": {}}, [])
        self.assertEqual(build.facts(d[0]), [])


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, "build.py", "--origin", "https://example.org/gojang"] + (["--sample"] if SAMPLE else []), cwd=ROOT, check=True, capture_output=True)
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

    def test_source_and_week_on_every_page(self):
        for f, t in self.html.items():
            self.assertIn("GenRank.com", t)
            self.assertIn("네 주", t)

    def test_no_key_anywhere(self):
        for f in [x for x in ROOT.rglob("*") if x.is_file() and x.suffix in {".py", ".js", ".json", ".html", ".md", ".yml", ".csv", ".css"}]:
            self.assertIsNone(re.search(r"grk_[A-Za-z0-9]{8,}", f.read_text(encoding="utf-8")), f)

    def test_never_calls_it_failure_rate(self):
        for f, t in self.html.items():
            for m in re.finditer("고장률", t):
                self.assertRegex(t[m.start(): m.start() + 14], "고장률(이 아니에요|도, 품질)")


if __name__ == "__main__":
    unittest.main()
