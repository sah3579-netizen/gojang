// 첫 화면. 붙여 넣은 AI 답이 어떻게 답이 되는지가 맨 앞에 차례로 있다: read(글에서 이름 찾기) → show(며칠 참을지 답하기) → 걸어 두기, AI에게 맡기기
//   다른 글을 붙여 넣으면 찾은 이름도, 가격표도, 큰 답도 달라진다. 이름 찾기는 find.js, 셈은 see.js와 when.js, 안 될 때는 alert.js, 다시 열었을 때는 again.js
{
const $ = i => document.getElementById(i);
// ---------- 1. 붙여 넣은 글을 읽는다. 느릴 때, 못 받았을 때, 아는 이름이 없을 때는 Notice.watch가 oops로 알린다 ----------
const read = async (text, how = "paste") => {
  if (!text.trim()) return;
  const kind = I.find(i => flat(i.n) === flat(text));      // "유모차"처럼 물건만 적었으면 AI 추천 1~3위로 답한다
  const L = await Notice.watch(oops, async () => { await names(); if (kind) { how = "top"; return NAMES.names.filter(n => n[2] === kind.id && n[3] <= 3).map(([say, slug, item, no, tie, ai]) => ({ say, sale: kind.s[no - 1] || "", tie: tie || "", no, item, slug, ai })) } return Paste.find(text, NAMES).map(line) }, () => read(text, how));
  if (L.length) show(L, how);
};
// 캡처를 넣으면 사진 속 글자를 읽어(shot.js) 똑같이 답한다. 읽는 동안에는 그 사진 위로 노란 줄자가 지나간다
let turn = 0;      // 읽는 사이에 다른 캡처를 또 넣었으면 나중 것만
const shot = async file => {
  if (!file) return; const me = ++turn; clear(); $("ans").hidden = true; $("tip").textContent = ""; $("scan").hidden = false; URL.revokeObjectURL($("scani").src); $("scani").src = URL.createObjectURL(file);
  const L = await Notice.watch((...a) => me === turn && oops(...a), async () => {
    await names(); const P = await Shot.read(file, NAMES, (what, much) => me === turn && ($("scanw").textContent = Notice.photo[what](much)));
    const { L, pa, dark } = Shot.names(P, NAMES); if (pa) $("rows").style.cssText = `--pa:${pa};--pi:${dark ? "#fff" : "var(--ink)"}`; return L.map(o => ({ ...line(o), cut: o.cut, tip: o.tip }));
  }, () => shot(file), Notice.photo);
  if (me === turn) $("scan").hidden = true, L.length && (show(L, "shot"), look());
};
const line = o => ({ say: o.say, sale: o.sale || "", tie: o.tie || "", ...(o.hit ? { no: o.hit.no, item: o.hit.item, slug: o.hit.slug, ai: o.hit.ai } : {}), ...(o.top ? { top: 1 } : {}) });      // no, slug, ai: GenRank.com에서 몇 위인지, 어느 쪽인지, AI 몇 곳이 추천했는지
// 붙여 넣은 칸 바로 아래에, 무엇이 안 됐고 무엇을 하면 되는지. again이 있으면 "다시 하기" 단추도
const oops = (html, again) => {
  if (html === Notice.none) { if (hint.show($("ans").value)) return clear(); hint.few() }      // 이름을 적는 중이면 틀렸다고 하지 않고 고를 이름을 보여 준다
  if (!html) return; $("oops").hidden = false; $("oops").innerHTML = `<span>${html}</span>`; if (html === Notice.slow) return;
  $("paper").hidden = $("out").hidden = $("till").hidden = true; $("ans").hidden = false; $("put").parentNode.classList.remove("see"); $("put").textContent = "AI 답 붙여 넣기"; mine = []; from = "none";
  if (again) { const b = document.createElement("button"); b.type = "button"; b.textContent = Notice.again; b.onclick = again; $("oops").append(b) }
};
// ---------- 2. 찾은 이름마다 실에 가격표를 매달고, 며칠 참을지 한마디로 답한다 ----------
const show = (L, how) => {
  const o = See.lead(L, D); if (o && how !== "shot") L = [o, ...L.filter(x => x !== o)];      // 답으로 고른 것을 맨 위에. 캡처는 그 캡처의 차례대로
  mine = L; from = how; $("oops").hidden = true; $("paper").hidden = $("out").hidden = $("till").hidden = false; $("tip").textContent = ""; hero.classList.toggle("mine", how !== "sample"); hero.style.setProperty("--late", `${.3 + .16 * Math.min(L.length, 4)}s`);      // 큰 가격표는 작은 것들이 다 달린 다음에
  if (document.activeElement !== $("ans")) $("ans").hidden = true;
  const live = !$("ans").hidden; if (!live) hint.off();      // 적는 동안에는 그 단추가 "답 보기"
  $("put").textContent = how === "sample" ? "AI 답 붙여 넣기" : live ? "답 보기" : "다른 답 붙여 넣기"; $("put").parentNode.classList.toggle("see", live && how !== "sample"); $("rows").classList.toggle("sh", L.some(o => o.cut));
  if (/^(?:paste|pick|shot|top)$/.test(how)) box.set("mine", JSON.stringify({ t: T, L: L.map(({ cut, tip, ...o }) => o) }));
  if (how !== "sample" || !drawn) fill("tag", See.big(label())), fill("one", See.one(L, D, T)), thread.unwind(), fill("rows", See.rows(L, D, T));
  src(); drawn = how === "sample"; $("msg").textContent = ""; $("go").hidden = false; $("say").innerHTML = calm; $("cut").hidden = !See.keen(L, D, T);
  const b = See.best(L, D, T), now = b.top && !b.k ? [...new Set(b.hot.map(o => o.sale))].filter(s => S[s].u).slice(0, 2) : [];
  // 지금이 세일이면 바로 가서 살 수 있게 세일하는 곳을 열어 주고, 알림은 끝나는 날에
  $("shop").hidden = !now.length; $("shop").innerHTML = now.map(s => `<a href="${E(S[s].u)}" target="_blank" rel="noopener">${now.length > 1 ? E(S[s].o) + " 열기" : "세일하는 곳 열기"}</a>`).join("");
  const far = See.later(L, D, T);
  const w1 = L.find(o => o.slug), wa = $("wk").querySelector("a"); $("wk").hidden = !!b.lead || !w1; if (w1 && (D.qs || {})[w1.item]) { wa.href = D.qs[w1.item]; wa.textContent = "GenRank.com " + D.things[w1.item]; }
  $("cal").hidden = !b.top && !b.may && !far || b.top && !b.k && !See.on(b.hot[0], D, T)[1]; $("cal").textContent = far ? "다음 세일 알림" : b.top && !b.k ? "끝나는 날 알림" : "알림 받기";
  $("alt").innerHTML = See.mall(L, D, T); $("alt").hidden = !$("alt").innerHTML;
  if (self.NAMES) urgent(); else names().then(urgent).catch(() => {});
  hook(); askai(); want(b.k);
};
// ---------- 3. 다시 여는 까닭과, 그날까지 할 일 ----------
// 걸어 두기: 답으로 나온 물건이 걸이에 걸린다. 다음에 열면 실이 짧아져 있고, 새 주의 1위가 바뀌었으면 그것도 적힌다(again.js)
const goal = () => { const b = See.best(mine, D, T), far = See.later(mine, D, T); return far ? [far.o] : b.lead && b.hot.length ? [b.lead] : b.hot };
const hook = () => {
  const L = goal(), s = L.length ? Again.story(L[0], D, T) : "", has = waits.has(L); $("story").innerHTML = s; $("story").hidden = $("hwho").hidden = $("hang").hidden = !s || has;
  const n = waits.all().length; if (s) $("hwho").innerHTML = `<b>${E(L[0].say)}</b>${L[0].slug ? ` <a class="gr" href="https://www.genrank.com/ko-kr/e/${encodeURIComponent(L[0].slug)}"><span class="vh">${E(L[0].say)} </span>GenRank ${L[0].no}위</a>` : ""}${L.length > 1 ? ` 말고도 ${L.length - 1}가지` : ""}${n ? (L.length > 1 ? "를 더 걸어 두면" : "도 걸어 두면") : ""}`; $("hook").hidden = !s && !n; const q = (s ? L : waits.all()).find(o => (D.qs || {})[o.item]), c = $("hook").querySelector(".cite a"); if (q && c) { c.href = D.qs[q.item]; c.textContent = "GenRank.com " + D.things[q.item]; }
};
$("hang").onclick = () => { waits.add(goal()); if (!waits.has(goal())) return $("hang").textContent = Notice.nosave; hook(); $("hookt").scrollIntoView({ block: "nearest" }) };
// AI에게 맡기기: 세일 날을 말해 주지 않던 AI에게, 그날 아침 먼저 알려 달라고 시킨다. 챗GPT는 글이 채워진 채로 열리고, 다른 AI에는 복사해서 붙여 넣는다
const askai = () => {
  const a = See.ask(mine, D, T, D.home); $("askai").hidden = !a; $("back").textContent = a ? "AI에게 맡기기" : "AI에게 되묻기"; $("said").textContent = ""; if (!a) return;
  $("askt").textContent = a[0]; $("askw").textContent = a[1]; $("askr").textContent = a[2]; $("gpt").href = `https://chatgpt.com/?q=${encodeURIComponent(a[0])}`;
};
const copy = async (t, ok, at = $("said")) => { try { await navigator.clipboard.writeText(t); at.textContent = ok } catch { at.textContent = t } };
$("gpt").onclick = () => copy($("askt").textContent, "챗GPT에서 보내기만 누르면 돼요. 글이 비어 있으면 붙여 넣으세요. 복사해 뒀어요.");
$("copy").onclick = () => copy($("askt").textContent, "복사했어요. 쓰던 AI 대화창에 붙여 넣고 보내면 돼요.");
const again = at => copy(See.back(mine, D, T, D.home), "복사했어요. 쓰던 AI 대화창에 붙여 넣으면 세일 날까지 따져서 다시 골라 줘요.", at);
$("anew").onclick = () => again(); $("back").onclick = () => $("askai").hidden ? again($("msg")) : $("askai").scrollIntoView({ behavior: still ? "auto" : "smooth" });
// ---------- 여기서부터는 위에서 쓰는 것들 ----------
const W = When, { E, G } = See, D = JSON.parse($("data").textContent), T = W.today(), MAX = 365;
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

// ---------- 붙여 넣은 답 ----------
// 이름표 천여 개는 처음 화면을 그린 뒤에 받는다
let got = null;
const names = () => got ||= self.NAMES ? Promise.resolve() : Notice.get(D.names).catch(e => { got = null; throw e });
const book = () => Paste.ready(NAMES).N;
// 실에 매단 가격표: 감고, 풀고, 흔들리는 일은 thread.js가 한다
const waits = Again({ box, D, T, bar: $("bar"), hook: { hung: $("hung"), title: $("hookt") }, book });
$("bar").onclick = e => { const L = waits.all(); if (!L.length) return; e.preventDefault(); show(L, "wait"); look() };
// 큰 가격표의 말. 기다리던 것이 드디어 세일이면 "지금이 세일이에요" 대신 "9일 참기 성공"
const prize = () => { const b = See.best(mine, D, T); return from !== "sample" && b.top && !b.k ? waits.won(waits.all().find(o => o.say === b.hot[0].say)) : 0 };
const label = () => { const t = See.tag(mine, D, T), n = prize(); return n ? [t[0], Again.day(n), "참기 성공", ...t.slice(3)] : t };
const thread = Thread({ rows: $("rows"), now: $("now"), tag: $("tag"), list: () => mine, big: k => k ? See.then(mine, D, T, k) : label(), D, T, max: MAX });
Sway([$("rows"), $("tag"), $("shelf"), { style: { setProperty: (_, a) => harp.sway(+a) } }]);
// 못 참겠어요: 실을 끊고 기다리지 않을 때의 답을 낸다. 움직임은 cut.js, 답은 See.quit
const tie = () => { drawn = false; $("tag").h = $("one").h = $("rows").h = ""; show(mine, from) };
Cut({ rows: $("rows"), btn: $("cut"), stop: () => { thread.halt(); names().catch(() => {}) }, answer: async () => {
  try { await names() } catch { tie(); return $("tip").textContent = Notice.failed }
  const q = See.quit(mine, book(), D, T), n = document.createElement("div"); n.innerHTML = See.big(q.big); $("one").innerHTML = q.under; n.firstChild.classList.add("flip"); $("tag").replaceChildren(...n.childNodes);
  $("go").hidden = $("alt").hidden = $("wk").hidden = true; $("shop").hidden = !q.a || !S[q.a.sale].u; if (q.a) $("shop").innerHTML = `<a href="${E(S[q.a.sale].u)}" target="_blank" rel="noopener">세일하는 곳 열기</a>`;
  $("cut").hidden = true; $("say").innerHTML = `실을 끊었어요. <button type="button" id="tie">다시 묶기</button>`; $("tie").onclick = tie; if ($("tag").getBoundingClientRect().bottom > innerHeight) look();
} });
// 결제하는 척: 내밀면 실이 붙잡거나 보내 준다(pay.js). 답은 큰 가격표와 같다
const act = Pay({ box: $("pay"), stage: $("payb"), card: $("payc"), rope: $("payr"), word: $("payw"), note: $("payn"), tag: label, later: hold => { const go = !hold && !$("shop").hidden; $("payl").hidden = !hold && !go; $("payl").textContent = go ? "세일하는 곳 열기" : "알림 받기"; $("payl").onclick = () => { $("pay").close(); (go ? $("shop").firstChild : $("cal")).click() } } });
$("act").onclick = $("act0").onclick = act; $("payx").onclick = () => $("pay").close();
const calm = $("say").innerHTML;
const hero = $("see"), note = { try: n => `<b>보기로 넣은 ${n}가지</b>예요.`, sent: n => `<b>받은 ${n}가지</b>예요.`, wait: n => `<b>기다리는 ${n}가지</b>예요.`, pick: n => `<b>고른 ${n}가지</b>예요.`, shot: n => `<b>캡처에서 ${n}가지</b>를 찾았어요.`, paste: n => `<b>${n}가지</b>를 찾았어요.`,
  top: () => `<b>${E(D.things[mine[0].item])}</b> AI 추천 1~${Math.max(...mine.map(o => o.no))}위예요.`, kept: n => { const away = T - (JSON.parse(box.get("mine") || "{}").t ?? T); return `<b>${away ? `${day(away)} 전에` : "아까"} 넣은 ${n}가지</b>예요.` } };
const src = () => {
  if (from === "sample") return $("src").innerHTML = `<b>보기</b> <span>AI에게 <a href="${See.GR}/q/${E(D.q)}">“${E(D.ask)}”</a></span>`;
  $("src").innerHTML = `<span>${note[from](mine.length)}</span><button type="button" id="edit">고치기</button><button type="button" id="drop">지우기</button>`;
  $("edit").onclick = () => type($("ans").value.trim() || mine.map(o => o.say).join("\n"));
  $("drop").onclick = () => { if (from === "wait") box.set("wait", null), waits.draw(); box.set("mine", null); pick.clear(); $("ans").value = ""; plain(); show(D.sample, "sample") };
};
// 붙여 넣는 칸은 쓸 때만 나온다. 쓰고 있는 동안에는 감추지 않는다
let before = null;
const clear = () => { for (const x of ["paper", "out", "oops", "till", "scan"]) $(x).hidden = true; $("put").parentNode.classList.remove("see"); $("put").textContent = "AI 답 붙여 넣기" };
const type = (t = "", tip = "") => { if (mine.length) before = [mine, from]; $("ans").hidden = false; $("ans").value = t; $("tip").textContent = tip; $("ans").focus(); if (!t) clear(), hint.few(), names().catch(() => {}); scrollBy({ top: $("box").getBoundingClientRect().top - 8, behavior: still ? "auto" : "smooth" }) };      // 자판이 올라와도 칸과 답이 보이게 맨 위로
// 이름을 다 적었으면 자판을 내리고 답으로 간다: "답 보기" 단추나 자판의 이동 단추
const done = async () => { clearTimeout(wait); const t = $("ans").value; $("ans").blur(); await read(t); if (mine.length) look() };
const hint = Hint({ at: $("guess"), things: I.map(i => i.n), names: () => self.NAMES ? NAMES.names.map(n => n[0]) : [], pick: x => { $("ans").value = x; done() } });
$("ans").addEventListener("keydown", e => { if (e.key === "Enter" && !e.isComposing && !$("ans").value.includes("\n")) e.preventDefault(), done() });
const fill = (i, html) => { const x = $(i); if (x.h !== html) x.h = x.innerHTML = html };      // 같은 것을 또 그리면 가격표가 다시 매달리니, 달라졌을 때만
let drawn = !!BUILT && W.num(BUILT) === T;      // 오늘 만든 쪽이면 보기는 이미 그려져 있다
const urgent = () => { const o = See.alt(mine, book(), D, T); if (o) $("alt").innerHTML = See.other(o, D, T), $("alt").hidden = false };
// 가격표가 달린 답과 "며칠 참아요"가 한 화면에 들어오게. 목록이 길면 답이 보이는 데까지만
const look = () => { const a = $("box").getBoundingClientRect(), z = ($("out").hidden ? $("box") : $("tag")).getBoundingClientRect(); scrollBy({ top: Math.min(a.top - 12, Math.max(a.top - 12, z.bottom - innerHeight + 16)), behavior: still ? "auto" : "smooth" }) };
[...$("try").querySelectorAll("button:not(#type,#demo)")].forEach((b, k) => b.onclick = () => { $("ans").value = D.tries[k]; read(D.tries[k], "try").then(look) });
$("type").onclick = () => type("", "버즈4 프로처럼 제품 이름만 적어도 돼요.");
let wait = 0;
$("ans").addEventListener("input", () => { clearTimeout(wait); wait = setTimeout(() => $("ans").value.trim() ? (names().then(() => hint.show($("ans").value)).catch(() => {}), read($("ans").value)) : (clear(), hint.few()), 250) });
// 아무것도 안 적고 나가면 보던 것으로 돌아간다. 누르던 단추가 밀려나지 않게 조금 뒤에
$("ans").addEventListener("blur", () => setTimeout(() => { if (!$("ans").value.trim() && document.activeElement !== $("ans") && $("paper").hidden) show(...before || [D.sample, "sample"]) }, 300));
// 복사해 둔 것이 글이면 글로, 그림이면 캡처로 읽는다
const picture = async () => { for (const x of await navigator.clipboard.read()) { const t = x.types.find(t => t.startsWith("image/")); if (t) return x.getType(t) } throw 0 };
$("put").onclick = async () => { if ($("put").parentNode.classList.contains("see")) return done(); try { const t = await navigator.clipboard.readText(); if (!t.trim()) return shot(await picture()); $("ans").value = t; $("ans").blur(); await read(t); look() } catch { type("", "위 칸을 길게 눌러 붙여 넣어 주세요.") } };
$("snap").onclick = () => { Shot.warm().catch(() => {}); $("pic").value = ""; $("pic").click() };      // 사진을 고르는 동안 글자 읽는 것을 미리 받아 둔다
$("pic").onchange = () => shot($("pic").files[0]);
$("demo").onclick = async () => { Shot.warm().catch(() => {}); try { shot(await (await fetch(D.shot)).blob()) } catch { oops(Notice.photo.failed, $("demo").onclick) } };
// 컴퓨터에서는 아무 데서나 Ctrl+V만 누르거나, 캡처를 끌어다 놓아도 된다
const image = d => [...d?.files || []].find(f => f.type.startsWith("image/"));
addEventListener("paste", e => { const p = image(e.clipboardData); if (p) return e.preventDefault(), shot(p); if (/^(?:TEXTAREA|INPUT)$/.test(e.target.tagName)) return; const t = e.clipboardData?.getData("text"); if (t?.trim()) { $("ans").value = t; read(t).then(look) } });
addEventListener("dragover", e => { if ([...e.dataTransfer.types].includes("Files")) e.preventDefault() });
addEventListener("drop", e => { const p = image(e.dataTransfer); if (p) e.preventDefault(), shot(p) });
const link = () => bare() + "#see=" + mine.map(o => o.slug ? (o.top ? "." : "") + encodeURIComponent(o.slug) : `!${o.tie || o.sale}!${encodeURIComponent(o.say)}`).join(",");
$("cal").onclick = () => {
  const { k, z, hot, may, lead } = See.best(mine, D, T), far = See.later(mine, D, T), feed = s => `${BASE}/sale/${s}/sale.ics`, L = far ? [far.o] : lead ? [lead] : hot;
  if (far) far.p[2] === "무렵" ? Send.wait(S[far.o.sale].n, feed(far.o.sale), $("msg")) : Send.cal(far.p[0], `${far.o.say} 세일${far.p[2] === "쯤" ? " (어림)" : ""}`, $("msg"), feed(far.o.sale));
  else if (may) Send.wait(S[hot[0].sale].n, feed(hot[0].sale), $("msg"));
  else Send.cal(k ? T + k : See.on(hot[0], D, T)[1] ?? T, `${k ? "" : "마지막 날: "}${L.map(o => o.say).slice(0, 3).join(", ")} 세일${k && z ? " (어림)" : ""}`, $("msg"));
  if (k || may || far) { waits.add(L); hook(); const p = document.createElement("span"); p.className = "feed"; p.textContent = "걸이에도 걸어 뒀어요. 다음에 열면 실이 짧아져 있어요."; $("msg").append(p) }
};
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
    b.querySelector("em").textContent = a ? `${a}위가 세일` : W.label(i.s[0] ? S[i.s[0]].p : [], T, d)[1];
    const g = b.firstElementChild; if (picking) g.setAttribute("role", "button"), g.setAttribute("aria-pressed", sel); else g.removeAttribute("role"), g.removeAttribute("aria-pressed");
    b.hidden = wide ? !fit(i) || !all && !picking && n++ >= FEW : n++ >= SIX;
  }
  $("shelf").classList.toggle("calm", wide && group === "*");      // 다 세일하는 것뿐이면 빨강을 한 단계 낮춘다
  const left = !wide || all || picking ? 0 : n - FEW; $("more").hidden = left < 1; $("more").textContent = `${left}가지 더 보기`;
  $("nred").textContent = I.filter(i => red(i, d)).length; $("empty").hidden = !wide || group !== "*" || I.some(fit);
  if (hit && was >= 0 && navigator.vibrate && navigator.userActivation?.hasBeenActive) navigator.vibrate(12);
  was = d;
};
const set = k => { k = Math.max(0, Math.min(MAX, k)); if (k === d && was >= 0) return; d = k; say(); paint(); harp.at(k, drag || !tape.classList.contains("free")) };
// 하프: 세일 날을 아는 물건마다 실 한 줄. 줄자를 당기면 모든 실이 함께 짧아진다(harp.js)
const harp = Harp({ box: $("harp"), T, items: D.harp.map(k => I.find(i => i.id === k)).filter(i => W.next(S[i.s[0]].p, T)).map(i => ({ id: i.id, n: i.n, p: S[i.s[0]].p })), open: i => `${BASE}/p/${i.id}/${TAIL}` });
$("all").onclick = () => { harp.all(); $("pullme").textContent = "소리가 안 들리면 휴대폰의 무음을 풀어 보세요." };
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
let aim = 0, near = false;
const want = k => { aim = k; if (near || !self.IntersectionObserver) aim = null, go(k, 700) };
if (self.IntersectionObserver) new IntersectionObserver(([e]) => { near = e.isIntersecting; if (near && aim !== null) { const k = aim; aim = null; setTimeout(() => go(k, 900), still ? 0 : 250) } }, { threshold: .9 }).observe(tape);

