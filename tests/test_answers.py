"""AI 답 원문 읽기 시험. 답은 모양만 같게 지어낸 것이다."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import read_answers as ra  # noqa: E402


class Read(unittest.TestCase):
    find = ra.finder()

    def say(self, *texts):
        return ra.read({"models": [{"model_id": "m", "name": "AI 하나"}], "responses": [{"model_id": "m", "status": "ok", "week_start": "2026-12-27", "response_text": t} for t in texts]}, self.find)

    def test_counts_answers_not_words(self):
        c, got = self.say("**Zoom**은 안정적이에요. 안정성이 좋아요.\n- [Notion](https://x)은 가끔 장애가 있어요.", "그냥 답이에요.")
        self.assertEqual(c, [2, 1, 1])
        self.assertEqual([(g["k"], g["ids"]) for g in got], [("stable", ["zoom"]), ("stable", []), ("outage", ["notion"])])

    def test_disability_is_not_an_outage(self):
        c, _ = self.say("장애인 접근성이 좋아요. 장애 학생도 써요.", "서비스 장애가 잦아요.")
        self.assertEqual(c, [2, 1, 0])

    def test_a_feature_is_not_an_outage(self):
        # 고장 접수 기능, 선택 장애, 답변 약속 시간, 불안정한 내 인터넷은 추천한 서비스의 고장이 아니다
        c, got = self.say("Jira는 장애 접수에 좋아요.", "선택 장애 탈출용 요약이에요.", "SLA 정책이 들어 있어요.", "네트워크 환경이 불안정한 곳에서도 안정적이에요.", "직접 호스팅하면 장애 대응을 맡아야 해요.")
        self.assertEqual(c, [5, 0, 1])
        self.assertEqual([g["k"] for g in got], ["feature", "feature", "stable", "feature"])

    def test_trouble_words(self):
        c, _ = self.say("Slack은 지난달 먹통이 됐어요.", "ChatGPT는 접속이 안 될 때가 있어요.", "가동률은 99.9%예요.", "서버 오류가 잦다는 후기가 있어요.")
        self.assertEqual(c, [4, 4, 0])

    def test_common_words_are_not_services(self):
        _, got = self.say("안정적으로 도와 줌. 커서 안정적이에요. 미로처럼 안정적.")
        self.assertEqual({i for g in got for i in g["ids"]}, set())

    def test_empty_and_failed_answers_are_left_out(self):
        c, _ = ra.read({"models": [], "responses": [{"model_id": "m", "status": "failed", "week_start": "w", "response_text": "장애"}, {"model_id": "m", "status": "ok", "week_start": "w", "response_text": ""}]}, self.find)
        self.assertEqual(c, [0, 0, 0])


if __name__ == "__main__":
    unittest.main()
