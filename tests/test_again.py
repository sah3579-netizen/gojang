"""다시 여는 까닭(app/again.js): 걸어 둔 물건의 실이 짧아지고, 1위가 바뀐 것과 새로 알려진 날을 말하고, 그날 며칠 참았는지 센다."""
import datetime as dt
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).parent.parent
NODE = shutil.which("node")
num = lambda m, d, y=2027: (dt.date(y, m, d) - dt.date(1970, 1, 1)).days
# 같은 기기로 여러 날 열어 본다. V: [날, 그날의 세일 날짜, 그날의 추천 이름표, 걸 것]. 돌려주는 것: 날마다 걸이와 맨 위 띠에 적힌 말
RUN = """
global.self = global; global.When = require(process.argv[1] + "/when.js"); global.See = require(process.argv[1] + "/see.js"); const Again = require(process.argv[1] + "/again.js");
const plain = h => h.replace(/<svg.*?<\\/svg>/g, "").replace(/<[^>]+>/g, "|").replace(/\\|+/g, "|"), el = () => ({ innerHTML: "", hidden: false, classList: { toggle() {} }, querySelectorAll: () => [], querySelector: () => null });
const mem = {}, box = { get: k => mem[k] ?? null, set: (k, v) => { v === null ? delete mem[k] : mem[k] = v } }, out = [];
for (const [T, p, N, L] of JSON.parse(process.argv[2])) {
  global.NAMES = {}; const bar = el(), hook = { hung: el(), title: { textContent: "" } }, D = { lim: 30, things: { watch: "스마트워치" }, sales: { ss: { n: "삼성전자 세일 페스타", p } } };
  const A = Again({ box, D, T, bar, hook, book: () => N }); if (L) A.add(L); out.push([hook.title.textContent, plain(hook.hung.innerHTML), plain(bar.innerHTML), bar.hidden]);
}
console.log(JSON.stringify(out)); process.exit(0);
"""
w = {"say": "갤럭시 워치9", "sale": "ss", "item": "watch", "slug": "w9", "no": 1, "ai": 6}
old = [{"name": "갤럭시 워치9", "slug": "w9", "item": "watch", "no": 1}, {"name": "애플워치 SE 3", "slug": "se3", "item": "watch", "no": 2}]
new = [{"name": "애플워치 SE 3", "slug": "se3", "item": "watch", "no": 1}, {"name": "갤럭시 워치9", "slug": "w9", "item": "watch", "no": 2}]


@unittest.skipUnless(NODE, "node가 없으면 건너뛴다")
class Again(unittest.TestCase):
    def days(self, *V):
        return json.loads(subprocess.run([NODE, "-e", RUN, str(ROOT / "app"), json.dumps(V)], capture_output=True, text=True, check=True).stdout)

    def test_come_back(self):
        """12월 23일에 걸면 27일에는 나흘 짧아져 있고, 새 주에 1위가 바뀌었으면 그것도, 1월 1일에는 9일 참기 성공"""
        p = [[num(1, 1), num(2, 15), "알림"]]
        a, b, c, d = self.days([num(12, 23, 2026), p, old, [w]], [num(12, 27, 2026), p, old, None], [num(12, 28, 2026), p, new, None], [num(1, 1), p, new, None])
        self.assertTrue(a[0] == "내 걸이에 1가지" and "9일 뒤 세일" in a[1] and "짧아졌" not in a[1], a)
        self.assertTrue("5일 뒤 세일" in b[1] and "지난번보다 4일 짧아졌어요" in b[1] and "4일 짧아졌어요" in b[2] and "GenRank 스마트워치 1위| 그대로예요" in b[1], b)
        self.assertTrue("하루 짧아졌어요" in c[1] and "그새 스마트워치 1위가 바뀌었어요" in c[1] and "애플워치 SE 3" in c[1], c)
        self.assertTrue("9일 참기 성공" in d[1] and "9일 참기 성공" in d[2] and "세일 중" in d[1], d)

    def test_date_is_out(self):
        """걸 때는 "1월 중순 무렵"이던 세일의 날짜가 알려졌으면 그렇다고 적는다"""
        a, b = self.days([num(1, 2), [[num(1, 18), num(1, 31), "무렵"]], old, [w]], [num(1, 9), [[num(1, 14), num(1, 24), "알림"]], old, None])
        self.assertTrue("1월 중순 무렵" in a[1] and "알려졌" not in a[1], a)
        self.assertTrue("세일 날이 알려졌어요: 1월 14일" in b[1] and "5일 뒤 세일" in b[1], b)

    def test_nothing_hung(self):
        """아무것도 안 걸었으면 맨 위 띠는 나오지 않는다"""
        a, = self.days([num(1, 2), [[num(1, 18), num(1, 31), "무렵"]], old, None])
        self.assertEqual((a[1], a[3]), ("", True))
