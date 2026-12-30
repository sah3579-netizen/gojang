// 첫 화면: AI 답을 붙여 넣으면 이름마다 세일 날짜가 적힌 가격표가 달리고, 며칠 참으면 되는지 한마디로 답한다. 그 아래 줄자를 당기면 그날 세일하는 것이 빨개진다.
// 말과 셈은 when.js와 see.js, 글 읽기는 paste.js
{
const $ = i => document.getElementById(i), W = When, { E, G } = See, D = JSON.parse($("data").textContent), T = W.today(), MAX = 365;
const S = D.sales, I = D.items;
D.base = BASE; D.tail = TAIL; D.things = Object.fromEntries(I.map(i => [i.id, i.n])); D.qs = Object.fromEntries(I.map(i => [i.id, document.querySelector(`#t-${i.id} .gk`).getAttribute("href")]));      // 물건마다 GenRank.com의 그 순위
for (const k in S) S[k].p = S[k].p.map(p => [W.num(p[0]), W.num(p[1]), p[2], p[3]]);
const box = { get: k => { try { return localStorage.getItem(k) } catch { return null } }, set: (k, v) => { try { v === null ? localStorage.removeItem(k) : localStorage.setItem(k, v) } catch {} } };
const still = matchMedia("(prefers-reduced-motion:reduce)").matches, day = k => k === 1 ? "하루" : `${k}일`, bare = () => location.origin + location.pathname;
const on = (s, x) => s && W.on(S[s].p, x), red = (i, k) => !!on(i.s[0], T + k), alt = (i, k) => { for (let n = 1; n < i.s.length; n++) if (i.s[n] && i.s[n] !== i.s[0] && on(i.s[n], T + k)) return n + 1; return 0 };
const plain = () => { try { history.replaceState(null, "", location.pathname) } catch {} };      // 주소 뒤에 붙은 목록을 떼어 낸다
let d = 0, was = -1, group = "", word = "", all = false, picking = false, wide = false;
let mine = D.sample, from = "sample";      // 지금 보고 있는 목록과, 그것이 어디서 왔는지: 보기, 붙여 넣기, 고르기, 지난번 것, 받은 링크
const SIX = 6, FEW = innerWidth < 900 ? 18 : 24, pick = new Set();      // 처음에는 여섯 장만 걸어 둔다

// ---------- 줄자 ----------
const starts = D.used.flatMap(s => S[s].p.filter(p => p[2] !== "무렵" && p[0] > T && p[0] <= T + MAX).map(p => [p[0] - T, s, p])).sort((a, b) => a[0] - b[0]);
const days = [...new Set(starts.map(s => s[0]))], tape = $("tape");
tape.innerHTML = `<div class="case">오늘<br>부터</div>` + Array.from({ length: MAX + 1 }, (_, i) => { const t = W.at(T + i); return `<div class="d${i > 99 ? " x" : ""}${days.includes(i) ? " s" : ""}">${i}${t.getUTCDate() === 1 ? `<u>${t.getUTCMonth() + 1}월</u>` : ""}</div>` }).join("") + `<div class="tail"></div>`;
// 화면 너비를 칸으로 똑 나눈다. 양쪽 끝에서 숫자가 반쪽으로 잘리지 않게. 바늘은 왼쪽 넷째 칸(넓은 화면에서는 글이 시작하는 곳)에 두어 앞날이 더 많이 보인다
let CELL = 32;
const size = () => { const w = tape.clientWidth, n = Math.round(w / 32), a = w < 900 ? 3 : Math.round((w - 1040) / 64) + 3, S = tape.parentElement.style; CELL = w / n; S.setProperty("--cell", CELL + "px"); S.setProperty("--pin", (a + .5) * CELL + "px"); tape.dataset.cell = CELL };
size(); addEventListener("resize", () => { size(); tape.scrollLeft = d * CELL });
const say = () => {
  const c = I.filter(i => red(i, d)).length, st = starts.filter(s => s[0] === d), z = p => p[2] === "쯤" ? "쯤" : "";
  // "1월 중순 무렵"으로만 아는 세일까지 저절로 당겨졌으면 날짜도 그렇게만 적는다
  const v = See.best(mine, D, T), rough = v.may && v.k === d && d;
  $("day").innerHTML = rough ? `<b>${G(W.part(See.may(v.hot[0], D, T + d)[0]))} 무렵</b>${day(d)}쯤 뒤` : `<b>${G(W.md(T + d))} ${W.wd(T + d)}</b>${d ? `${day(d)} 뒤` : "오늘"}`;
  $("cnt").textContent = c ? `${c}가지가 세일해요` : "세일이 없어요";
  $("start").innerHTML = st.length ? ` 이날 시작하는 세일: <b>${st.slice(0, 3).map(s => E(st.length > 1 ? S[s[1]].m : S[s[1]].n) + (z(s[2]) ? "(쯤)" : "")).join(", ")}</b>${st.length > 3 ? ` 말고도 ${st.length - 3}가지` : ""}` : "";
  $("reds").textContent = c ? `이날 세일 ${c}가지` : `물건 ${I.length}가지`;
  $("prev").disabled = !d; $("next").disabled = !days.some(x => x > d);
  tape.setAttribute("aria-valuenow", d); tape.setAttribute("aria-valuetext", `${d ? day(d) + " 뒤" : "오늘"}, ${c}가지 세일`);
};
// 고른 갈래와 찾는 말에 드는가. "*"는 줄자가 가리키는 날 세일하는 것만
const fit = i => (!group || (group === "*" ? red(i, d) : i.g === group)) && (!word || i.f.includes(word));
const paint = () => {
  let hit = 0, n = 0;
  for (const i of I) {
    const b = $("t-" + i.id), r = red(i, d), a = r ? 0 : alt(i, d), c = r ? "on" : a ? "sub" : "", old = b.dataset.c ?? c, sel = pick.has(i.id);
    b.dataset.c = c; b.className = `t ${c}${sel ? " pick" : ""}${c === "on" && old !== "on" && was >= 0 ? " hit" : ""}`; if (c === "on" && old !== "on") hit++;
    b.lastElementChild.textContent = a ? `${a}위가 세일` : W.label(i.s[0] ? S[i.s[0]].p : [], T, d)[1];
    const g = b.firstElementChild; if (picking) g.setAttribute("role", "button"), g.setAttribute("aria-pressed", sel); else g.removeAttribute("role"), g.removeAttribute("aria-pressed");
    b.hidden = wide ? !fit(i) || !all && !picking && n++ >= FEW : n++ >= SIX;
  }
  $("shelf").classList.toggle("calm", wide && group === "*");      // 다 세일하는 것뿐이면 빨강을 한 단계 낮춘다
  const left = !wide || all || picking ? 0 : n - FEW; $("more").hidden = left < 1; $("more").textContent = `${left}가지 더 보기`;
  $("nred").textContent = I.filter(i => red(i, d)).length; $("empty").hidden = !wide || group !== "*" || I.some(fit);
  if (hit && was >= 0 && navigator.vibrate && navigator.userActivation?.hasBeenActive) navigator.vibrate(12);
  was = d;
};
const set = k => { k = Math.max(0, Math.min(MAX, k)); if (k === d && was >= 0) return; d = k; say(); paint() };
let auto = 0, drag = null;
const go = (k, ms = 520) => {
  cancelAnimationFrame(auto); const a = tape.scrollLeft, b = k * CELL, t0 = performance.now();
  if (still || !ms) { tape.scrollLeft = b; return set(k) }
  tape.classList.add("free");
  const f = t => { const u = Math.min(1, Math.max(0, (t - t0) / ms)); tape.scrollLeft = a + (b - a) * (1 - (1 - u) ** 3); if (u < 1) auto = requestAnimationFrame(f); else { tape.classList.remove("free"); tape.scrollLeft = b; set(k) } };
  auto = requestAnimationFrame(f);
};
tape.addEventListener("scroll", () => set(Math.round(tape.scrollLeft / CELL)), { passive: true });
for (const ev of ["touchstart", "wheel", "pointerdown"]) tape.addEventListener(ev, () => { cancelAnimationFrame(auto); tape.classList.remove("free") }, { passive: true });
tape.addEventListener("pointerdown", e => { if (e.pointerType === "mouse") { drag = [e.clientX, tape.scrollLeft]; tape.setPointerCapture(e.pointerId); tape.classList.add("free", "drag") } });
tape.addEventListener("pointermove", e => { if (drag) tape.scrollLeft = drag[1] - (e.clientX - drag[0]) });
for (const ev of ["pointerup", "pointercancel"]) tape.addEventListener(ev, () => { if (drag) { drag = null; tape.classList.remove("drag"); go(Math.round(tape.scrollLeft / CELL), 160) } });
tape.addEventListener("keydown", e => { const k = { ArrowRight: d + 1, ArrowLeft: d - 1, ArrowUp: d + 7, ArrowDown: d - 7, PageUp: d + 30, PageDown: d - 30, Home: 0, End: MAX }[e.key]; if (k !== undefined) { e.preventDefault(); go(Math.max(0, Math.min(MAX, k)), 120) } });
$("next").onclick = () => go(days.find(x => x > d) ?? d); $("prev").onclick = () => go([0, ...days].filter(x => x < d).pop() ?? 0);
// 줄자는 답 아래에 있다. 눈에 들어올 때 답에 나온 날까지 저절로 당겨져서, 그날 또 무엇이 세일하는지 보여 준다
let goal = 0, near = false;
const want = k => { goal = k; if (near || !self.IntersectionObserver) goal = null, go(k, 700) };
if (self.IntersectionObserver) new IntersectionObserver(([e]) => { near = e.isIntersecting; if (near && goal !== null) { const k = goal; goal = null; setTimeout(() => go(k, 900), still ? 0 : 250) } }, { threshold: .9 }).observe(tape);

// ---------- 살 것 목록 ----------
// 이름표 천여 개는 처음 화면을 그린 뒤에 받는다
let got = null;
const names = () => got ||= new Promise((ok, no) => { if (self.NAMES) return ok(); const s = document.createElement("script"), fail = () => { got = null; s.remove(); no() }, slow = setTimeout(fail, Notice.giveUp); s.src = D.names; s.onload = () => { clearTimeout(slow); ok() }; s.onerror = () => { clearTimeout(slow); fail() }; document.head.append(s) });
const book = () => Paste.ready(NAMES).N;
const hero = $("see"), note = { try: n => `<b>보기로 넣은 ${n}가지</b>예요.`, sent: n => `<b>받은 ${n}가지</b>예요.`, wait: n => `<b>기다리는 ${n}가지</b>예요.`, pick: n => `<b>고른 ${n}가지</b>예요.`, paste: n => `<b>${n}가지</b>를 찾았어요.`,
  kept: n => { const away = T - (JSON.parse(box.get("mine") || "{}").t ?? T); return `<b>${away ? `${day(away)} 전에` : "아까"} 넣은 ${n}가지</b>예요.` } };
const src = () => {
  if (from === "sample") return $("src").innerHTML = `<b>보기</b> <span>AI에게 <a href="${See.GR}/q/${E(D.q)}" rel="noopener">“${E(D.ask)}”</a></span>`;
  $("src").innerHTML = `<span>${note[from](mine.length)}</span><button type="button" id="edit">고치기</button><button type="button" id="drop">지우기</button>`;
  $("edit").onclick = () => type($("ans").value.trim() || mine.map(o => o.say).join("\n"));
  $("drop").onclick = () => { if (from === "wait") box.set("wait", null), bar(); box.set("mine", null); pick.clear(); $("ans").value = ""; plain(); show(D.sample, "sample") };
};
// 붙여 넣는 칸은 쓸 때만 나온다. 쓰고 있는 동안에는 감추지 않는다
let before = null;
const clear = () => { for (const x of ["paper", "out", "oops"]) $(x).hidden = true };
const type = (t = "", tip = "") => { if (mine.length) before = [mine, from]; $("ans").hidden = false; $("ans").value = t; $("tip").textContent = tip; $("ans").focus(); if (!t) clear() };
const fill = (i, html) => { const x = $(i); if (x.h !== html) x.h = x.innerHTML = html };      // 같은 것을 또 그리면 가격표가 다시 매달리니, 달라졌을 때만
let drawn = !!BUILT && W.num(BUILT) === T;      // 오늘 만든 쪽이면 보기는 이미 그려져 있다
const show = (L, how) => {
  const o = See.lead(L, D); if (o) L = [o, ...L.filter(x => x !== o)];      // 답으로 고른 것을 맨 위에
  mine = L; from = how; $("oops").hidden = true; $("paper").hidden = $("out").hidden = false; $("tip").textContent = ""; hero.classList.toggle("mine", how !== "sample"); hero.style.setProperty("--late", `${.3 + .16 * Math.min(L.length, 4)}s`);      // 큰 가격표는 작은 것들이 다 달린 다음에
  if (document.activeElement !== $("ans")) $("ans").hidden = true;
  $("put").textContent = how === "sample" ? "내 AI 답 붙여 넣기" : "다른 답 붙여 넣기";
  if (how === "paste" || how === "pick") box.set("mine", JSON.stringify({ t: T, L }));
  if (how !== "sample" || !drawn) fill("tag", See.big(See.tag(L, D, T)) + See.one(L, D, T)), unwind(), fill("rows", See.rows(L, D, T));
  src(); drawn = how === "sample"; $("msg").textContent = "";
  const b = See.best(L, D, T), now = b.top && !b.k ? [...new Set(b.hot.map(o => o.sale))].filter(s => S[s].u).slice(0, 2) : [];
  // 지금이 세일이면 바로 가서 살 수 있게 세일하는 곳을 열어 주고, 알림은 끝나는 날에
  $("shop").hidden = !now.length; $("shop").innerHTML = now.map(s => `<a href="${E(S[s].u)}" target="_blank" rel="noopener">${now.length > 1 ? E(S[s].o) + " 열기" : "세일하는 곳 열기"}</a>`).join("");
  const far = See.later(L, D, T);
  $("wk").hidden = !!b.lead || !L.some(o => o.slug);
  $("cal").hidden = !b.top && !b.may && !far || b.top && !b.k && !See.on(b.hot[0], D, T)[1]; $("cal").textContent = far ? "다음 세일 알림" : b.top && !b.k ? "끝나는 날 알림" : "알림 받기";
  $("alt").innerHTML = See.mall(L, D, T); $("alt").hidden = !$("alt").innerHTML;
  if (self.NAMES) urgent(); else names().then(urgent).catch(() => {});
  want(b.k);
};
const urgent = () => { const o = See.alt(mine, book(), D, T); if (o) $("alt").innerHTML = See.other(o, D, T), $("alt").hidden = false };
// 안 될 때는 붙여 넣은 칸 바로 아래에, 무엇이 안 됐고 무엇을 하면 되는지
const oops = (html, again) => { $("oops").hidden = false; $("oops").innerHTML = `<span>${html}</span>`; $("paper").hidden = $("out").hidden = true; $("ans").hidden = false; mine = []; from = "none"; if (again) { const b = document.createElement("button"); b.type = "button"; b.textContent = Notice.again; b.onclick = again; $("oops").append(b) } };
// 가격표가 달린 답과 "며칠 참아요"가 한 화면에 들어오게. 목록이 길면 답이 보이는 데까지만
const look = () => { const a = $("box").getBoundingClientRect(), z = ($("out").hidden ? $("box") : $("tag")).getBoundingClientRect(); scrollBy({ top: Math.min(a.top - 12, Math.max(a.top - 12, z.bottom - innerHeight + 16)), behavior: still ? "auto" : "smooth" }) };
const line = o => ({ say: o.say, sale: o.sale || "", tie: o.tie || "", ...(o.hit ? { no: o.hit.no, item: o.hit.item, slug: o.hit.slug, ai: o.hit.ai } : {}), ...(o.top ? { top: 1 } : {}) });
const read = async (text, how = "paste") => {
  if (!text.trim()) return;
  // 느린 인터넷: 1초 넘게 걸리면 기다리고 있다고 적고, 15초가 넘으면 못 받은 것으로 본다
  const late = setTimeout(() => { $("oops").hidden = false; $("oops").innerHTML = `<span>${Notice.slow}</span>` }, Notice.slowAfter);
  try { await names(); clearTimeout(late) } catch { clearTimeout(late); return oops(Notice.failed, () => read(text, how)) }
  const L = Paste.find(text, NAMES).map(line);
  L.length ? show(L, how) : oops(Notice.none);
};
[...$("try").querySelectorAll("button:not(#type)")].forEach((b, k) => b.onclick = () => { $("ans").value = D.tries[k]; read(D.tries[k], "try").then(look) });
$("type").onclick = () => type("", "버즈4 프로처럼 제품 이름만 적어도 돼요.");
let wait = 0;
$("ans").addEventListener("input", () => { clearTimeout(wait); wait = setTimeout(() => $("ans").value.trim() ? read($("ans").value) : clear(), 250) });
// 아무것도 안 적고 나가면 보던 것으로 돌아간다. 누르던 단추가 밀려나지 않게 조금 뒤에
$("ans").addEventListener("blur", () => setTimeout(() => { if (!$("ans").value.trim() && document.activeElement !== $("ans") && $("paper").hidden) show(...before || [D.sample, "sample"]) }, 300));
$("put").onclick = async () => { try { const t = await navigator.clipboard.readText(); if (!t.trim()) throw 0; $("ans").value = t; $("ans").blur(); await read(t); look() } catch { type("", "위 칸을 길게 눌러 붙여 넣어 주세요.") } };
// 컴퓨터에서는 아무 데서나 Ctrl+V만 눌러도 된다
addEventListener("paste", e => { if (/^(?:TEXTAREA|INPUT)$/.test(e.target.tagName)) return; const t = e.clipboardData?.getData("text"); if (t?.trim()) { $("ans").value = t; read(t).then(look) } });
const link = () => bare() + "#see=" + mine.map(o => o.slug ? (o.top ? "." : "") + encodeURIComponent(o.slug) : `!${o.tie || o.sale}!${encodeURIComponent(o.say)}`).join(",");
$("cal").onclick = () => {
  const { k, z, hot, may, lead } = See.best(mine, D, T), far = See.later(mine, D, T), feed = s => `${BASE}/sale/${s}/sale.ics`, L = far ? [far.o] : lead ? [lead] : hot;
  if (far) far.p[2] === "무렵" ? Send.wait(S[far.o.sale].n, feed(far.o.sale), $("msg")) : Send.cal(far.p[0], `${far.o.say} 세일${far.p[2] === "쯤" ? " (어림)" : ""}`, $("msg"), feed(far.o.sale));
  else if (may) Send.wait(S[hot[0].sale].n, feed(hot[0].sale), $("msg"));
  else Send.cal(k ? T + k : See.on(hot[0], D, T)[1] ?? T, `${k ? "" : "마지막 날: "}${L.map(o => o.say).slice(0, 3).join(", ")} 세일${k && z ? " (어림)" : ""}`, $("msg"));
  if (k || may || far) hold(L);
};
// ---------- 실 감기 ----------
// 실 길이가 참을 날이다. 가격표를 왼쪽으로 당기면 실이 감기면서 날이 지나가고, 세일 날이 되면 가격표가 이름에 닿으며 빨개진다.
// 그 아래 큰 답도 함께 그날로 간다("2일만 참아요" → "지금이 세일이에요" → "세일이 끝났어요"). 놓으면 모두 오늘로 도로 풀린다
const R = $("rows"), NOW = $("now");
let w = 0, grab = null, spin = 0, loose = 0, moved = false, there = 0;
let pulled = false;      // 손으로 당긴 것인가
const until = i => { const p = mine[i] && See.next(mine[i], D, T); return p ? Math.max(0, p[0] - T) : 0 };      // 그 이름의 세일까지 남은 날
const wind = k => {
  w = Math.max(0, Math.min(MAX, k)); const k0 = Math.floor(w + 1e-6); R.classList.toggle("wind", w > 0 || !!grab); R.classList.add("still");
  [...R.children].forEach((li, i) => {
    const h = mine[i] && See.hang(mine[i], D, T, w), g = li.lastElementChild, t = g.querySelector(".tg"); if (!h || h.c === "no") return;
    g.style.setProperty("--x", h.x.toFixed(4)); g.classList.toggle("long", h.x > .5); g.firstElementChild.firstElementChild.setAttribute("d", / d="([^"]+)/.exec(W.cord(h.x))[1]);
    const hit = h.t === "세일 시작!", c = `tg ${h.c}${hit ? " hit" : ""}`; if (t.textContent !== h.t) { t.textContent = h.t; if (hit && grab && navigator.vibrate) navigator.vibrate(18) } if (t.className !== c) t.className = c;
  });
  // 손으로 당긴 동안에는 큰 답도 그날의 답으로 바꾼다. 저절로 감아 보일 때는 답을 건드리지 않는다
  const at = pulled ? k0 : 0; if (at !== there) { const t = See.then(mine, D, T, at), b = $("tag").querySelector(".big"), red = t[0].startsWith("on"); there = at; if (b) { const n = document.createElement("div"); n.innerHTML = See.big(t); if (red !== b.classList.contains("on")) n.firstChild.classList.add("flip"); b.replaceWith(n.firstChild) } }
  NOW.hidden = w < .02; NOW.innerHTML = `${G(W.md(T + k0))} ${W.wd(T + k0)}<small>${k0 ? `${day(k0)} 뒤` : "오늘"}</small>`;
};
const roll = (to, ms, then) => { cancelAnimationFrame(spin); const a = w, t0 = performance.now(), f = t => { const u = Math.min(1, Math.max(0, (t - t0) / ms)); wind(a + (to - a) * (u < .5 ? 2 * u * u : 1 - 2 * (1 - u) ** 2)); if (u < 1) spin = requestAnimationFrame(f); else then?.() }; spin = requestAnimationFrame(f) };
const unwind = () => { cancelAnimationFrame(spin); clearTimeout(loose); clearTimeout(demo); grab = null; pulled = false; if (w) w = 0, R.h = "", NOW.hidden = true; there = 0; R.classList.remove("wind", "still") };
R.addEventListener("pointerdown", e => {
  if (e.button || !e.isPrimary) return; let i = [...R.children].indexOf(e.target.closest("li")); if (!until(i)) i = mine.findIndex((_, n) => until(n)); if (i < 0) return;
  cancelAnimationFrame(spin); clearTimeout(loose); clearTimeout(demo); moved = false; const g = R.children[i].lastElementChild, x = W.far(until(i) - w);
  grab = { x: e.clientX, y: e.clientY, i, x0: x, all: g.clientWidth - g.querySelector(".tg").offsetWidth };      // all: 실이 가장 길 때의 길이
});
R.addEventListener("pointermove", e => {
  if (!grab) return; const dx = e.clientX - grab.x; if (!moved) { if (Math.abs(dx) < 7 || Math.abs(dx) < Math.abs(e.clientY - grab.y)) return; moved = pulled = true; R.setPointerCapture(e.pointerId) }
  wind(until(grab.i) - W.days(Math.max(0, Math.min(1, grab.x0 + dx / grab.all))));      // 잡은 가격표가 손가락을 따라오도록, 실 길이에서 남은 날을 거꾸로 셈한다
});
for (const ev of ["pointerup", "pointercancel"]) R.addEventListener(ev, () => { if (!grab) return; grab = null; if (w) loose = setTimeout(() => roll(0, 520, () => pulled = false), 1100) });
R.addEventListener("click", e => { if (moved) e.preventDefault(), e.stopPropagation(), moved = false }, true);
R.addEventListener("dragstart", e => e.preventDefault());
// 처음 열면 한 번 저절로 감아 보인다: 오늘에서 1위의 세일 날까지 갔다가 돌아온다
let demo = 0;
const show_off = () => { const k = until(0); if (still || from !== "sample" || !k || k > 30 || document.hidden) return; demo = setTimeout(() => roll(k, 420 + k * 70, () => loose = setTimeout(() => roll(0, 520), 1300)), 1900) };
// ---------- 맨 위 한 줄 ----------
// 알림을 받은 것은 "기다리는 중"에 모인다. 사고 나서도 다음 물건이 쌓이고, 며칠 남았는지는 열 때마다 줄어든다
const waits = () => { try { return (JSON.parse(box.get("wait")) || []).filter(o => o.say && S[o.sale]) } catch { return [] } };
const hold = L => { box.set("wait", JSON.stringify([...L.map(({ top, ...o }) => o), ...waits().filter(o => !L.some(x => x.say === o.say))].slice(0, 12))); bar(); const p = document.createElement("span"); p.className = "feed"; p.textContent = "맨 위 “기다리는 중”에도 넣었어요."; $("msg").append(p) };
const bar = () => {
  const L = waits().map(o => [o, W.next(S[o.sale].p, T)]).filter(x => x[1]).sort((a, b) => a[1][0] - b[1][0]), B = $("bar");
  if (B.hidden = !L.length) return;
  // 여기서도 실 길이가 남은 날이라, 열 때마다 짧아져 있다
  const [k, t] = W.hang(L[0][1], T), x = W.far(W.left(L[0][1], T)); B.innerHTML = `<span><small>기다리는 중${L.length > 1 ? ` ${L.length}가지` : ""}</small>${E(L[0][0].say)}</span><span class="hg" style="--x:${x.toFixed(3)}">${W.cord(x)}<em class="tg ${k}">${t}</em></span>`;
};
$("bar").onclick = e => { const L = waits(); if (!L.length) return; e.preventDefault(); show(L, "wait"); look() };
bar();
// 단톡방에 알리기: 보내기 전에 어떻게 보이는지 그림과 글을 먼저 보여 준다
let file = null;
const chat = () => See.tell(mine, D, T) + " AI한테 물어본 거 있으면 사기 전에 여기 넣어 봐.";
const box_ = $("card"), can = () => { try { return !!navigator.canShare?.({ files: [file] }) } catch { return false } };
$("tell").onclick = async () => {
  const b = See.best(mine, D, T), text = chat(), hot = o => b.hot.includes(o) && (b.top || b.may), hue = o => { const c = W.chip(o.sale ? W.next(S[o.sale].p, T) : null, T)[0]; return c === "no" ? "" : c || "no" };
  const one = b.lead || mine.length === 1 && mine[0].item && mine[0], tag = See.tag(mine, D, T); if (one) tag[3] = tag[3].replace(one.say + ". ", "");
  const rows = mine.filter(o => o !== one).sort((x, y) => hot(y) - hot(x)).map(o => [o.say, W.label(o.sale ? S[o.sale].p : [], T, 0)[1], hue(o), o.slug ? `AI ${o.ai}곳 추천, ${D.things[o.item]} ${o.no}위` : ""]);
  try { file = await Card.draw(tag, rows, [...D.said ? [`${D.said[2]} AI 답 ${D.said[0].toLocaleString()}개 중 세일 시작일을 말한 답은`, `${D.said[1]}개`] : ["AI가 골라 준 거, 지금 사도 돼요?", ""], D.home.replace(/^https?:\/\/|\/$/g, ""), one || rows.slice(0, 3).some(r => r[3]) ? `추천 순위 GenRank.com, ${D.from_}` : ""], one && [D.things[one.item], one.say]) } catch { return Send.tell(text, link(), $("msg")) }
  URL.revokeObjectURL($("cimg").src); $("cimg").src = URL.createObjectURL(file); $("cimg").alt = text; $("ctext").textContent = text; $("cmsg").textContent = "";
  $("cpic").textContent = can() ? "그림 보내기" : "그림 저장"; $("ctxt").textContent = navigator.share ? "글 보내기" : "글 복사"; box_.showModal();
};
$("cpic").onclick = async () => {
  if (can()) return navigator.share({ files: [file], text: chat() + "\n" + link() }).catch(() => {});
  const a = document.createElement("a"); a.href = $("cimg").src; a.download = "sale.png"; document.body.append(a); a.click(); a.remove(); $("cmsg").textContent = "그림을 저장했어요.";
};
$("ctxt").onclick = () => Send.tell(chat(), link(), $("cmsg"));
$("cx").onclick = () => box_.close(); box_.addEventListener("click", e => { if (e.target === box_) box_.close() });
$("back").onclick = async () => { const t = See.back(mine, D, T, D.home); try { await navigator.clipboard.writeText(t); $("msg").innerHTML = "<b>복사했어요.</b> 쓰던 AI 대화창에 붙여 넣으면 세일 날까지 따져서 다시 골라 줘요." } catch { $("msg").textContent = t } };