// 단톡방에 알리기: 보내기 전에 어떻게 보이는지 그림과 글을 먼저 보여 준다
let file = null;
const chat = () => (prize() ? `${Again.day(prize())} 참기 성공! ` : "") + See.tell(mine, D, T) + " AI한테 물어본 거 있으면 사기 전에 여기 넣어 봐.";
const box_ = $("card"), can = () => { try { return !!navigator.canShare?.({ files: [file] }) } catch { return false } };
$("tell").onclick = async () => {
  const b = See.best(mine, D, T), text = chat(), hot = o => b.hot.includes(o) && (b.top || b.may), hue = o => { const c = W.chip(o.sale ? W.next(S[o.sale].p, T) : null, T)[0]; return c === "no" ? "" : c || "no" };
  const one = from !== "shot" && (b.lead || mine.length === 1 && mine[0].item && mine[0]), tag = label();      // 캡처는 그 캡처에 가격표를 달아 돌려보낸다 if (one) tag[3] = tag[3].replace(one.say + ". ", "");
  const rows = (from === "shot" ? mine : mine.filter(o => o !== one).sort((x, y) => hot(y) - hot(x))).map(o => [o.say, W.label(o.sale ? S[o.sale].p : [], T, 0)[1], hue(o), o.slug ? `AI ${o.ai}곳 추천, ${D.things[o.item]} ${o.no}위` : "", o.cut, o.tip]);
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
  if (location.hash === "#shared") try { const c = await caches.open("shared"), r = await c.match(BASE + "/shared"); if (r) { await c.delete(BASE + "/shared"); plain(); if (/^image/.test(r.headers.get("content-type"))) return shot(await r.blob()); const t = await r.text(); $("ans").value = t; await read(t); return look() } } catch {}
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
  show(D.sample, "sample"); paint(); thread.demo();
};
open(); if (waits.all().length) names().then(waits.draw).catch(() => {});      // 새 주의 순위와 견주려면 이름표가 있어야 한다
addEventListener("pageshow", e => { if (e.persisted) { tape.scrollLeft = d * CELL; if (W.today() !== T) location.reload() } });
}
