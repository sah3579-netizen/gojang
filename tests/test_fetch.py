"""GenRank.com 응답을 읽는 두 곳을 가짜 응답으로 시험한다. 키도 인터넷도 쓰지 않는다."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import fetch_week
import read_answers


def res(cells, texts=(), now=()):
    """cells: (AI, 이름, 물은 수, 나온 수, 평균 자리). now: 이번 주 답에 적힌 (AI, 이름, 자리)"""
    cells = [c if len(c) > 4 else (*c, 1) for c in cells]
    ids = sorted({c[1] for c in cells})
    said = {}
    for m, i, r in now:
        said.setdefault(m, []).append({"id": i, "rank": r, "role": "answer"})
    return {
        "question": {"slug": "q", "text": "추천해 줘"}, "week_start": "2026-12-27",
        "models": [{"model_id": "a", "name": "A", "weight": .5}, {"model_id": "b", "name": "B", "weight": .1}],
        "entities": [{"id": i, "slug": "s-" + i, "name": "이름" + i} for i in ids],
        "cells_4w": {"from_week": "2026-12-06", "to_week": "2026-12-27", "cells": [{"model_id": m, "entity_id": i, "trials": t, "mentions": n, "mean_rank": r} for m, i, t, n, r in cells]},
        "responses": [{"model_id": m, "status": "ok", "response_text": "", "entities": E} for m, E in said.items()] + [{"model_id": "a", "status": "ok", "response_text": t} for t in texts] + [{"model_id": "b", "status": "empty", "response_text": None}],
    }


class Fetch(unittest.TestCase):
    def test_gain(self):
        """GenRank.com 방법론 3.3의 표와 같은 값: 1위 1.000, 2위 0.769, 3위 0.677, 5위 0.588, 10위 0.500, 20위 0.435"""
        self.assertEqual([round(fetch_week.gain(r), 3) for r in (1, 2, 3, 5, 10, 20)], [1, .769, .677, .589, .5, .435])

    def test_order(self):
        """무게가 큰 AI가 꼽은 이름이 앞선다. 횟수는 더한 그대로 남는다"""
        answers, names = fetch_week.order(res([("a", "x", 4, 3), ("b", "x", 4, 0), ("a", "y", 4, 1), ("b", "y", 4, 4)]))
        self.assertEqual(answers, 8)
        self.assertEqual([(n["name"], n["n"]) for n in names], [("이름x", 3), ("이름y", 5)])

    def test_place_counts(self):
        """똑같이 나왔어도 앞자리에 적힌 이름이 앞선다"""
        names = fetch_week.order(res([("a", "x", 4, 4, 5), ("a", "y", 4, 4, 1.5)]))[1]
        self.assertEqual([n["name"] for n in names], ["이름y", "이름x"])

    def test_this_week_is_exact(self):
        """이번 주 자리는 그대로, 나머지 주는 평균에서 이번 주를 뺀 자리로 센다: 1위와 3위(평균 2)"""
        p = fetch_week.points(res([("a", "x", 4, 2, 2)], now=[("a", "x", 1)]))
        self.assertAlmostEqual(p["a", "x"], (1 + fetch_week.gain(3)) / 4)

    def test_favorite(self):
        """AI마다 하나씩. 똑같이 나왔으면 전체 차례가 앞선 것"""
        by = fetch_week.favorite(res([("a", "x", 4, 3), ("b", "x", 4, 2), ("a", "y", 4, 1), ("b", "y", 4, 4)]))
        self.assertEqual([(b["ai"], b["name"], b["n"], b["of"]) for b in by], [("A", "이름x", 3, 4), ("B", "이름y", 4, 4)])

    def test_backers(self):
        """이름마다 추천한 AI가 한 자리씩 켜진다"""
        self.assertEqual(dict(fetch_week.backers(res([("a", "x", 4, 3), ("b", "x", 4, 1), ("b", "y", 4, 4)]), ["A", "B"])), {"s-x": 3, "s-y": 2})

    def test_since(self):
        """지난번 1위와 견준다. 같은 주를 다시 받으면 그대로 두고, 이름만 다르게 적힌 같은 물건은 바뀐 것으로 치지 않는다"""
        old = lambda to, name, **k: {"to": to, "questions": {"q": {"names": [{"slug": name, "name": name}], **k}}}
        new = {"slug": "나", "name": "나"}
        self.assertEqual(fetch_week.since(old("1", "가", run=5), "q", new, "2"), {"was": {"slug": "가", "name": "가"}, "run": 1})
        self.assertEqual(fetch_week.since(old("1", "나", run=5, over=1), "q", new, "2"), {"run": 6, "over": 1})
        self.assertEqual(fetch_week.since(old("2", "나", run=3), "q", new, "2"), {"run": 3})
        self.assertEqual(fetch_week.since({}, "q", new, "2"), {})
        self.assertTrue(fetch_week.twin("삼성 EB-P4520", "삼성전자 20,000mAh 45W PD 배터리 (EB-P4520)"))
        self.assertFalse(fetch_week.twin("LG 그램 14", "LG 그램 16"))

    def test_wanted(self):
        q = fetch_week.wanted()
        self.assertEqual(len(q), len(set(q)))
        self.assertGreater(len(q), 100)
        self.assertLessEqual(set(q), set(fetch_week.asks()))

    def test_said_by_brand(self):
        """상표마다: 그 상표 것을 골라 준 답 수와, 그 답들이 세일 시작일이나 끝나는 날을 말했는지"""
        import json
        import tempfile
        ans = lambda text, *names: {"model_id": "a", "status": "ok", "response_text": text, "entities": [{"name": n, "role": "answer"} for n in names]}
        R = [ans("갤럭시가 좋아요. 값은 39만 9천 원이에요.", "갤럭시 워치9", "갤럭시 핏3"), ans("삼성은 1월 1일부터 세일해요.", "갤럭시 워치9"), ans("그램은 1월 31일까지 할인해요.", "LG 그램"), ans("둘 다 좋아요.", "갤럭시북", "LG 그램")]
        r = dict(res([("a", "x", 4, 1)]), responses=R)
        was, many = read_answers.OUT, read_answers.MANY
        with tempfile.TemporaryDirectory() as d:
            read_answers.OUT, read_answers.MANY = pathlib.Path(d) / "said.json", 1
            try:
                got = read_answers.save({"q": r}, "2026-12-27", {"q"}, lambda n: "samsung" if "갤럭시" in n else "lg" if "LG" in n else "", lambda n: (5, "samsung") if "갤럭시" in n else (0, "lg") if "LG" in n else None)
                self.assertEqual(json.loads(read_answers.OUT.read_text(encoding="utf-8")), got)
            finally:
                read_answers.OUT, read_answers.MANY = was, many
        self.assertEqual(got["rec"]["samsung"], {"n": 3, "start": 1, "end": 0, "won": 1, "at": [0, 1, 3]})      # 한 답에 이름이 둘이어도 한 번만
        self.assertEqual(got["rec"]["lg"], {"n": 2, "start": 0, "end": 1, "won": 0, "at": [2, 3]})
        self.assertEqual(got["wait"], {"any": {"samsung": [2, 1, 1], "lg": [2, 1, 0]}, "first": {"samsung": [3, 1, 1], "lg": [1, 1, 0]}, "none": 0, "won": 1})      # 며칠 뒤 세일하는 것을 골랐나

    def test_won_and_stay(self):
        """값을 적은 답과, 세일까지 기다리라고 한 말"""
        self.assertEqual([bool(read_answers.WON.search(t)) for t in ("9만 9천 원이에요", "129만 원대", "1,290,000원", "₩59,000", "원형 테이블 3개", "2인용 원룸")], [True, True, True, True, False, False])
        self.assertTrue(read_answers.STAY.search("급하지 않으면 11월 세일을 기다려 보세요"))

    def test_said(self):
        """며칠부터, 며칠까지, 언제쯤, 그냥 할인 중을 가른다. 값을 본 날과 상품 제목은 세지 않는다"""
        c, by, kept = read_answers.read(res([], [
            "삼성 QLED가 좋아요. 지금 할인 중인 곳이 많아요.",
            "급하지 않으면 11월 블랙프라이데이 세일을 기다려 보세요.",
            "1월 1일부터 삼성전자 세일 페스타가 열려요.",
            "공식몰에서 할인 중이고 할인은 2027년 1월 1일까지예요.",
            "가격은 2026년 12월 26일 확인 기준이라 할인에 따라 달라요.",
            "해외 상표의 1/3 가격으로 할인해요. 트래블프로 할인도 있어요.",
            "[[12월 슈퍼할인] 무슨 부츠](https://example.org)",
            "**LG 그램**을 추천해요. 3월에 새 모델이 나와요.",
        ]))
        self.assertEqual(c, {"answers": 8, "word": 6, "when": 3, "start": 1, "end": 1})
        self.assertEqual(by, {"A": [8, 6, 3, 1, 1]})
        self.assertEqual([k["k"] for k in kept], ["when", "start", "end"])


if __name__ == "__main__":
    unittest.main()
