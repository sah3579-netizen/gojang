// 실이니까 튕기면 소리가 난다. 진짜 현처럼 짧을수록 높다. 높은 소리일수록 곧 세일이라, 눈을 감고도 무엇이 먼저인지 들린다
//   Pluck  날수를 소리로: 오늘 세일이면 가장 높은 음, 1년 뒤면 가장 낮은 음. 어떻게 훑어도 어울리게 다섯 음에 맞춘다
//   Harp   AI 1위 물건마다 실 한 줄씩, 참을 날 순서로 걸면 하프가 된다. 진짜 하프처럼 47줄. 손가락으로 훑으면 차례로 울리고, 줄자를 당기면 모든 실이 함께 짧아진다
const Pluck = (() => {
  const FIVE = [0, 2, 4, 7, 9], keep = {};
  let air = null, out = null, loud = false;
  const step = days => Math.round((1 - Math.min(1, Math.sqrt(Math.max(0, days) / 365))) * 19);      // 0(1년 뒤)부터 19(오늘)까지
  const hz = days => { const n = step(days); return 440 * 2 ** ((48 + 12 * Math.floor(n / 5) + FIVE[n % 5] - 69) / 12) };      // 도(130Hz)부터 네 옥타브
  // 휴대폰은 손을 대야 소리를 열어 준다. 실을 처음 튕길 때 연다
  const wake = () => { try { if (!air) { air = new (self.AudioContext || self.webkitAudioContext)(); out = air.createDynamicsCompressor(); out.threshold.value = -14; out.ratio.value = 6; const g = air.createGain(); g.gain.value = 1.3; out.connect(g).connect(air.destination) } if (air.state !== "running") air.resume() } catch {} };
  // 실 퉁기는 소리: 짧은 잡음 한 토막을 실 길이만큼 돌려 되울린다(카플러스와 스트롱의 방법). 소리 파일은 없다
  const string = (f, long) => {
    const soft = Math.max(.1, Math.min(.5, 118 / f + .05)), n = Math.round(air.sampleRate / f + soft), b = air.createBuffer(1, Math.round(air.sampleRate * long), air.sampleRate), d = b.getChannelData(0); let p = 0, top = 0;      // soft: 되울릴 때마다 무뎌지는 정도. 높은 음은 덜 무뎌져야 금방 꺼지지 않는다
    for (let i = 0; i < d.length; i++) d[i] = i < n ? p = p * .35 + (Math.random() * 2 - 1) * .65 : (d[i - n] * (1 - soft) + d[i - n + 1] * soft) * .9965;
    for (let i = 0; i < d.length; i++) top = Math.max(top, Math.abs(d[i]));
    for (let i = 0, z = d.length; i < z; i++) d[i] *= .9 / top * Math.min(1, (z - i) / 2400);      // 크기를 고르게 하고, 끝을 뚝 끊지 않는다
    return b;
  };
  const sound = (f, long = 1.3, much = .7) => { try { wake(); if (!air) return; const s = air.createBufferSource(), g = air.createGain(); s.buffer = keep[f + "/" + long] ||= string(f, long); g.gain.value = much; s.connect(g).connect(out); s.start(); loud = true } catch {} };
  return { hz, step, wake, sound, play: (days, much) => sound(hz(days), days > 90 ? 1.9 : 1.3, much), on: () => loud };
})();
// items: 세일 날을 아는 물건 [{id, n: 이름, p: 세일 날짜들}], at(p, 날): 그날 남은 날수와 빛깔
const Harp = ({ box, T, items, open }) => {
  const W = When, still = matchMedia("(prefers-reduced-motion:reduce)").matches, c = box.querySelector("canvas"), g = c.getContext("2d"), name = box.querySelector(".hn"), css = getComputedStyle(document.documentElement), ink = css.getPropertyValue("--ink"), hue = { on: css.getPropertyValue("--red"), soon: css.getPropertyValue("--tape"), "": "#b9b4a8" };
  // 그날(T + d) 이 물건은: 세일 중이면 0일, 아니면 다음 세일까지. 그새 끝나고 다음을 모르면 실만 남는다
  const look = (i, d) => { const x = T + d, on = W.on(i.p, x), p = W.next(i.p, x); if (on) return { k: 0, c: "on", t: W.hang(on, x)[1] }; if (!p) return { k: null, c: "gone", t: "세일 끝" }; const [c, t] = W.hang(p, x); return { k: W.left(p, x), c: c === "on" ? "soon" : c, t } };
  const L = items.map(i => ({ ...i, ...look(i, 0), v: 0, a: 0 })).sort((a, b) => a.k - b.k || a.p[0][0] - b.p[0][0]); let d = 0, w = 0, h = 0, run = 0, me = -1, drag = null, lean = 0;
  const size = () => { const r = c.getBoundingClientRect(), z = Math.min(3, devicePixelRatio || 1); if (!r.width) return; w = r.width; h = r.height; c.width = w * z; c.height = h * z; g.setTransform(z, 0, 0, z, 0, 0); draw(performance.now()) };
  const tall = () => Math.min(26, w / L.length * 1.5), long = s => s.k === null ? h * .8 : 16 + Math.min(1, Math.sqrt(s.k / 365)) * (h - 24 - tall());
  // 실 한 줄: 위에 묶이고 끝에 가격표가 달렸다. 튕기면 떨고(a), 휴대폰을 기울이거나 화면을 넘기면 발처럼 함께 쏠린다(lean)
  const draw = now => {
    g.clearRect(0, 0, w, h); const gap = w / L.length, wide = Math.min(17, gap * .8), high = tall(), cut = wide * .28; let live = false; g.lineCap = "round";
    L.forEach((s, i) => {
      const x = (i + .5) * gap, y = long(s), t = (now - s.v) / 1e3, on = s.v && t < 1.2 && !still, a = on ? s.a * Math.exp(-t * 3.4) * Math.sin(t * (60 + Pluck.step(s.k ?? 365) * 5)) : 0, r = (lean * (.8 + .2 * Math.sin(i * 1.7)) + a * .5) * Math.PI / 180, X = x - Math.sin(r) * y, Y = Math.cos(r) * y; if (on) live = true;
      g.beginPath(); g.moveTo(x, 0); g.quadraticCurveTo((x + X) / 2 + a * 1.6, Y / 2, X, Y + high * .22); g.strokeStyle = ink; g.globalAlpha = s.k === null ? .25 : i === me ? 1 : .75; g.lineWidth = i === me ? 2 : 1.2; g.stroke(); g.globalAlpha = 1; if (s.k === null) return;
      g.save(); g.translate(X, Y); g.rotate(r); const z = i === me ? 1.35 : 1; g.scale(z, z); g.beginPath(); g.moveTo(-wide / 2 + cut, 0); g.lineTo(wide / 2 - cut, 0); g.lineTo(wide / 2, cut); g.lineTo(wide / 2, high); g.lineTo(-wide / 2, high); g.lineTo(-wide / 2, cut); g.closePath(); g.fillStyle = hue[s.c] || hue[""]; g.fill();
      g.beginPath(); g.arc(0, high * .22, Math.max(.8, wide * .11), 0, 7); g.fillStyle = "#fff"; g.fill(); g.restore();
    });
    run = live ? requestAnimationFrame(draw) : 0;
  };
  const go = () => { if (!run) run = requestAnimationFrame(draw) };
  // 한 줄 튕기기: 떨리고, 울리고, 무엇인지 적힌다
  const hit = (i, much = .7, quiet) => {
    const s = L[i]; if (!s) return; me = i; s.v = performance.now(); s.a = Math.min(9, 3 + long(s) / 30); if (!quiet && s.k !== null) Pluck.play(s.k, much); go();
    name.innerHTML = `<b>${See.E(s.n)}</b><em class="chip ${s.c === "gone" ? "no" : s.c}">${s.t}</em>`; name.href = open(s); box.setAttribute("aria-valuenow", i); box.setAttribute("aria-valuetext", `${s.n}, ${s.t}`);
  };
  const near = e => Math.max(0, Math.min(L.length - 1, Math.floor((e.clientX - c.getBoundingClientRect().left) / w * L.length)));
  // 빨리 훑으면 지나친 줄도 울린다. 한 번에 다 울리면 뭉개지니 여섯 줄까지만 고르게
  const sweep = (a, b) => { const n = Math.abs(b - a), q = Math.min(6, n); for (let i = 1; i <= q; i++) { const j = a + Math.round((b - a) * i / q); setTimeout(() => hit(j, .34), i * 9) } };
  c.addEventListener("pointerdown", e => { if (e.button) return; stop(); drag = near(e); hit(drag); try { c.setPointerCapture(e.pointerId) } catch {} });
  c.addEventListener("pointermove", e => { if (drag === null) return; const i = near(e); if (i !== drag) sweep(drag, i), drag = i });
  for (const x of ["pointerup", "pointercancel"]) c.addEventListener(x, () => { drag = null; Pluck.wake() });
  box.addEventListener("keydown", e => { const i = { ArrowRight: me + 1, ArrowLeft: me - 1, Home: 0, End: L.length - 1 }[e.key]; if (i !== undefined) e.preventDefault(), stop(), hit(Math.max(0, Math.min(L.length - 1, i))); else if (e.key === "Enter" && me >= 0) location.href = open(L[me]) });
  // 쭉 훑어 듣기: 오늘 세일하는 것(높은 소리)부터 가장 먼 것(낮은 소리)까지
  let play = 0; const stop = () => { clearInterval(play); play = 0 };
  const all = () => { stop(); Pluck.wake(); let i = 0; hit(0); play = setInterval(() => ++i < L.length ? hit(i, .34) : stop(), Math.max(18, 2600 / L.length)) };
  addEventListener("resize", size); size();
  const first = L.findIndex(s => s.c === "soon"); if (L.length) hit(Math.max(0, first), 0, true);
  // 줄자를 k일까지 당겼다. 다 감긴 실은 빨개지며 떨고, 손으로 당기는 중이면(ring) 가장 높은 음들로 울린다. 줄자를 죽 당기면 한 해의 세일이 오르골처럼 들린다
  const at = (k, ring) => {
    if (k === d) return; d = k; const now = performance.now(), up = []; for (const s of L) { const was = s.c; Object.assign(s, look(s, k)); if (s.c === "on" && was !== "on") s.v = now, s.a = 7, up.push(s) }
    if (ring && Pluck.on()) up.slice(0, 3).forEach((_, i) => setTimeout(() => Pluck.play(i * 4, .4), i * 45));
    if (me >= 0) { const s = L[me]; name.innerHTML = `<b>${See.E(s.n)}</b><em class="chip ${s.c === "gone" ? "no" : s.c}">${s.t}</em>` } go();
  };
  return { all, at, n: L.length, sway: a => { lean = a * .8; go() } };
};
if (typeof module !== "undefined") module.exports = Pluck;
