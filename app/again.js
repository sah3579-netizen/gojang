// 다시 여는 까닭이 모두 여기 있다. 답으로 나온 물건을 걸이에 걸어 두면(add), 다음에 열 때마다
//   1. 실이 짧아져 있다                    "지난번보다 4일 짧아졌어요"            shorter
//   2. 새 주의 AI 추천으로 다시 견준다         "그새 스마트워치 1위가 바뀌었어요"      fresh
//   3. "1월 중순 무렵"이던 날이 알려졌다        "세일 날이 알려졌어요: 1월 14일"          known
//   4. 그날이 오면 가격표가 빨개진다          "9일 참기 성공"                    won
// 걸어 둔 것은 이 기기에만 남는다(localStorage의 "wait"). 로그인도, 보내는 것도 없다
const Again = ({ box, D, T, bar: B, hook: H, book }) => {
  const W = When, { E } = See, S = D.sales, day = Again.day, json = k => { try { return JSON.parse(box.get(k)) } catch { return null } };
  const all = () => (json("wait") || []).filter(o => o.say && S[o.sale]), save = L => box.set("wait", L.length ? JSON.stringify(L.slice(0, 12)) : null), top = o => self.NAMES && o.item && book().find(n => n.item === o.item && n.no === 1);
  // 걸어 두기: 처음 건 날(t)과 그때의 1위(first)도 같이 적어 둔다. 하나를 사고 나도 다음 물건이 기다리고 있다
  const add = L => { const old = all(); save([...L.map(({ top: _, ...o }) => { const x = old.find(x => x.say === o.say); return { ...o, t: x?.t ?? T, first: x?.first ?? top(o)?.slug, wide: x?.wide ?? W.next(S[o.sale].p, T)?.[2] === "무렵" } }), ...old.filter(o => !L.some(x => x.say === o.say))]); draw() };
  const drop = say => { save(all().filter(o => o.say !== say)); draw() };
  // 1. 지난번에 연 날(was)부터 오늘까지 며칠 짧아졌나. 같은 날 또 열면 그대로다
  let seen = json("seen") || {}; if (seen.now !== T) seen = { was: seen.now ?? null, now: T }, box.set("seen", JSON.stringify(seen));
  const shorter = (o, p) => p[0] > T && seen.was !== null && seen.was < T && (o.t ?? T) <= seen.was ? T - seen.was : 0;
  // 2. 걸어 둘 때와 지금, GenRank.com의 그 물건 추천이 달라졌나
  const fresh = o => { const a = top(o), me = a && book().find(n => n.item === o.item && n.slug === o.slug), to = (n, t) => `<a href="${See.GR}/e/${encodeURIComponent(n.slug)}">${E(t)}</a>`, t = D.things[o.item];
    return !a || !o.slug ? "" : o.first && a.slug !== o.first ? `그새 ${E(t)} 1위가 바뀌었어요: ${to(a, a.name)}` : me && me.no !== o.no ? `${to(o, `GenRank ${t}`)} ${o.no}위에서 ${me.no}위로 바뀌었어요` : `${to(o, `GenRank ${t} ${me ? me.no : o.no}위`)} 그대로예요` };
  // 3. 걸어 둔 뒤에 날짜가 알려졌나
  const known = (o, p) => o.wide && p[2] !== "무렵" ? `세일 날이 알려졌어요: ${W.md(p[0])}` : "";
  // 4. 세일이 시작하기 전부터 기다렸고 지금 그 세일이 한창이면, 참은 날수
  const won = o => { const p = o && S[o.sale] && W.on(S[o.sale].p, T); return p && o.t && o.t < p[0] ? p[0] - o.t : 0 };
  const draw = () => {
    const L = all().map(o => [o, W.next(S[o.sale].p, T)]).filter(x => x[1]).sort((a, b) => a[1][0] - b[1][0]);
    const say = (o, p) => { const w = won(o), n = shorter(o, p); return w ? `${day(w)} 참기 성공` : n ? `지난번보다 ${day(n)} 짧아졌어요` : "" };
    // 걸이: 걸어 둔 것 모두. 처음에는 지난번 길이였다가 오늘 길이로 줄어든다
    H.hung.innerHTML = L.map(([o, p]) => { const [c, t] = W.hang(p, T), n = W.left(p, T), w = won(o), back = n && !w ? shorter(o, p) : 0, f = fresh(o); return `<li${w ? ' class="won"' : ""}><p class="nm"><b>${E(o.say)}</b><button type="button" class="ln" data-say="${E(o.say)}">내리기</button></p><div class="hg${W.far(n) > .5 ? " long" : ""}" data-x="${W.far(n).toFixed(3)}" style="--x:${W.far(n + back).toFixed(3)}">${W.cord(W.far(n))}<em class="tg ${c}">${t}</em><small>${E(W.place(S[o.sale].n, p))}</small></div><p class="so">${[say(o, p) && `<b>${say(o, p)}</b>`, known(o, p), f].filter(Boolean).join(". ") || "다음에 열면 실이 짧아져 있어요"}.</p></li>` }).join("");
    H.hung.hidden = !L.length; H.title.textContent = L.length ? `내 걸이에 ${L.length}가지` : "걸어 두면 열 때마다 짧아져요";
    setTimeout(() => { for (const x of H.hung.querySelectorAll(".hg")) x.style.setProperty("--x", x.dataset.x) }, 700);
    // 맨 위 띠: 그 가운데 가장 먼저 오는 것 하나. 첫 화면을 열면 맨 먼저 보인다
    if (B.hidden = !L.length) return;
    const [o, p] = L[0], n = W.left(p, T), [k, t] = W.hang(p, T), w = won(o), back = n && !w ? shorter(o, p) : 0;
    B.classList.toggle("won", !!w); B.innerHTML = `<span><small>${say(o, p) || `기다리는 중${L.length > 1 ? ` ${L.length}가지` : ""}`}</small>${E(o.say)}</span><span class="hg" style="--x:${W.far(n + back).toFixed(3)}">${W.cord(W.far(n))}<em class="tg ${k}">${t}</em></span>`;
    if (back) setTimeout(() => B.querySelector(".hg")?.style.setProperty("--x", W.far(n).toFixed(3)), 700);
  };
  H.hung.onclick = e => { const b = e.target.closest("[data-say]"); if (b) drop(b.dataset.say) };
  draw();
  return { all, won, draw, add, has: L => L.length > 0 && L.every(o => all().some(x => x.say === o.say)) };
};
Again.day = k => k === 1 ? "하루" : `${k}일`;
// 걸기 전에 보여 주는 세 장면: 오늘 → 며칠 뒤 다시 열면 → 그날. 지금 답으로 나온 물건과 진짜 날짜로 그린다. 사이트를 만들 때 build.py도 이것을 부른다
Again.story = (o, D, T) => {
  const W = typeof module !== "undefined" ? require("./when.js") : When, day = Again.day, p = o && D.sales[o.sale] && W.next(D.sales[o.sale].p, T), n = p ? p[0] - T : 0; if (n < 1) return "";
  const m = n < 4 ? 1 : Math.round(n / 2), z = p[2] === "쯤" ? "쯤" : "", hang = (at, h, c, t, so = "") => `<li style="--h:${h.toFixed(2)}"><small>${at}</small><i></i><b class="vt ${c}">${t}${so && `<u>${so}</u>`}</b></li>`, c = n <= D.lim ? "soon" : "";
  if (p[2] === "무렵") return hang("오늘", 1, c, W.part(p[0]).replace(" ", "<br>") + " 무렵") + hang(`${day(m)} 뒤<br>다시 열면`, 1 - m / n, c, day(m), "짧아졌어요") + hang("그날", 0, "on", "참기<br>성공");
  return hang("오늘", 1, c, `${day(n)}${z} 뒤<br>세일`) + (n > 1 ? hang(`${day(m)} 뒤<br>다시 열면`, 1 - m / n, c, `${day(n - m)}${z} 뒤`, `${day(m)} 짧아졌어요`) : "") + hang(W.md(p[0]) + z, 0, "on", `${day(n)}<br>참기 성공`);
};
if (typeof module !== "undefined") module.exports = Again;