// 홈 화면에 두면 챗GPT 앱의 공유 단추에서 이 사이트로 답을 바로 보낼 수 있다(manifest의 share_target). 둘 수 있는 기기에서만 알려 준다
let put = null;
addEventListener("beforeinstallprompt", e => { e.preventDefault(); put = e; $("app").hidden = false });
addEventListener("appinstalled", () => $("app").hidden = true);
$("app").onclick = async () => { put.prompt(); if ((await put.userChoice).outcome === "accepted") $("app").hidden = true };

// ---------- AI가 1위로 추천한 것들 ----------
$("more").onclick = () => { all = true; paint() };
// 펼치기: 이날 세일하는 것만, 또는 이름으로 찾기
const spread = g => { wide = true; group = g; all = false; $("tools").hidden = $("key").hidden = false; $("wide").hidden = true; for (const x of $("groups").children) x.setAttribute("aria-pressed", x.dataset.g === g); sift() };
$("reds").onclick = () => spread(I.some(i => red(i, d)) ? "*" : "");
$("find1").onclick = () => { spread(""); $("q").focus() };
const mode = m => { picking = m; $("mode").textContent = m ? "그만 고르기" : "여기서 살 것 고르기"; $("cart").hidden = !m; $("cart").firstElementChild.textContent = pick.size ? `${pick.size}가지 골랐어요` : "살 것을 눌러 주세요"; $("done").disabled = !pick.size; paint() };
$("mode").onclick = () => mode(!picking);
$("shelf").onclick = e => { const b = e.target.closest(".t"); if (!b || !picking) return; e.preventDefault(); const id = b.id.slice(2); pick.has(id) ? pick.delete(id) : pick.add(id); mode(true) };
const chosen = () => I.filter(i => pick.has(i.id)).map(i => ({ say: i.a, sale: i.s[0], no: 1, item: i.id, slug: i.u, ai: i.c }));
$("done").onclick = () => { const L = chosen(); mode(false); show(L, "pick"); look() };
const flat = s => s.toLowerCase().replace(/\s+/g, "");
const sift = () => {
  paint(); const n = I.filter(fit).length, w = flat(word);
  // 올영세일, 로보락 세일처럼 세일이나 상표 이름으로 찾는 사람이 더 많다
  const hit = w ? [...Object.keys(S).filter(s => flat(S[s].n + S[s].o + S[s].m).includes(w)).map(s => [`/sale/${s}/`, S[s].n, S[s].p]), ...D.makers.filter(m => flat(m[1]).includes(w)).map(([k, name, s]) => [`/b/${k}/`, `${name} 세일`, s ? S[s].p : []])].slice(0, 5) : [];
  $("sales").hidden = !hit.length; $("sales").innerHTML = hit.map(([u, name, P]) => { const [c, t] = W.chip(W.next(P, T), T); return `<a href="${BASE}${u}${TAIL}"><b>${E(name)}</b><em class="chip ${c}">${t}</em></a>` }).join("");
  const ok = n > 0 || hit.length > 0 || group === "*" && !word; $("none").hidden = ok; $("none").textContent = ok ? "" : Notice.empty;
};
$("q").addEventListener("focus", () => names().then(() => { for (const [name, , item] of NAMES.names) { const i = I.find(x => x.id === item); if (i && !i.k) i.f += " " + name.toLowerCase() } for (const i of I) i.k = 1; if (word) sift() }).catch(() => {}), { once: true });
$("q").addEventListener("input", e => { word = e.target.value.trim().toLowerCase(); sift() });
$("groups").onclick = e => { const b = e.target.closest("button"); if (!b) return; group = b.dataset.g; all = false; for (const x of $("groups").children) x.setAttribute("aria-pressed", x === b); sift() };

