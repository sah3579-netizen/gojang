"""결제하는 척(app/pay.js): 쓱 내밀었다 멈춘 것만 한 번으로 알아본다. 걷거나 만지작거리는 것에는 붙잡지 않는다."""
import json
import math
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).parent.parent
NODE = shutil.which("node")
RUN = 'const Pay = require(process.argv[1] + "/app/pay.js"), f = Pay.feel(...JSON.parse(process.argv[3] || "[]")); console.log(JSON.parse(process.argv[2]).filter(([x, y, z, t]) => f(x, y, z, t)).length)'


@unittest.skipUnless(NODE, "node가 없으면 건너뛴다")
class Push(unittest.TestCase):
    def felt(self, S, *hard):
        """움직임(1초에 60번)을 넣고 몇 번 내밀었다고 보는지 센다. hard: 단추를 누르지 않았을 때의 더 센 기준"""
        return int(subprocess.run([NODE, "-e", RUN, str(ROOT), json.dumps(S), json.dumps(hard)], capture_output=True, text=True, check=True).stdout)

    def push(self, t0, big=9, axis=2):
        """0.15초 동안 나갔다가 0.15초 동안 멈춘다"""
        out = []
        for i in range(18):
            v = [0, 0, 0]
            v[axis] = -big * math.sin(math.pi * i / 9)
            out.append([*v, t0 + i * 16.7])
        return out

    def test_one_push(self):
        self.assertEqual(self.felt(self.push(0)), 1)
        self.assertEqual(self.felt(self.push(0, axis=1)), 1, "위로 밀어도 같다")

    def test_gentle_push(self):
        self.assertEqual(self.felt(self.push(0, big=5)), 1, "살살 내밀어도 알아본다")

    def test_without_button(self):
        """단추를 누르지 않고 답을 보다가 내민 것: 세게 내민 것만 붙잡고, 휴대폰을 집어 드는 정도로는 놀라게 하지 않는다"""
        self.assertEqual((self.felt(self.push(0, big=13), 8, 5), self.felt(self.push(0, big=6), 8, 5)), (1, 0))

    def test_two_pushes(self):
        self.assertEqual(self.felt(self.push(0) + self.push(3000)), 2)
        self.assertEqual(self.felt(self.push(0) + self.push(500)), 1, "바로 이어진 것은 한 번으로 친다")

    def test_walking(self):
        self.assertEqual(self.felt([[1.0 * math.sin(i / 5), 2.8 * math.sin(i / 6), 2.2 * math.cos(i / 7), i * 16.7] for i in range(600)]), 0)


if __name__ == "__main__":
    unittest.main()
