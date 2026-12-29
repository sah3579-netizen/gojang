"""밴드가 연주하는 30초 노래. 하루가 1초, 한 박이 반 초(120박), 열다섯 마디.
악기 열 개를 따로 구워 static/band/1.mp3 ~ 10.mp3로 둔다. 0.mp3는 휘파람만 뺀 나머지다. 화면이 고장 난 시간마다 그 악기의 소리를 끈다.

    python3 song.py          (numpy, scipy, ffmpeg)

악보도 소리도 여기서 직접 만들었다. 녹음이나 남의 음원은 쓰지 않는다.
"""
import json
import pathlib
import subprocess

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

SR, BEAT = 44100, .5
LEN = 30 * SR
OUT = pathlib.Path(__file__).parent / "static" / "band"
rng = np.random.default_rng(12)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

# ---- 악보 ----
CHORD = {"C": (48, (60, 64, 67)), "G": (43, (59, 62, 67)), "G/B": (47, (59, 62, 67)), "Am": (45, (60, 64, 69)), "Em": (40, (59, 64, 67)), "F": (41, (60, 65, 69))}
BARS = "C G/B Am F C G/B F G Am Em F G F G C".split()
# 마디마다 (박, 음, 길이)
TUNE = [
    [(0, 79, .75), (.75, 76, .25), (1, 79, 1), (2, 81, .5), (2.5, 79, .5), (3, 76, 1)],
    [(0, 74, .75), (.75, 76, .25), (1, 74, 1), (2, 71, 1), (3, 74, 1)],
    [(0, 72, .75), (.75, 74, .25), (1, 76, 1), (2, 81, 1), (3, 79, .5), (3.5, 76, .5)],
    [(0, 77, 1.5), (1.5, 76, .5), (2, 74, 1), (3, 72, 1)],
    [(0, 79, .75), (.75, 76, .25), (1, 79, 1), (2, 84, 1), (3, 83, .5), (3.5, 81, .5)],
    [(0, 83, 1), (1, 79, 1), (2, 74, .5), (2.5, 76, .5), (3, 79, 1)],
    [(0, 81, 1), (1, 79, .5), (1.5, 77, .5), (2, 76, 1), (3, 77, 1)],
    [(0, 79, 3), (3, 79, .5), (3.5, 81, .5)],
    [(0, 84, 1), (1, 83, .5), (1.5, 81, .5), (2, 76, 1.5), (3.5, 81, .5)],
    [(0, 83, 1), (1, 81, .5), (1.5, 79, .5), (2, 76, 2)],
    [(0, 81, 1), (1, 84, 1), (2, 83, .5), (2.5, 81, .5), (3, 77, 1)],
    [(0, 79, 1), (1, 81, 1), (2, 83, 1), (3, 86, 1)],
    [(0, 84, 1.5), (1.5, 81, .5), (2, 77, 1), (3, 81, 1)],
    [(0, 79, 1), (1, 83, 1), (2, 86, 1), (3, 83, 1)],
    [(0, 84, 3.6)],
]


# ---- 소리 도구 ----
def T(d):
    return np.arange(int(d * SR)) / SR


def adsr(n, a, r, hold=1.0):
    e = np.full(n, hold); a, r = min(int(a * SR), n), min(int(r * SR), n)
    e[:a] *= np.linspace(0, 1, a, endpoint=False); e[n - r:] *= np.linspace(1, 0, r); return e


def low(x, f, o=2): return sosfilt(butter(o, f / (SR / 2), output="sos"), x)
def band(x, a, b, o=2): return sosfilt(butter(o, [a / (SR / 2), b / (SR / 2)], "band", output="sos"), x)
def high(x, f, o=2): return sosfilt(butter(o, f / (SR / 2), "high", output="sos"), x)
def air(x, f, db): return x + (10 ** (db / 20) - 1) * high(x, f, 1)      # f보다 높은 소리를 조금 밝게