// ---------- 처음 열 때 ----------
mode(false); say();
const open = async () => {
  const see = /^#see=(.+)$/.exec(location.hash)?.[1], buy = /^#buy=([\w,-]+)$/.exec(location.hash)?.[1];
  if (location.hash === "#shared") try { const c = await caches.open("shared"), r = await c.match(BASE + "/shared"); if (r) { const t = await r.text(); await c.delete(BASE + "/shared"); plain(); $("ans").value = t; await read(t); return look() } } catch {}
  if (buy) { for (const x of buy.split(",")) if (I.some(i => i.id === x)) pick.add(x); if (pick.size) return show(chosen(), "sent") }
  if (see) try {
    await names(); const N = book(), L = see.split(",").slice(0, 12).map(x => { if (x[0] === "!") { const [, s, n] = x.split("!"); const g = NAMES.go[s] || s; return S[g] || !g ? { say: decodeURIComponent(n || "").slice(0, 60), sale: g, tie: s } : null } const top = x[0] === ".", n = N.find(o => o.slug === decodeURIComponent(top ? x.slice(1) : x)); return n && line({ say: n.name, sale: n.sale, tie: n.tie, hit: n, top }) }).filter(o => o && o.say);
    if (L.length) return show(L, "sent");
  } catch {}
  let kept = null; try { kept = JSON.parse(box.get("mine")) } catch {}
  if (kept?.L?.length && kept.L.every(o => o.say && (!o.sale || S[o.sale]))) {
    show(kept.L, "kept");
    // 그새 새 주가 나왔으면 등수와 추천한 AI 수를 새것으로. 이어 둔 가게 세일이 지나갔으면 그다음 것으로
    return names().then(() => {
      const N = book(); let moved = false;
      for (const o of mine) { const n = o.slug && N.find(x => x.slug === o.slug && x.item === o.item), s = n ? n.sale : NAMES.go[o.tie] || o.tie || o.sale; if (n) o.no = n.no, o.ai = n.ai; if (s !== o.sale) o.sale = s, moved = true }
      moved ? show(mine, "kept") : fill("rows", See.rows(mine, D, T));
    }).catch(() => {});
  }
  show(D.sample, "sample"); paint(); show_off();
};
open();
addEventListener("pageshow", e => { if (e.persisted) { tape.scrollLeft = d * CELL; if (W.today() !== T) location.reload() } });
}
