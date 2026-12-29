"""고장 글 읽기 시험. 본보기 글은 모양만 같게 지어낸 것이다."""
import datetime as dt
import json
import pathlib
import sys
import unittest
import urllib.robotparser

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import fetch_status as fs  # noqa: E402

UTC = dt.timezone.utc


def line(mon, day, time, state, zone="UTC"):
    return f"&lt;p&gt; &lt;small&gt;{mon} &lt;var data-var='date'&gt;{day:>2}&lt;/var&gt;, &lt;var data-var='time'&gt;{time}&lt;/var&gt; {zone}&lt;/small&gt;&lt;br&gt; &lt;strong&gt;{state}&lt;/strong&gt; - 글 &lt;/p&gt;"


def feed(*entries):
    return "<?xml version='1.0'?><feed>" + "".join(
        f'<entry><id>tag:s,2005:Incident/{i}</id><published>{at}</published><updated>{at}</updated><link rel="alternate" type="text/html" href="https://s/incidents/{i}"/><title>{t}</title><content type="html">{"".join(c)}</content></entry>'
        for i, at, t, c in entries) + "</feed>"


class Atom(unittest.TestCase):
    def one(self, *a):
        return fs.from_atom(feed(a))[0]

    def test_start_and_end(self):
        x = self.one(1, "2026-12-27T13:14:16Z", "A &amp; B", [line("Dec", 27, "13:14", "Resolved"), line("Dec", 27, "11:37", "Monitoring"), line("Dec", 27, "11:21", "Investigating")])
        self.assertEqual((x["start"], x["end"]), (dt.datetime(2026, 12, 27, 11, 21, tzinfo=UTC), dt.datetime(2026, 12, 27, 13, 14, tzinfo=UTC)))
        self.assertEqual((x["title"], x["skip"]), ("A & B", False))

    def test_other_time_zone(self):
        # 상태 페이지가 태평양 시각으로 적어도 세계시로 맞춘다
        x = self.one(2, "2026-12-01T20:00:09Z", "t", [line("Dec", 1, "12:00", "Resolved", "PST"), line("Dec", 1, "09:30", "Investigating", "PST")])
        self.assertEqual(x["start"], dt.datetime(2026, 12, 1, 17, 30, tzinfo=UTC))

    def test_new_year(self):
        x = self.one(3, "2027-01-01T02:00:00Z", "t", [line("Jan", 1, "02:00", "Resolved"), line("Dec", 31, "23:00", "Investigating")])
        self.assertEqual(x["start"], dt.datetime(2026, 12, 31, 23, 0, tzinfo=UTC))

    def test_planned_work_is_left_out(self):
        x = self.one(4, "2026-12-05T05:00:00Z", "t", [line("Dec", 5, "05:00", "Completed"), line("Dec", 5, "03:00", "In progress"), line("Dec", 1, "03:00", "Scheduled")])
        self.assertTrue(x["skip"])

    def test_late_note_does_not_stretch(self):
        # 며칠 뒤에 올린 설명 글은 고장 시간에 넣지 않는다
        x = self.one(5, "2026-12-09T05:00:00Z", "t", [line("Dec", 9, "05:00", "Postmortem"), line("Dec", 5, "05:00", "Resolved"), line("Dec", 5, "04:00", "Investigating")])
        self.assertEqual(x["end"], dt.datetime(2026, 12, 5, 5, 0, tzinfo=UTC))


    def test_unknown_shape_is_refused(self):
        # 시각을 못 읽는 피드를 '0시간'이나 '1시간'으로 세지 않는다
        with self.assertRaises(ValueError):
            fs.from_atom(feed((6, "2026-12-09T05:00:00Z", "t", ["글만 있음"])))


class Json(unittest.TestCase):
    row = {"created_at": "2026-12-01T00:00:00Z", "resolved_at": "2026-12-01T01:00:00Z", "name": "n"}

    def test_planned_work_is_left_out(self):
        a, b = fs.from_json(json.dumps({"incidents": [{**self.row, "id": "a", "impact": "maintenance"}, {**self.row, "id": "b", "impact": "none", "resolved_at": None}]}))
        self.assertTrue(a["skip"])
        self.assertFalse(b["skip"])
        self.assertIsNone(b["end"])

    def test_only_named_parts(self):
        # 여러 서비스를 함께 싣는 상태 페이지에서는 그 서비스에 걸린 글만 센다
        t = json.dumps({"incidents": [{**self.row, "id": "a", "components": [{"name": "Grok Bot"}]}, {**self.row, "id": "b", "components": [{"name": "IDE"}, {"name": "Grok Bot"}]}]})
        self.assertEqual([i["id"] for i in fs.from_json(t, ["IDE"])], ["b"])

    def test_end_before_start(self):
        x = fs.from_json(json.dumps({"incidents": [{**self.row, "id": "a", "started_at": "2026-12-01T02:00:00Z"}]}))[0]
        self.assertLessEqual(x["start"], x["end"])

    def test_better(self):
        t = json.dumps({"included": [{"id": "1", "type": "status_report", "attributes": {"title": "t", "report_type": "manual", "starts_at": "2026-12-01T00:00:00Z", "ends_at": None}},
                                     {"id": "2", "type": "status_report", "attributes": {"title": "u", "report_type": "maintenance", "starts_at": "2026-12-02T00:00:00Z", "ends_at": "2026-12-02T01:00:00Z"}}]})
        self.assertEqual([i["skip"] for i in fs.from_better(t, "https://x")], [True, False])


class Merge(unittest.TestCase):
    now = dt.datetime(2026, 12, 29, 3, 0, tzinfo=UTC)

    def item(self, i, day, end=1):
        s = dt.datetime(2026, 12, day, tzinfo=UTC)
        return {"id": i, "start": s, "end": s + dt.timedelta(hours=end) if end else None, "title": i, "url": "", "skip": False}

    def test_old_ones_stay_and_open_ones_close(self):
        first = fs.merge(None, [self.item("b", 28, None), self.item("a", 1)], False, self.now - dt.timedelta(days=1))
        self.assertEqual(first["since"], "2026-12-01T00:00Z")
        second = fs.merge(first, [self.item("b", 28, 5), self.item("c", 20)], False, self.now)
        self.assertEqual({i[0]: i[2] for i in second["items"]}["b"], "2026-12-28T05:00Z")
        self.assertIn("a", [i[0] for i in second["items"]])
        self.assertEqual(second["since"], "2026-12-01T00:00Z")

    def test_gap_is_not_hidden(self):
        # 오래 못 읽는 사이 목록이 다 밀려났으면, 그 앞은 안다고 하지 않는다
        first = fs.merge(None, [self.item("a", 1)], False, dt.datetime(2026, 12, 2, tzinfo=UTC))
        second = fs.merge(first, [self.item("z", 20)], False, self.now)
        self.assertEqual(second["since"], "2026-12-20T00:00Z")


class Rules(unittest.TestCase):
    def test_closed_address_is_never_read(self):
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(["User-agent: *", "Disallow: /api/"])
        fs._rules["https://closed.example"] = rp
        self.assertTrue(fs.allowed("https://closed.example/history.atom"))
        with self.assertRaises(fs.Closed):
            fs.read("https://closed.example/api/v2/incidents.json")


if __name__ == "__main__":
    unittest.main()