class Track:
    """late와 soft는 사람 손의 흔들림: 음마다 몇 밀리초 이르거나 늦고, 조금 세거나 여리다. 악보에는 적지 않는다."""
    def __init__(self, late=0.0, soft=0.0): self.x, self.notes, self.late, self.soft = np.zeros(LEN + 2 * SR), [], late, soft

    def add(self, bar, beat, s, g=1.0, m=None, d=.25):
        """m과 d를 주면 악보에도 적는다(화면의 음표가 된다)."""
        i = max(0, int(round(((bar * 4 + beat) * BEAT + rng.normal(0, self.late)) * SR))); g *= 1 + float(np.clip(rng.normal(0, self.soft), -.3, .3)); s = s[:max(0, len(self.x) - i)]; self.x[i:i + len(s)] += g * s
        if m is not None: self.notes.append((round((bar * 4 + beat) * BEAT, 3), m, round(d * BEAT, 3)))


def saw(f, n, k=28, bright=1.0):
    """f는 숫자이거나 순간마다의 높이. 위쪽 배음은 잘라 낸다."""
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(f, n)) / SR; top = float(np.max(f))
    return sum(np.sin(j * ph) / j ** (1 + .5 * (1 - bright)) for j in range(1, k + 1) if j * top < SR * .45)


def string(m, d, damp=.996, tone=.5):
    """뜯는 줄(카플러스-스트롱)."""
    f = hz(m); p = SR / f - .5; n = int(d * SR); k = int(p); frac = p - k
    ex = np.zeros(n); burst = rng.uniform(-1, 1, k + 1); ex[:k + 1] = low(burst, 1500 + 9000 * tone, 1)
    b = np.zeros(k + 3); b[0] = 1; a = np.zeros(k + 3); a[0] = 1
    a[k] -= damp * .5 * (1 - frac); a[k + 1] -= damp * .5; a[k + 2] -= damp * .5 * frac
    return lfilter([1.0], a, ex)


def room(x, d=.32, wet=.16):
    ir = rng.normal(size=int(d * SR)) * np.exp(-np.linspace(0, 6.5, int(d * SR))); ir = low(high(ir, 250), 5200); ir /= np.sqrt((ir ** 2).sum())
    return x + wet * fftconvolve(x, ir)[:len(x)]


# ---- 악기 열 ----
def whistle():
    t = Track(.006, .07); prev = None
    for b, notes in enumerate(TUNE):
        for beat, m, d in notes:
            n = int((d * BEAT + .05) * SR); tt = np.arange(n) / SR; f = np.full(n, hz(m))
            if prev: g = np.exp(-tt / .018); f = f * (1 - g) + hz(prev) * g
            f = f * (1 + .0055 * np.sin(2 * np.pi * 5.6 * tt) * np.clip((tt - .12) / .2, 0, 1))
            ph = 2 * np.pi * np.cumsum(f) / SR
            s = np.sin(ph) + .07 * np.sin(2 * ph) + .02 * np.sin(3 * ph) + .05 * band(rng.normal(size=n), hz(m) * .8, min(hz(m) * 1.3, 9000))
            t.add(b, beat, s * adsr(n, .028, .06), .5 * (1.0 if beat in (0, 2) else .9), m, d); prev = m
    return room(t.x, .5, .28), t.notes


def piano():
    t = Track(.005, .1)
    def note(m, d):
        tt = T(d); f = hz(m); s = np.zeros(len(tt))
        for j in range(1, 10):
            fj = f * j * np.sqrt(1 + .0005 * j * j)
            if fj < 9000: s += np.sin(2 * np.pi * fj * tt + j) / j ** 1.25 * (.75 * np.exp(-tt * (1.6 + .9 * j)) + .25 * np.exp(-tt * (.6 + .3 * j)))
        s += .25 * band(rng.normal(size=len(tt)), 900, 3500) * np.exp(-tt * 130)
        return s * adsr(len(tt), .002, .05)
    for b, c in enumerate(BARS):
        root, tri = CHORD[c]; last = b == len(BARS) - 1
        for beat, d, g in ([(0, 3.8, 1)] if last else [(0, 1.3, 1), (1.5, .8, .8), (2.5, 1.2, .9)]):
            for i, m in enumerate(tri): t.add(b, beat + .006 * i, note(m, d * BEAT + .15), .2 * g, m, d)
            t.add(b, beat, note(root + 12 if root < 45 else root, d * BEAT + .15), .16 * g, root + 12 if root < 45 else root, d)
    return room(air(high(t.x, 100, 1), 2400, 5)), t.notes


