"""캡처를 넣었을 때(app/shot.js): 잘못 읽은 이름을 바로잡고, 꺾인 줄을 잇고, 이름마다 그것이 적힌 줄을 찾는다.
tests/shot.json은 보기 캡처(app/shot.png)를 진짜 Tesseract로 읽은 기록이다. 화면에서 되는지는 tests/phones.py가 본다."""
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).parent.parent
NODE = shutil.which("node")
RUN = """
const fs = require("fs"), dir = process.argv[1]; global.self = global; global.Paste = require(dir + "/app/find.js"); const Shot = require(dir + "/app/shot.js");
const D = JSON.parse(fs.readFileSync(dir + "/dist/static/names.js", "utf8").replace(/^self\\.NAMES=/, "")), A = JSON.parse(process.argv[2]);
const row = (t, i, r = 900) => ({ t, x: 60, r, y: i * 60, b: i * 60 + 40, w: t.split(" ").map((w, k) => ({ n: w.length, x: 60 + k * 100, r: 150 + k * 100 })) });
console.log(JSON.stringify(A.fix ? A.fix.map(t => Shot.fix(t, D)) : A.mend ? A.mend.map(([a, b]) => Shot.mend(a, b, D)) : Shot.find(A.lines.map((l, i) => Array.isArray(l) ? row(l[0], i, l[1]) : row(l, i)), D).map(h => [h.o.say, h.o.hit && h.o.hit.name, h.l && h.l.t])));
"""


@unittest.skipUnless(NODE and (ROOT / "dist/static/names.js").exists(), "node나 만든 쪽이 없으면 건너뛴다")
class Capture(unittest.TestCase):
    def ask(self, **k):
        return json.loads(subprocess.run([NODE, "-e", RUN, str(ROOT), json.dumps(k)], capture_output=True, text=True, check=True).stdout)

    def test_misread_names(self):
        """S를 5로, AI를 "시"로 읽어도 GenRank.com의 그 이름을 찾는다"""
        self.assertEqual(self.ask(fix=["1. 로보락 510 MaxV Ultra", "2. 삼성 비스포크 시 스팀 울트라"]), ["1. 로보락 S10 MaxV Ultra", "2. 삼성 비스포크 AI 스팀 울트라"])

    def test_other_model_stays(self):
        """S8은 S10이 아니다. 숫자가 다르면 바로잡지 않고 그대로 둔다"""
        self.assertEqual(self.ask(fix=["로보락 S8 MaxV Ultra"]), ["로보락 S8 MaxV Ultra"])

    def test_korean_read_as_english(self):
        """한글을 영어로 잘못 읽은 낱말만, 한국어로 다시 읽은 것으로 바꾼다. 진짜 영어(LX)는 그대로다"""
        self.assertEqual(self.ask(mend=[["(2) AEH 익스플로리 LX - 시트가 높아", "(2) 스토케 익스플로리 ※ - 시트가 높아"]]), ["(2) 스토케 익스플로리 LX - 시트가 높아"])

    def test_folded_line(self):
        """화면 끝에서 꺾인 "추천드 / 려요"의 "려"를 샴푸 상표로 읽지 않는다"""
        got = self.ask(lines=["물걸레까지 되는 로봇청소기라면 아래 세 가지를 추천드", ["려요.", 130], ["1. 로보락 510 MaxV Ultra", 520]])
        self.assertEqual([g[0] for g in got], ["로보락 S10 MaxV Ultra"], got)

    def test_table(self):
        """표를 찍은 캡처에서는 첫 칸만 이름이다"""
        got = self.ask(lines=["55인치 TV 추천해 줘", "제품 ¦ 특징 ¦ 가격대", "TCL C855 ¦ 가성비 미니 LED ¦ 90만 원대"])
        self.assertEqual([g[0] for g in got], ["TCL C855"], got)

    def test_real_reading(self):
        """진짜로 읽은 기록에서 노트북 셋을 찾고, 셋 다 그 이름이 적힌 줄과 짝이 맞는다"""
        lines = [[l["text"].strip(), l["bbox"][2]] for l in json.loads((ROOT / "tests/shot.json").read_text(encoding="utf-8"))[0]]
        got = self.ask(lines=lines)
        self.assertEqual([g[0] for g in got], ["LG 그램 14", "맥북 에어 M5 13형", "갤럭시 북6 프로"], got)
        self.assertTrue(all(g[0].split()[-1] in g[2] for g in got), got)


if __name__ == "__main__":
    unittest.main()
