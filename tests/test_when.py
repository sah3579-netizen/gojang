"""화면(when.js)과 미리 만든 쪽(when.py)이 같은 날 같은 말을 하는지 견준다."""
import datetime as dt
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
import guess
import when

NODE = shutil.which("node")


class Same(unittest.TestCase):
    @unittest.skipUnless(NODE, "node가 없으면 건너뛴다")
    def test_same_words(self):
        """한 해 동안 날마다, 모든 세일에 대해 두 쪽의 말이 글자 하나까지 같다"""
        t0 = dt.date(2026, 12, 29)
        cal = {k: [(s, e, h, w) for s, e, h, _, w in v if h != "지남"] for k, v in guess.calendar(t0).items()}
        cases, want = [], []
        for i in range(0, 366, 3):
            x = t0 + dt.timedelta(days=i)
            for k, P in cal.items():
                p = when.nxt(P, x)
                cases.append([k, [[str(s), e and str(e), h, w] for s, e, h, w in P], str(x)])
                want.append([list(when.chip(p, x)), list(when.big(p, x, "가나 세일", k)), list(when.sale(p, x, "가나 세일")), bool(when.on(P, x)), list(when.hang(p, x)), when.cord(when.far(when.left(p, x) if p else 0))])
        js = """const W=require(process.argv[1]);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const L=JSON.parse(s);
        console.log(JSON.stringify(L.map(([k,P,x])=>{P=P.map(p=>[W.num(p[0]),W.num(p[1]),p[2],p[3]]);x=W.num(x);const p=W.next(P,x);return [W.chip(p,x),W.big(p,x,'가나 세일',k),W.sale(p,x,'가나 세일'),!!W.on(P,x),W.hang(p,x),W.cord(W.far(p?W.left(p,x):0))]})))})"""
        got = json.loads(subprocess.run([NODE, "-e", js, str(ROOT / "static/when.js")], input=json.dumps(cases), capture_output=True, text=True, check=True).stdout)
        for c, a, b in zip(cases, want, got):
            self.assertEqual(a, b, (c[0], c[2]))
        self.assertGreater(len(cases), 3000)


if __name__ == "__main__":
    unittest.main()