def arp():
    t = Track(.001, .14); pat = (0, 1, 2, 3, 2, 1, 2, 3, 0, 1, 2, 3, 4, 3, 2, 1)
    for b, c in enumerate(BARS):
        tri = CHORD[c][1]; ns = [m + 12 for m in tri] + [tri[0] + 24, tri[1] + 24]
        if b == len(BARS) - 1: seq = [(i, ns[min(i, 4)]) for i in range(6)]
        else: seq = [(i, ns[pat[i]]) for i in range(16)]
        for i, m in seq:
            n = int(.17 * SR); tt = np.arange(n) / SR; ph = 2 * np.pi * hz(m) * tt
            s = sum(np.sin(j * ph) * np.sin(np.pi * j * .25) / j for j in range(1, 14) if j * hz(m) < 12000)
            t.add(b, i / 4, low(s, 3600) * np.exp(-tt * 17) * adsr(n, .003, .02), .34 * (1 if i % 4 == 0 else .72), m, .2)
    return room(t.x, .4, .22), t.notes


SHAPE = {"C": (48, 52, 55, 60, 64), "G/B": (47, 50, 55, 59, 67), "G": (43, 47, 50, 55, 59, 67), "Am": (45, 52, 57, 60, 64), "Em": (40, 47, 52, 55, 59, 64), "F": (41, 48, 53, 57, 60, 65)}


def guitar():
    t = Track(.003, .13); cache = {}
    def pluck(m, up):
        k = (m, up)
        if k not in cache: cache[k] = string(m, 1.5, .9945, .75 if up else .55)
        return cache[k]
    strum = [(0, 0, 1), (1, 0, .8), (1.5, 1, .62), (2.5, 1, .7), (3, 0, .85), (3.5, 1, .6)]
    for b, c in enumerate(BARS):
        hits = [(0, 0, 1)] if b == len(BARS) - 1 else strum
        for h, (beat, up, g) in enumerate(hits):
            nxt = hits[h + 1][0] if h + 1 < len(hits) else 4
            notes = SHAPE[c][::-1][:4] if up else SHAPE[c]
            for i, m in enumerate(notes):
                d = (nxt - beat) * BEAT - .013 * i + .02; n = int(max(.08, d) * SR); s = pluck(m, up)[:n] * adsr(min(n, int(1.5 * SR)), .001, .03)
                t.add(b, beat + .024 * i, s, .3 * g, m, .42)
    x = high(t.x, 120); return room(air(x + .25 * band(x, 180, 420), 2400, 4), .3, .14), t.notes


def marimba():
    t = Track(.007, .13); pats = [((.5, 2), (1, 1), (2.5, 2), (3, 0), (3.5, 1)), ((0, 0), (.5, 1), (1.5, 2), (2.5, 1), (3, 2))]
    def note(m):
        tt = T(.7); f = hz(m)
        return np.sin(2 * np.pi * f * tt) * np.exp(-tt * 6.5) + .34 * np.sin(2 * np.pi * f * 3.93 * tt) * np.exp(-tt * 19) + .1 * np.sin(2 * np.pi * f * 9.2 * tt) * np.exp(-tt * 48)
    for b, c in enumerate(BARS):
        tri = CHORD[c][1]
        for beat, i in (((0, 0), (.25, 1), (.5, 2), (.75, 0)) if b == len(BARS) - 1 else pats[b % 2]):
            t.add(b, beat, note(tri[i] + 12 + (12 if b == len(BARS) - 1 and beat == .75 else 0)), .42, tri[i] + 12, .34)
            if b % 4 == 3 and beat >= 2.5: t.add(b, beat + .25, note(tri[(i + 1) % 3] + 12), .3, tri[(i + 1) % 3] + 12, .2)
    return room(air(t.x, 2200, 5), .35, .2), t.notes


