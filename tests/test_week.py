"""GenRank.com 응답에서 답 수와 불린 횟수를 세는 시험. 응답은 모양만 같게 지어낸 것이다."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import fetch_week as fw  # noqa: E402


class Count(unittest.TestCase):
    def test_answers_and_names(self):
        res = {"question": {"text": "q"}, "entities": [{"id": 1, "slug": "a", "name": "Zoom"}, {"id": 2, "slug": "b", "name": "작은 곳"}, {"id": 3, "slug": "c", "name": "Webex"}],
               "cells_4w": {"from_week": "2026-12-06", "to_week": "2026-12-27", "cells": [
                   {"model_id": "m1", "entity_id": 1, "trials": 4, "mentions": 4}, {"model_id": "m1", "entity_id": 2, "trials": 4, "mentions": 1},
                   {"model_id": "m2", "entity_id": 1, "trials": 4, "mentions": 3}, {"model_id": "m2", "entity_id": 3, "trials": 4, "mentions": 1}]}}
        r = fw.count_question(res, {"webex"})
        self.assertEqual(r["answers"], 8)                                  # AI마다 네 번, 두 곳
        self.assertEqual({n["name"]: n["n"] for n in r["names"]}, {"Zoom": 7, "Webex": 1})     # 우리가 보여 주는 이름은 한 번만 불려도 남긴다

    def test_every_service_name_is_kept(self):
        self.assertIn(fw.norm("캔바 (Canva)"), fw.ours())


if __name__ == "__main__":
    unittest.main()
