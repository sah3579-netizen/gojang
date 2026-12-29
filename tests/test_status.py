"""고장 글 읽기 시험. 본보기 글은 모양만 같게 지어낸 것이다."""
import datetime as dt
import json
import pathlib
import sys
import unittest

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


    def test_feed_with_its_own_end(self):
        t = '<feed><entry><id>tag:s:/Incident/9</id><published>2026-11-20T19:22:00Z</published><category term="event:end" label="2026-11-20T19:47:53Z"/><updated>2026-11-21T00:00:00Z</updated><title>t</title><content type="html">x</content></entry></feed>'
        x = fs.from_atom(t)[0]
        self.assertEqual((x["start"].hour, x["end"].minute), (19, 47))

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

    def test_end_before_start(self):
        x = fs.from_json(json.dumps({"incidents": [{**self.row, "id": "a", "started_at": "2026-12-01T02:00:00Z"}]}))[0]
        self.assertLessEqual(x["start"], x["end"])

    def test_better(self):
        t = json.dumps({"included": [{"id": "1", "type": "status_report", "attributes": {"title": "t", "report_type": "manual", "starts_at": "2026-12-01T00:00:00Z", "ends_at": None}},
                                     {"id": "2", "type": "status_report", "attributes": {"title": "u", "report_type": "maintenance", "starts_at": "2026-12-02T00:00:00Z", "ends_at": "2026-12-02T01:00:00Z"}}]})
        self.assertEqual([i["skip"] for i in fs.from_better(t, "https://x")], [True, False])

    def test_better_without_end(self):
        rep = {"id": "1", "type": "status_report", "attributes": {"title": "t", "report_type": "manual", "starts_at": "2026-12-01T00:00:00Z", "ends_at": None, "aggregate_state": "resolved"}, "relationships": {"status_updates": {"data": [{"id": "8"}, {"id": "9"}]}}}
        ups = [{"id": k, "type": "status_update", "attributes": {"published_at": f"2026-12-01T0{h}:00:00Z"}} for k, h in (("8", 0), ("9", 3))]
        self.assertEqual(fs.from_better(json.dumps({"included": [rep, *ups]}), "https://x")[0]["end"].hour, 3)

    def test_google_product_must_exist(self):
        t = json.dumps([{"id": "1", "begin": "2026-09-11T00:00:00+00:00", "end": "2026-09-11T01:00:00+00:00", "affected_products": [{"title": "Gemini"}], "external_desc": "**Title:** Gemini is slow. More."}])
        self.assertEqual(len(fs.from_google(t, "Gemini")), 1)
        with self.assertRaises(fs.Closed):
            fs.from_google(t, "Google Meet")


class Slack(unittest.TestCase):
    def test_notice_is_not_an_outage(self):
        row = {"date_created": "2026-12-08T14:21:22-08:00", "date_updated": "2026-12-08T16:00:00-08:00", "status": "resolved", "title": "t", "url": "u"}
        t = json.dumps([{**row, "id": 1, "type": "notice"}, {**row, "id": 2, "type": "incident", "notes": [{"date_created": "2026-12-08T15:00:00-08:00", "body": "fixed"}, {"date_created": "2026-12-10T15:00:00-08:00", "body": "<p>Issue summary: long"}]}])
        a, b = fs.from_slack(t)
        self.assertEqual((a["skip"], b["skip"]), (True, False))
        self.assertEqual(b["end"], dt.datetime(2026, 12, 8, 23, 0, tzinfo=UTC))


class Parts(unittest.TestCase):
    def test_only_its_own_group_and_once(self):
        # 여러 서비스를 함께 싣는 상태 페이지에서는 그 묶음의 글만, 부품마다 되풀이된 글은 한 번만
        item = lambda part, i, more="": f'<item><title>[{part}] Slow &amp; late</title><link>https://s/{i}</link><guid isPermaLink="false">{i}</guid><description><![CDATA[ <h3>Status</h3>{more} ]]></description><pubDate>Mon, 28 Dec 2026 13:53:01 GMT</pubDate></item>'
        done = "<p>Resolved: Mon, 28 Dec 2026 19:05:56 GMT</p>"
        got, oldest = fs.from_parts("<rss>" + item("Grok Build: iOS", "a", done) + item("Grok Build: Desktop", "a", done) + item("Grok Bot", "b", done) + item("Grok Build: Desktop", "c") + "</rss>", "Grok Build")
        self.assertEqual([i["id"] for i in got], ["a", "c"])
        self.assertEqual((got[0]["title"], got[0]["end"], got[1]["end"]), ("Slow & late", dt.datetime(2026, 12, 28, 19, 5, 56, tzinfo=UTC), None))
        self.assertEqual(oldest.day, 28)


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
    def ok(self, text, path):
        return fs.Robots(text).look("https://x.example" + path)[0]

    def test_closed_address_is_never_read(self):
        fs._rules["https://closed.example"] = fs.Robots("User-agent: *\nDisallow: /api/")
        self.assertTrue(fs.look("https://closed.example/history.atom")[0])
        with self.assertRaises(fs.Closed):
            fs.read("https://closed.example/api/v2/incidents.json")

    def test_longest_rule_wins(self):
        t = "User-agent: *\nAllow: /history/1$\nDisallow: /history/"
        self.assertTrue(self.ok(t, "/history/1"))
        self.assertFalse(self.ok(t, "/history/12"))
        self.assertTrue(self.ok(t, "/history.atom"))

    def test_question_mark_rule_does_not_close_the_house(self):
        t = "User-agent: *\nDisallow: /search\nDisallow: /?\nAllow: /?hl="
        self.assertTrue(self.ok(t, "/appsstatus/dashboard/incidents.json"))
        self.assertFalse(self.ok(t, "/?q=1"))
        self.assertFalse(self.ok(t, "/search?q=1"))

    def test_groups(self):
        t = "User-agent: a\nUser-agent: gojang\nDisallow: /x\n\nUser-agent: *\nDisallow: /"
        self.assertTrue(self.ok(t, "/y"))
        self.assertFalse(self.ok(t, "/x"))
        self.assertFalse(self.ok("User-agent: *\nDisallow: /", "/y"))
        self.assertTrue(self.ok("", "/y"))
        self.assertTrue(self.ok("User-agent: *\nDisallow:", "/y"))
        self.assertFalse(self.ok("User-agent: *\nDisallow: /*cursor=", "/a?cursor=1"))


if __name__ == "__main__":
    unittest.main()
