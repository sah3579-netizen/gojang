// 실에 매단 가격표. 이 서비스에서 처음 보는 것이 여기 있다(실을 가위로 끊는 것은 cut.js).
//   실 길이가 참을 날이다     이틀이면 가격표가 이름 바로 아래에, 반년이면 화면 끝에 매달린다(길이는 when.js의 far)
//   당기면 날이 지나간다      가격표를 왼쪽으로 당기면 실이 감긴다. 세일 날이 되면 이름에 닿으며 빨간 "세일 시작!"이 되고,
//                             큰 답도 "2일만 참아요" → "지금이 세일이에요" → "세일이 끝났어요"로 뒤집힌다. 놓으면 오늘로 풀린다
//   손끝으로도 센다          당기는 동안 하루가 지날 때마다 휴대폰이 한 번 톡 울린다(안드로이드). 이틀이면 두 번이다
//   튕기면 들린다            실을 톡 치면 떨면서 울린다. 짧을수록 높은 소리다(소리는 harp.js의 Pluck). 높은 소리가 먼저 세일한다
//   매달려 있으니 흔들린다    휴대폰을 기울이면 기운 쪽으로, 화면을 넘기면 넘긴 힘만큼 흔들리다 멎는다
const Thread = ({ rows: R, now: NOW, tag: TAG, list, big, D, T, max }) => {
  const W = When, { G } = See, still = matchMedia("(prefers-reduced-motion:reduce)").matches, day = k => k === 1 ? "하루" : `${k}일`;
  let w = 0, grab = null, spin = 0, loose = 0, first = 0, moved = false, pulled = false, there = 0, felt = 0;      // w: 감은 날수, pulled: 손으로 당긴 것인가
  const until = i => { const o = list()[i], p = o && See.next(o, D, T); return p ? Math.max(0, p[0] - T) : 0 };      // 그 이름의 세일까지 남은 날
  const wind = k => {
    const L = list(); w = Math.max(0, Math.min(max, k)); const k0 = Math.floor(w + 1e-6); R.classList.toggle("wind", w > 0 || !!grab); R.classList.add("still");
    if (grab && k0 !== felt && navigator.vibrate) navigator.vibrate(5); felt = k0;      // 하루가 지날 때마다 손끝에 한 번 톡
    [...R.children].forEach((li, i) => {
      const h = L[i] && See.hang(L[i], D, T, w), g = li.querySelector(".hg"), t = g.querySelector(".tg"); if (!h || h.c === "no") return;
      g.style.setProperty("--x", h.x.toFixed(4)); g.classList.toggle("long", h.x > .5); g.firstElementChild.firstElementChild.setAttribute("d", / d="([^"]+)/.exec(W.cord(h.x))[1]);
      const hit = h.t.endsWith("!"), c = `tg ${h.c}${hit ? " hit" : ""}`; if (t.textContent !== h.t) { t.textContent = h.t; if (hit && grab && navigator.vibrate) navigator.vibrate(18) } if (t.className !== c) t.className = c;
    });
    // 손으로 당긴 동안에는 큰 답도 그날의 답으로 바꾼다. 저절로 감아 보일 때는 답을 건드리지 않는다
    const at = pulled ? k0 : 0, b = TAG.querySelector(".big");
    if (at !== there && b) { const t = big(at), n = document.createElement("div"); n.innerHTML = See.big(t); n.firstChild.classList.add(t[0].startsWith("on") !== b.classList.contains("on") ? "flip" : "swap"); b.replaceWith(n.firstChild); there = at }
    NOW.hidden = w < .02; NOW.innerHTML = `${G(W.md(T + k0))} ${W.wd(T + k0)}<small>${k0 ? `${day(k0)} 뒤` : "오늘"}</small>`;
  };
  const roll = (to, ms, then) => { cancelAnimationFrame(spin); const a = w, t0 = performance.now(), f = t => { const u = Math.min(1, Math.max(0, (t - t0) / ms)); wind(a + (to - a) * (u < .5 ? 2 * u * u : 1 - 2 * (1 - u) ** 2)); if (u < 1) spin = requestAnimationFrame(f); else then?.() }; spin = requestAnimationFrame(f) };
  const stop = () => { cancelAnimationFrame(spin); clearTimeout(loose); clearTimeout(first) };
  R.addEventListener("pointerdown", e => {
    if (e.button || !e.isPrimary || R.classList.contains("snapped")) return; let i = [...R.children].indexOf(e.target.closest("li")); if (!until(i)) i = list().findIndex((_, n) => until(n)); if (i < 0) return;
    stop(); moved = false; const g = R.children[i].querySelector(".hg"); grab = { x: e.clientX, y: e.clientY, i, x0: W.far(until(i) - w), all: g.clientWidth - g.querySelector(".tg").offsetWidth };      // all: 실이 가장 길 때의 길이
  });
  R.addEventListener("pointermove", e => {
    if (!grab) return; const dx = e.clientX - grab.x; if (!moved) { if (Math.abs(dx) < 7 || Math.abs(dx) < Math.abs(e.clientY - grab.y)) return; moved = pulled = true; R.setPointerCapture(e.pointerId) }
    wind(until(grab.i) - W.days(Math.max(0, Math.min(1, grab.x0 + dx / grab.all))));      // 잡은 가격표가 손가락을 따라오도록, 실 길이에서 남은 날을 거꾸로 셈한다
  });
  for (const ev of ["pointerup", "pointercancel"]) R.addEventListener(ev, () => { if (!grab) return; grab = null; if (w) loose = setTimeout(() => roll(0, 520, () => pulled = false), 1100) });
  // 튕기기: 실이 떨리고, 남은 날만큼의 높이로 운다. 날짜를 모르는 것은 소리가 없다
  const twang = i => {
    const li = R.children[i], path = li && li.querySelector(".st path"), k = until(i); if (!path || R.classList.contains("snapped") || !list()[i] || !See.next(list()[i], D, T)) return;
    Pluck.play(Math.max(0, k - w)); if (navigator.vibrate) navigator.vibrate(12); if (still) return;
    const g = li.querySelector(".hg"), tg = g.querySelector(".tg"), t0 = path.t0 = performance.now();
    const f = now => {      // 실은 위아래로, 가격표는 좌우로 떤다. 또 튕기면 앞의 떨림은 그만두고, 당기는 중이면 그 길이를 따른다
      if (path.t0 !== t0) return; const d = / d="([^"]+)/.exec(W.cord(+g.style.getPropertyValue("--x")))[1], m = d.match(/[\d.]+/g).map(Number), t = Math.max(0, now - t0) / 1e3, a = t < 1 && !grab ? 17 * Math.exp(-t * 3.8) * Math.cos(t * 78) : 0;
      if (!a) { path.setAttribute("d", d); return tg.style.removeProperty("--sway") }
      path.setAttribute("d", `M${m[0]} 0C${m[2]} ${m[3] + a} ${m[4]} ${m[5] + a * .8} 100 18`); tg.style.setProperty("--sway", (a * .3).toFixed(2)); requestAnimationFrame(f);
    }; requestAnimationFrame(f);
  };
  R.addEventListener("click", e => { if (!moved && !e.target.closest("a,button")) twang([...R.children].indexOf(e.target.closest("li"))) });
  R.addEventListener("click", e => { if (moved) e.preventDefault(), e.stopPropagation(), moved = false }, true);
  R.addEventListener("dragstart", e => e.preventDefault());
  return {
    halt: () => { stop(); grab = null; pulled = false; w = there = 0; NOW.hidden = true },
    unwind: () => { stop(); grab = null; pulled = false; if (w) w = 0, R.h = "", NOW.hidden = true; there = 0; R.classList.remove("wind", "still", "snapped") },
    // 처음 열면 한 번 저절로 감아 보인다: 오늘에서 1위의 세일 날까지 갔다가 돌아온다
    demo: () => { const k = until(0); if (still || !k || k > 30 || document.hidden) return; first = setTimeout(() => roll(k, 420 + k * 70, () => loose = setTimeout(() => roll(0, 520), 1300)), 1900) },
  };
};
// 흔들림: 진자 하나를 모든 가격표가 같이 쓴다. a는 기운 각도, v는 빠르기, lean은 휴대폰이 기운 만큼. 멎으면 셈도 멈춘다
const Sway = boxes => {
  if (matchMedia("(prefers-reduced-motion:reduce)").matches) return;
  const lim = (x, m) => Math.max(-m, Math.min(m, x)), put = x => { for (const b of boxes) b.style.setProperty("--sway", x) };
  let a = 0, v = 0, lean = 0, run = 0, t0 = 0, y = scrollY;
  const step = t => {
    const dt = Math.min(.032, Math.max(.004, (t - t0) / 1e3)); t0 = t; v += ((lean - a) * 62 - v * 3.4) * dt; a = lim(a + v * dt, 12);
    const go = Math.abs(v) + Math.abs(a - lean) * 6 > .6; if (!go) a = lean, v = 0; put(a.toFixed(2)); run = go ? requestAnimationFrame(step) : 0;
  };
  const push = () => { if (!run) t0 = performance.now(), run = requestAnimationFrame(step) };
  addEventListener("scroll", () => { const d = scrollY - y; y = scrollY; if (d) v = lim(v + d * .9, 42), push() }, { passive: true });
  // 중력이 화면의 어느 쪽인가. 휴대폰을 눕혀 두면 기울기를 알 수 없으니 바로 매달린 것으로 본다. 아이폰은 허락 창을 띄워야 해서 묻지 않고 넘김만 쓴다
  addEventListener("devicemotion", e => { const g = e.accelerationIncludingGravity; if (!g || g.x === null) return; const n = Math.hypot(g.x, g.y) < 2.5 ? 0 : lim(Math.atan2(g.x, g.y) * 57.3 * .4, 9); if (Math.abs(n - lean) > .5) lean = n, push() });
};
