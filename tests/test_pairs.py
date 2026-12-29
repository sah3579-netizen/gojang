"""AI가 같은 답에 나란히 적은 이름들: 이름을 우리 서비스로 바꾸고, 비율과 차례를 맞게 세는지."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402
import fetch_pairs as P  # noqa: E402

GRAPH = {"nodes": [{"id": "1", "name": "ChatGPT", "answers": 100}, {"id": "2", "name": "Google Gemini", "answers": 80}, {"id": "3", "name": "Claude", "answers": 70}, {"id": "4", "name": "모르는 곳", "answers": 60}, {"id": "5", "name": "ChatGPT Plus", "answers": 9}],
         "edges": [{"a": "1", "b": "2", "answers": 60}, {"a": "3", "b": "1", "answers": 65}, {"a": "1", "b": "4", "answers": 50}, {"a": "5", "b": "2", "answers": 7}]}


class Pairs(unittest.TestCase):
    def setUp(self):
        self.got = P.count_pairs(GRAPH, P.names())

    def test_only_our_services_and_one_name_each(self):
        """우리가 보여 주는 곳만 남기고, 한 서비스가 두 이름으로 나오면 많이 나온 쪽 하나만 쓴다."""
        self.assertEqual(self.got["n"], {"chatgpt": 100, "gemini": 80, "claude": 70})
        self.assertEqual(self.got["e"], [["chatgpt", "claude", 65], ["chatgpt", "gemini", 60]])

    def site(self, cats):
        s = object.__new__(build.Site)
        s.beside = cats
        return s

    def test_share_is_of_the_answers_that_named_the_broken_one(self):
        s, c = self.site({"k": self.got}), {"genrank": ["k"], "answers": 144}
        self.assertEqual((s.together(c, "chatgpt", "claude"), s.together(c, "claude", "chatgpt"), s.together(c, "chatgpt", "gemini"), s.together(c, "gemini", "claude")), (65, 93, 60, 0))

    def test_unknown_until_received(self):
        s, c = self.site({}), {"genrank": ["k"], "answers": 100}
        self.assertIsNone(s.together(c, "chatgpt", "claude"))
        r = lambda i, n: {"s": {"id": i}, "n": n}
        self.assertLess(s.near(c, {"id": "chatgpt"}, r("claude", 74)), s.near(c, {"id": "chatgpt"}, r("gemini", 62)))

    def test_named_together_beats_named_often(self):
        s, c = self.site({"k": self.got}), {"genrank": ["k"], "answers": 144}
        r = lambda i, n: {"s": {"id": i}, "n": n}
        self.assertLess(s.near(c, {"id": "chatgpt"}, r("claude", 70)), s.near(c, {"id": "chatgpt"}, r("gemini", 80)))


if __name__ == "__main__":
    unittest.main()
