// 기다리는 중: 알림을 받은 물건이 맨 위 한 줄에 모인다. 이 사이트를 다시 여는 까닭이 여기 있다.
//   열 때마다 실이 짧아져 있고, 지난번보다 며칠 짧아졌는지 적는다
//   그날이 오면 줄이 빨개지며 "9일 참기 성공". 누르면 큰 가격표도, 단톡방에 보낼 그림과 글도 그 말이 된다
//   하나를 사고 나도 다음 물건이 기다리고 있다. 목록은 이 기기에만 남는다
const Waits = ({ box, S, T, bar: B }) => {
  const W = When, { E } = See, day = k => k === 1 ? "하루" : `${k}일`, json = k => { try { return JSON.parse(box.get(k)) } catch { return null } };
  const all = () => (json("wait") || []).filter(o => o.say && S[o.sale]);
  // 지난번에 연 날. 같은 날 또 열면 그대로다
  let seen = json("seen") || {}; if (seen.now !== T) seen = { was: seen.now ?? null, now: T }, box.set("seen", JSON.stringify(seen));
  // 세일이 시작하기 전부터 기다렸고 지금 그 세일이 한창이면, 참은 날수
  const won = o => { const p = o && S[o.sale] && W.on(S[o.sale].p, T); return p && o.t && o.t < p[0] ? p[0] - o.t : 0 };
  const draw = () => {
    const L = all().map(o => [o, W.next(S[o.sale].p, T)]).filter(x => x[1]).sort((a, b) => a[1][0] - b[1][0]);
    if (B.hidden = !L.length) return;
    const [o, p] = L[0], n = W.left(p, T), [k, t] = W.hang(p, T), ok = won(o), gone = !ok && n && seen.was !== null && seen.was < T && (o.t ?? T) <= seen.was ? T - seen.was : 0;
    const say = ok ? `${day(ok)} 참기 성공` : gone ? `지난번보다 ${day(gone)} 짧아졌어요` : `기다리는 중${L.length > 1 ? ` ${L.length}가지` : ""}`;
    B.classList.toggle("won", !!ok); B.innerHTML = `<span><small>${say}</small>${E(o.say)}</span><span class="hg" style="--x:${W.far(n + gone).toFixed(3)}">${W.cord(W.far(n))}<em class="tg ${k}">${t}</em></span>`;
    if (gone) setTimeout(() => B.querySelector(".hg")?.style.setProperty("--x", W.far(n).toFixed(3)), 700);      // 지난번 길이에서 오늘 길이로
  };
  draw();
  return { all, won, day, draw, add: L => { const old = all(); box.set("wait", JSON.stringify([...L.map(({ top, ...o }) => ({ ...o, t: old.find(x => x.say === o.say)?.t ?? T })), ...old.filter(o => !L.some(x => x.say === o.say))].slice(0, 12))); draw() } };
};