def strings():
    t = Track(); n = int(2.12 * SR)
    for b, c in enumerate(BARS):
        for m in CHORD[c][1]:
            s = sum(saw(hz(m) * (1 + d), n, 16) for d in (-.0032, .0008, .0037)); t.add(b, 0, s * adsr(n, .16, .16), .055, m, 3.9)
        s = saw(hz(CHORD[c][1][2] + 12), n, 10); t.add(b, 0, s * adsr(n, .22, .2), .035, CHORD[c][1][2] + 12, 3.9)
    return room(air(high(low(t.x, 3800, 1), 230), 1800, 4), .7, .3), t.notes


def choir():
    t = Track(); F = {"u": ((320, 90, 1), (800, 110, .35), (2300, 200, .06)), "a": ((760, 120, 1), (1180, 130, .6), (2500, 220, .16))}
    n = int(2.1 * SR); tt = np.arange(n) / SR
    for b, c in enumerate(BARS):
        src = np.zeros(n)
        for v, m in enumerate((CHORD[c][1][1], CHORD[c][1][2], CHORD[c][1][0] + 12)):
            for k in range(2):
                f = hz(m) * (1 + (.004 * k - .002)) * (1 + .006 * np.sin(2 * np.pi * (5.1 + .3 * v + .2 * k) * tt + v + k)); src += saw(f, n, 24, .6)
        src += .35 * rng.normal(size=n)
        s = sum(g * band(src, fc - bw, fc + bw) for fc, bw, g in F["a" if 8 <= b <= 11 else "u"])
        t.add(b, 0, s * adsr(n, .09, .12), .2)
        t.notes += [(b * 4 * BEAT, m, 1.94) for m in (CHORD[c][1][1], CHORD[c][1][2], CHORD[c][1][0] + 12)]
    return room(air(high(t.x, 240), 2200, 5), .8, .35), t.notes


def trumpet():
    t = Track(.008, .08)
    def note(m, d):
        n = int(d * SR); tt = np.arange(n) / SR; f = hz(m) * (1 + .004 * np.sin(2 * np.pi * 5.3 * tt) * np.clip((tt - .18) / .2, 0, 1)) * (1 - .03 * np.exp(-tt / .018))
        ph = 2 * np.pi * np.cumsum(f) / SR; e = adsr(n, .035, .06) * (.8 + .2 * np.exp(-tt * 9))
        return sum(np.sin(j * ph) * (.9 ** j) * e ** (1 + j * .16) for j in range(1, 15) if j * hz(m) < 11000) * .4
    for b, c in enumerate(BARS):
        tri = CHORD[c][1]
        if b == len(BARS) - 1: seq = [(0, 79, 3.4)]
        elif b % 4 == 3: seq = [(1.5, tri[1] + 12, .4), (2, tri[2] + 12, .9), (3, tri[1] + 12, .45), (3.5, tri[2] + 12, .45)]
        elif 8 <= b <= 11: seq = [(0, tri[2], 1.8), (2, tri[1] + 12 if tri[1] < 64 else tri[1], 1.8)]
        else: seq = [(1.5, tri[2], .4), (2, tri[2], .85), (3.5, tri[1], .42)]
        for beat, m, d in seq: t.add(b, beat, note(m, d * BEAT), .3, m, d)
    return room(low(t.x, 6500, 1), .45, .22), t.notes


