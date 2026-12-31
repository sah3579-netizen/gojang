"""실을 튕기는 소리(app/harp.js)와 하프에 거는 물건(build.py의 strings): 짧은 실일수록, 곧 먼저 세일할수록 높은 소리가 나야 한다."""
import datetime as dt
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import build

NODE = shutil.which("node")


class Harp(unittest.TestCase):
    @unittest.skipUnless(NODE, "node가 없으면 건너뛴다")
    def test_sooner_is_higher(self):
        days = [0, 2, 5, 13, 28, 59, 124, 185, 295, 365, 500]
        hz = json.loads(subprocess.run([NODE, "-e", 'const P=require(process.argv[1]);console.log(JSON.stringify(JSON.parse(process.argv[2]).map(P.hz)))', str(ROOT / "app/harp.js"), json.dumps(days)], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(hz, sorted(hz, reverse=True), "먼저 세일하는 것이 높은 소리다")
        self.assertEqual((round(hz[0]), round(hz[9])), (1760, 131), "오늘은 라, 1년 뒤는 네 옥타브 아래 도")
        self.assertEqual(hz[9], hz[10], "1년보다 먼 것은 가장 낮은 소리에 머문다")

    def test_strings(self):
        """세일 날을 아는 것만, 세일 하나에 셋까지, 많아야 47줄. 맨 앞의 이름은 아직 세일 전인 것 가운데 가장 먼저 세일할 것이다"""
        for x in (dt.date(2027, 1, 1), dt.date(2027, 1, 12), dt.date(2027, 6, 1)):
            s = build.Site(x, "https://example.org", "")
            H = s.strings()
            self.assertTrue(30 < len(H) <= 47 and all(s.nxt(i["s"]) for i in H), x)
            self.assertLessEqual(max(sum(i["s"] == k["s"] for i in H) for k in H), 3)
            self.assertEqual(s.wait(H[0]["s"]), min(s.wait(i["s"]) for i in H if s.wait(i["s"])))


if __name__ == "__main__":
    unittest.main()
