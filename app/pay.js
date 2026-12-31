// 결제하는 척: 휴대폰을 결제기에 대듯 앞으로 쓱 내밀면, 실이 팽팽해지며 휴대폰을 붙잡는다. "잠깐! 2주쯤 참아요"
//   느끼기  쓱 나갔다가 멈추는 움직임 한 번을 움직임 센서로 알아본다(feel). 센서가 없는 기기에서는 가격표를 결제기로 밀어 올린다
//           단추를 누르지 않고 답을 보다가 그대로 내밀어도 붙잡는다(ambush). 이때는 더 세게 내민 것만 본다
//   붙잡기  세일 전이면 실 길이보다 멀리 못 간다. 가격표가 튕겨 돌아오고, 손에는 진동이, 귀에는 실 퉁기는 소리와 목소리가 온다
//   보내기  지금이 세일이거나 기다릴 세일이 없으면 붙잡지 않는다. 가격표가 결제기에 닿고 "사도 돼요"
const Pay = ({ box: B, stage: S, card: C, rope: R, word: H, note: N, tag, later }) => {
  const still = matchMedia("(prefers-reduced-motion:reduce)").matches, LONG = 104, NEAR = 150;      // LONG: 실이 다 펴지는 거리, NEAR: 결제기까지의 거리
  let y = 0, v = 0, goal = 0, out = false, run = 0, t0 = 0, drag = null, done = 0, t = null, wait = false;      // out: 휴대폰이 나가고 있는 동안
  // 실: 느슨하면 늘어지고, 다 당기면 곧은 줄이 된다
  const draw = () => {
    C.style.transform = `translateY(${y}px)`; if (!wait) return R.setAttribute("d", "");
    const x = C.offsetLeft + 27, top = C.offsetTop + C.offsetHeight / 2 + y, low = S.clientHeight + 6, h = low - top, s = Math.max(0, 1 + y / LONG); R.setAttribute("d", `M${x} ${top}C${x - 34 * s} ${top + h * .4} ${x + 44 * s} ${low - h * .35} ${x + 6} ${low}`);
  };
  const step = now => {
    const dt = Math.min(.03, (now - t0) / 1e3 || .016); t0 = now;
    if (out) { y -= 1500 * dt; if (wait ? y <= -LONG : y <= -NEAR) wait ? stop() : pass() }
    else if (!drag) v += ((goal - y) * 210 - v * 13) * dt, y += v * dt;
    draw(); run = Math.abs(v) + Math.abs(y - goal) > .6 || drag || out ? requestAnimationFrame(step) : (y = goal, v = 0, draw(), 0);
  };
  const go = () => { if (!run) t0 = performance.now(), run = requestAnimationFrame(step) };
  // ---------- 소리: 실 퉁기는 소리는 harp.js의 Pluck, 말은 휴대폰의 목소리로 한다 ----------
  const wake = () => { try { Pluck.wake(); speechSynthesis.speak(new SpeechSynthesisUtterance("")) } catch {} };      // 휴대폰은 단추를 누른 때에만 소리를 열어 준다
  const speak = text => { try { const u = new SpeechSynthesisUtterance(text); u.lang = "ko-KR"; u.rate = 1.12; speechSynthesis.cancel(); speechSynthesis.speak(u) } catch {} };
  // ---------- 내밀었다: 붙잡거나 보낸다 ----------
  const show = (a, ok) => { H.textContent = a; H.hidden = false; H.classList.remove("pop"); void H.offsetWidth; H.classList.add("pop"); N.textContent = ok ? `붙잡지 않을게요. ${t[0].startsWith("on") ? "지금 사도 세일을 놓치지 않아요." : "기다릴 만한 세일이 없어요."}` : t[0].includes("long") ? `${t[3].split(". ")[0]}. 오늘 사면 세일을 놓쳐요.` : `오늘 사면 ${t[1].replace(/만$/, "")} 차이로 세일을 놓쳐요.`; B.classList.add("done"); B.classList.toggle("ok", ok); later(wait) };
  const stop = () => { y = -LONG; v = 1150; out = false; drag = null; navigator.vibrate?.([70, 40, 190]); Pluck.sound(98, .9); speak(`잠깐! ${t[1]} ${t[2]}.`); show("잠깐!", false) };
  const pass = () => { goal = -NEAR; v = 0; out = false; drag = null; navigator.vibrate?.(24); Pluck.sound(880, .5); speak(t[0].startsWith("on") ? "지금이 세일이에요. 사도 돼요." : "그냥 사도 돼요."); show("사도 돼요", true) };
  const push = () => { const now = performance.now(); if (!B.open || !t || now - done < 1500) return; done = now; if (still) return wait ? stop() : pass(); drag = null; goal = 0; out = true; go() };
  // ---------- 느끼기 ----------
  const felt = Pay.feel(); let g = null;
  const jerk = e => {      // 중력을 뺀 움직임. 중력이 섞여 오는 기기에서는 천천히 변하는 것을 중력으로 보고 뺀다
    const a = e.acceleration; if (a && a.x !== null) return a; const r = e.accelerationIncludingGravity; if (!r || r.x === null) return null;
    g = g ? { x: g.x * .9 + r.x * .1, y: g.y * .9 + r.y * .1, z: g.z * .9 + r.z * .1 } : r; return { x: r.x - g.x, y: r.y - g.y, z: r.z - g.z };
  };
  const move = e => { const a = jerk(e); if (a && felt(a.x, a.y, a.z, performance.now())) push() };
  // 답을 보다가 그대로 결제기에 내밀었다: 화면을 만지지 않은 지 1초가 넘었을 때, 1분에 한 번만
  const bold = Pay.feel(8, 5); let touched = 0, last = -6e4;
  for (const x of ["pointerdown", "pointerup", "scroll"]) addEventListener(x, () => touched = performance.now(), { passive: true, capture: true });
  const ambush = e => {
    if (B.open || document.hidden || document.querySelector("dialog[open]") || document.activeElement?.tagName === "TEXTAREA") return; const a = jerk(e), now = performance.now(); if (!a || !bold(a.x, a.y, a.z, now) || now - touched < 1000 || now - last < 6e4) return;
    last = now; open(true).then(() => push());
  };
  addEventListener("devicemotion", ambush);
  C.addEventListener("pointerdown", e => { if (e.button) return; drag = { y: e.clientY - y, id: e.pointerId }; C.setPointerCapture(e.pointerId); go() });
  C.addEventListener("pointermove", e => { if (!drag) return; y = Math.min(30, e.clientY - drag.y); if (wait ? y < -LONG : y < -NEAR) done = performance.now(), wait ? stop() : pass() });
  for (const x of ["pointerup", "pointercancel"]) C.addEventListener(x, () => { if (drag && x === "pointerup" && Math.abs(y) < 5) push(); drag = null });      // 밀지 않고 누르기만 해도 내민 것으로 본다
  C.addEventListener("keydown", e => { if (/^(?:Enter| |ArrowUp)$/.test(e.key)) e.preventDefault(), push() });
  B.addEventListener("close", () => { removeEventListener("devicemotion", move); self.speechSynthesis?.cancel() });
  const open = async caught => {
    t = tag(); wait = t[0].startsWith("soon"); C.innerHTML = See.big([t[0], t[1], t[2], t[3].split(". ")[0]]); H.hidden = true; B.classList.remove("done", "ok"); N.textContent = Pay.how; y = v = goal = 0; done = -9999; B.showModal(); if (caught) document.activeElement?.blur(); draw(); wake();
    if (!caught) try { await self.DeviceMotionEvent?.requestPermission?.() } catch {}      // 아이폰은 물어보고 나서야 움직임을 알려 준다
    removeEventListener("devicemotion", move); addEventListener("devicemotion", move);
  };
  return () => open();
};
Pay.how = "휴대폰을 결제기에 대듯 앞으로 쓱 내밀어 보세요. 가격표를 밀어 올려도 돼요.";
// 쓱 내밀기 한 번: 한쪽으로 나갔다가(4.2 넘게) 반 초 안에 거꾸로 멈춘다(2.8 넘게). 걷거나 만지작거리는 것은 그만큼 세지 않다
Pay.feel = (out = 4.2, back = 2.8) => {
  let p = null, last = -9999;
  return (x, y, z, t) => {
    const m = Math.hypot(x, y, z); if (p && t - p.t > 500) p = null;
    if (p && m > back && t - p.t > 30 && (x * p.x + y * p.y + z * p.z) / (m * p.m) < -.5) { p = null; if (t - last < 1200) return false; last = t; return true }
    if (m > out && (!p || m > p.m)) p = { x, y, z, m, t };
    return false;
  };
};
if (typeof module !== "undefined") module.exports = Pay;