def drums():
    t = Track(.002, .1)
    def kick():
        tt = T(.28); return np.sin(2 * np.pi * (48 * tt + 62 * (1 - np.exp(-tt * 34)) / 34)) * np.exp(-tt * 12) + .2 * high(rng.normal(size=len(tt)), 2500) * np.exp(-tt * 300)
    def clap():
        tt = T(.2); x = band(rng.normal(size=len(tt)), 900, 4200); e = sum(np.exp(-np.clip(tt - d, 0, None) * 160) * (tt >= d) for d in (0, .011, .021)) + 1.5 * np.exp(-np.clip(tt - .03, 0, None) * 30) * (tt >= .03); return x * e * .7
    def hat(d): tt = T(d); return high(rng.normal(size=len(tt)), 7000) * np.exp(-tt * (90 if d < .1 else 22))
    for b in range(len(BARS)):
        if b == len(BARS) - 1: t.add(b, 0, kick(), 1.0, 0, .3); t.add(b, 0, hat(.3), .3, 2, .6); continue
        for beat, g in ((0, 1), (2, .9), (2.5, .55)): t.add(b, beat, kick(), .95 * g, 0, .3)
        for beat in (1, 3): t.add(b, beat, clap(), .8, 1, .24)
        for i in range(8): t.add(b, i / 2, hat(.07), .3 if i % 2 else .2, 2, .14)
        if b % 4 == 3:
            for i, bt in enumerate((3.25, 3.5, 3.75)): t.add(b, bt, clap(), .32 + .12 * i, 1, .16)
    return room(t.x, .25, .1), t.notes


def bass():
    t = Track(.004, .07)
    def note(m, d):
        n = int(d * SR); s = string(m, d + .02, .9975, .2)[:n]; tt = np.arange(n) / SR
        return (low(s, 900) * 1.5 + .55 * np.sin(2 * np.pi * hz(m) * tt) * np.exp(-tt * 2.2)) * adsr(n, .003, .03)
    for b, c in enumerate(BARS):
        r = CHORD[c][0]; r = r - 12 if r > 45 else r; nxt = CHORD[BARS[b + 1]][0] if b + 1 < len(BARS) else r; nxt = nxt - 12 if nxt > 45 else nxt
        seq = [(0, r, 3.4)] if b == len(BARS) - 1 else [(0, r, 1.4), (1.5, r, .45), (2, r + 7, .95), (3, r + 12 if r < 40 else r, .45), (3.5, nxt + (2 if nxt < r else -1), .45)]
        for beat, m, d in seq: t.add(b, beat, note(m, d * BEAT), .8, m, d)
    return high(t.x, 32), t.notes


BAND = [("휘파람", whistle, -14.5), ("피아노", piano, -19), ("신시사이저", arp, -20.5), ("기타", guitar, -20), ("마림바", marimba, -19), ("현악", strings, -20), ("합창", choir, -18.5), ("트럼펫", trumpet, -18.5), ("드럼", drums, -17.5), ("베이스", bass, -17)]


def stems():
    """[(이름, 소리, 음표)] 서로의 크기를 맞춘 것. 다 더해도 넘치지 않는다."""
    out = []
    for name, make, db in BAND:
        x, notes = make(); x = x[:LEN]; x[-int(.35 * SR):] *= np.linspace(1, 0, int(.35 * SR)) ** 1.5
        loud = np.sqrt(np.mean(np.sort(x ** 2)[-len(x) // 2:])); out.append((name, x * 10 ** (db / 20) / loud, notes))
    top = np.abs(sum(x for _, x, _ in out)).max()
    return [(n, x * .92 / top, k) for n, x, k in out]


def bake(file, x, rate="56k"):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", rate, "-ar", "32000", str(OUT / file)], input=pcm, check=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    score, all_ = [], stems()
    for i, (name, x, notes) in enumerate(all_, 1):
        lo, hi = min(m for _, m, _ in notes), max(m for _, m, _ in notes)
        score.append({"name": name, "notes": [[t, round((m - lo) / max(1, hi - lo), 3), d] for t, m, d in notes if t < 30]})
        bake(f"{i}.mp3", x)
        print(i, name, f"{(OUT / f'{i}.mp3').stat().st_size // 1024}KB", f"rms {20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9):.1f}dB", len(notes), "음")
    bake("0.mp3", sum(x for _, x, _ in all_[1:]), "80k")      # 휘파람만 뺀 나머지 아홉. 서비스 쪽에서 쓴다
    # 화면에 그릴 음표: [몇 초, 높이 0~1, 길이 초]
    (pathlib.Path(__file__).parent / "data" / "score.json").write_text("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in score) + "\n]\n", encoding="utf-8")
