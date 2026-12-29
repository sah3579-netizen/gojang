// "나만 안 돼요?": 누른 것의 상태 페이지에 보는 사람의 브라우저가 바로 묻고, 같은 일을 하는 곳 가운데 지금 되는 곳을 AI가 많이 추천한 차례로 열어 준다.
// 우리 서버도 열쇠도 거치지 않는다. 무엇을 눌렀는지 우리는 모른다.
(() => {
  const WORD = { none: "정상", minor: "일부 고장", major: "큰 고장", critical: "전체 고장", maintenance: "점검 중" };
  const RANK = { operational: "none", degraded_performance: "minor", partial_outage: "major", major_outage: "critical", under_maintenance: "maintenance" }, HARD = ["none", "maintenance", "minor", "major", "critical"];
  // 한 곳에 묻는다. { state, word, what: [고장 난 부분이나 글 제목], since } 또는 직접 봐야 하는 곳은 null
  window.askNow = async rec => {
    if (!rec.l) return null;
    const out = (state, what = [], since = null) => ({ state, word: WORD[state], what, since });
    const root = new URL("/", rec.url).href, [kind, product] = rec.l.split(":");
    const path = { page: "api/v2/summary.json", slack: "api/v2.0.0/current", better: "index.json", google: "appsstatus/dashboard/incidents.json" }[kind];
    const stop = new AbortController(), late = setTimeout(() => stop.abort(), 8000);
    try {
      if (location.search.includes("state=noask")) throw 0;        // 못 읽었을 때의 화면을 미리 보기
      const r = await fetch(root + path, { signal: stop.signal, credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store" });
      if (!r.ok) throw r.status;
      const j = await r.json();
      if (kind === "slack") return out(j.status === "ok" ? "none" : (j.active_incidents || []).some(i => i.type === "outage") ? "major" : "minor", (j.active_incidents || []).map(i => i.title), j.active_incidents?.[0]?.date_created);
      if (kind === "better") return out({ operational: "none", degraded: "minor", downtime: "critical", maintenance: "maintenance" }[j.data.attributes.aggregate_state] || "minor");
      if (kind === "google") { const now = j.filter(i => !i.end && (i.affected_products || []).some(p => p.title === product)); return out(now.length ? "minor" : "none", now.map(i => i.external_desc?.split("\n")[0]).filter(Boolean), now[0]?.begin); }
      const news = (j.incidents || []).filter(i => !["resolved", "postmortem"].includes(i.status));
      if (!rec.p) return out(WORD[j.status.indicator] ? j.status.indicator : "minor", news.map(i => i.name), news[0]?.started_at || news[0]?.created_at);
      // 여러 제품을 한곳에 올리는 회사는 이 제품의 부품만 본다
      const mine = (j.components || []).filter(c => new RegExp(rec.p).test(c.name)), state = mine.map(c => RANK[c.status] || "none").sort((a, b) => HARD.indexOf(b) - HARD.indexOf(a))[0] || "none";
      return out(state, state === "none" ? [] : news.length ? news.map(i => i.name) : mine.filter(c => RANK[c.status] !== "none").map(c => c.name), state === "none" ? null : news[0]?.started_at || news[0]?.created_at);
    } finally { clearTimeout(late); }
  };
  window.askedAt = (t = new Date()) => `${t.getHours()}시 ${t.getMinutes()}분`;

  const box = document.querySelector("#only");
  if (!box) return;
  const $ = (s, r = box) => r.querySelector(s), all = (s, r = box) => [...r.querySelectorAll(s)];
  const D = JSON.parse(document.querySelector("#d").textContent), O = D.only, I = O.items;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const last = w => w.replace(/\)$/, "").slice(-1), code = w => last(w).charCodeAt(0) - 0xAC00, kor = w => code(w) >= 0 && code(w) < 11172;
  const jo = (w, a, b) => (kor(w) ? code(w) % 28 : "lmnr136780".includes(last(w).toLowerCase())) ? a : b;
  const ans = $("#ans"), sum = $("#sum"), got = new Map();        // 물은 쪽마다 { a: 답, t: 물은 때 }
  const key = i => I[i].url + I[i].l + (I[i].p || "");
  const ask = async (i, fresh) => {
    const k = key(i), old = got.get(k);
    if (old && !fresh && Date.now() - old.t < 60000) return old.p;
    const p = (async () => { try { return await askNow(I[i]); } catch { return null; } })();
    got.set(k, { t: Date.now(), p }); return p;
  };
  const down = a => a && a.state !== "none";

  // ---- 단추: 열자마자 지금 상태를 묻는다 ----
  const tiles = () => all(".tile[data-i]").filter(t => t.offsetParent);
  const light = (t, a) => { t.classList.remove("ok", "bad", "na"); t.classList.add(!a ? "na" : down(a) ? "bad" : "ok"); $("i", t).textContent = !a ? "직접 보기" : a.word; };
  const survey = async fresh => {
    if (!sum) return;
    const l = tiles(), res = await Promise.all(l.map(async t => { const a = await ask(t.dataset.i, fresh); light(t, a); return [t.dataset.i, a]; }));
    const bad = res.filter(([, a]) => down(a)), ok = res.filter(([, a]) => a && !down(a)).length;
    sum.innerHTML = !ok && !bad.length ? "지금은 상태 페이지에 못 물어봤어요. 인터넷을 확인해 주세요." : bad.length ? `${askedAt()} 지금 <b>${bad.map(([i]) => esc(I[i].name)).join(", ")}</b> 고장이에요.` : `${askedAt()} 지금 ${ok}곳 모두 정상이래요.`;
  };

  // ---- 답 ----
  let cur = null, watch = null, past = null;                       // past: 지난 고장 때로 돌아가 묻기 { h, say }
  const broken = (i, h) => (D.recs[I[i].r]?.h || []).filter(x => x[0] <= h && h < x[1]).sort((a, b) => b[1] - b[0] - (a[1] - a[0]))[0];
  const then_ = (i, h) => { const x = broken(i, h); return { state: x ? "minor" : "none", word: x ? "고장" : "정상", what: x ? [x[3]] : [], range: x && x[5] }; };
  const alts = (i, state) => I[i].alts.map(([j, pct, both]) => ({ j, pct, both, a: state(j) }));
  const card = (i, x) => `<li><a class="alt" href="${esc(I[x.j].open)}" target="_blank" rel="noopener"><b>${esc(I[x.j].name)}</b> <span>${!x.a ? "상태는 직접 봐야 해요" : past ? "그때 정상" : "지금 정상"}, AI 답 ${x.pct}%에 나온 곳${I[i].h >= 5 && x.both >= 0 ? `<br>${esc(I[i].name)}${jo(I[i].name, "이", "가")} 고장 난 ${I[i].h}시간 가운데 ${x.both ? `${x.both}시간만 같이 고장` : "같이 고장 난 적 없음"}` : ""}</span> <i>열기</i></a></li>`;
  const show = async (i, fresh) => {
    cur = i; const x = I[i], w = x.name, me = {}; ans.turn = me;
    all(".tile").forEach(t => { t.classList.toggle("on", t.dataset.i === i); if (t.dataset.i === i) setTimeout(() => t.parentNode.scrollTo?.({ left: t.offsetLeft - t.parentNode.offsetLeft - 20 })); }); ans.hidden = false; box.classList.add("asked");
    if (!past) $("#big").innerHTML = `${esc(w)}에 묻는 중…`;
    const a = past ? then_(i, past.h) : await ask(i, fresh);
    if (ans.turn !== me) return;
    const t = all(".tile[data-i]").find(t => t.dataset.i === i); if (t && !past) light(t, a);
    const bad = down(a), hard = bad && ["major", "critical"].includes(a.state);
    $("#when").hidden = !past; $("#when").innerHTML = past ? `${esc(past.say)}에 물었다면 <button class="again" id="today">지금으로</button>` : "";
    if (past) $("#today").onclick = () => { past = null; show(i); };
    $("#big").innerHTML = !a ? `${esc(w)}${jo(w, "은", "는")} 직접 봐야 해요.` : a.state === "maintenance" ? "<b>아니요,</b> 지금 점검 중이에요." : bad ? `<b>아니요,</b> ${hard ? "다 안 돼요." : "다들 그래요."}` : "<b>네,</b> 나만 안 돼요.";
    ans.className = bad ? "bad" : "";
    const page = `<a href="${esc(x.url)}" rel="noopener">상태 페이지</a>`, since = a?.since && new Date(a.since), when = since && !isNaN(since) ? `${since.toDateString() === new Date().toDateString() ? "" : `${since.getMonth() + 1}월 ${since.getDate()}일 `}${askedAt(since)}부터 ` : "";
    $("#why").innerHTML = !a ? `이 회사는 다른 사이트에서 묻는 것을 막아 두었어요. ${page}를 열어 보세요.`
      : bad ? `${esc(w)} ${page}에 ${past ? "고장 글이" : `${when}‘${esc(a.word)}’${jo(a.word, "이라고", "라고")}`} ${past ? "걸려 있던 때예요" : "떠 있어요"}.${a.what.length ? ` <span lang="en">${esc(a.what[0].slice(0, 110))}</span>${a.range ? `, ${esc(a.range)}` : ""}` : ""}`
        : `${esc(w)}${jo(w, "은", "는")} ${past ? "그때" : `${askedAt()} 지금`} 정상이래요(${page}).${past ? "" : " 회사가 고장 글을 늦게 올리기도 해요."}`;
    $("#tips").hidden = bad || !a || !!past;
    // 지금 되는 곳: 같은 일을 하는 곳만, AI 답에 많이 나온 차례
    const list = $("#alts"), h3 = $("#altsay");
    if (!past) await Promise.all(x.alts.slice(0, 6).map(([j]) => ask(j)));
    const state = {}; if (!past) for (const [j] of x.alts.slice(0, 6)) state[j] = await ask(j);
    if (ans.turn !== me) return;
    // 정상이라고 답한 곳 먼저. 모자라면 상태를 못 물어보는 곳으로 채운다
    const can = alts(i, j => past ? I[j].r ? then_(j, past.h) : null : state[j]).filter(o => !down(o.a)), up = [...can.filter(o => o.a), ...can.filter(o => !o.a)].slice(0, 3);
    h3.hidden = list.hidden = !up.length; h3.textContent = bad && up[0]?.a ? `${past ? "그때" : "지금"} 되는 ${x.job}` : `${bad ? "" : "급하면 "}대신 쓸 ${x.job}`;
    list.innerHTML = up.map(o => card(i, o)).join("");
    $("#carry").hidden = !x.write || !up.length;
    $("#none").hidden = !!up.length; $("#none").textContent = `같은 일을 하면서 ${past ? "그때" : "지금"} 정상이라고 답한 곳을 못 찾았어요.`;
    $("#watch").hidden = !a || !!past; if (!watch) $("#watch").textContent = bad ? "고쳐지면 소리로 알려 주기" : "고장 글이 뜨면 소리로 알려 주기";
    $("#tell").hidden = !a || !!past;
    ans.say = `${w} ${past ? "" : `${askedAt()} 지금 `}${bad ? `고장이래요(${a.word}). 나만 안 되는 거 아니에요.` : "정상이래요."}${up.some(o => o.a) ? ` 지금 되는 곳: ${up.filter(o => o.a).map(o => I[o.j].name).join(", ")}.` : ""}`;
  };
  const pickOne = i => { past = null; stopWatch(); history.replaceState(null, "", "#" + i); show(i); ans.scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); };
  all(".tile[data-i]").forEach(t => t.onclick = e => { if (e.metaKey || e.ctrlKey) return; e.preventDefault(); pickOne(t.dataset.i); });
  const more = $("#more"); if (more) more.onclick = () => { box.classList.add("whole"); more.remove(); survey(); };

  // ---- 쓰던 글 옮기기: 여는 순간 복사한다 ----
  $("#alts").addEventListener("click", e => { const a = e.target.closest("a"), v = $("#words").value.trim(); if (!a || !v) return; navigator.clipboard?.writeText(v).then(() => { $("#copied").textContent = "복사했어요. 열리면 붙여 넣으세요."; }, () => { $("#copied").textContent = "복사를 못 했어요. 글을 길게 눌러 복사해 주세요."; }); });

  // ---- 계속 지켜보기: 이 화면을 열어 둔 동안 1분마다 다시 묻는다 ----
  let ctx = null;
  const ding = () => { try { ctx ??= new (window.AudioContext || window.webkitAudioContext)(); [0, .18, .36].forEach((t, k) => { const o = ctx.createOscillator(), g = ctx.createGain(), at = ctx.currentTime + t; o.frequency.value = [660, 880, 1320][k]; g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(.35, at + .01); g.gain.exponentialRampToValueAtTime(.001, at + .5); o.connect(g); g.connect(ctx.destination); o.start(at); o.stop(at + .55); }); navigator.vibrate?.([120, 60, 120]); } catch { /* 소리가 막힌 브라우저 */ } };
  const TITLE = document.title;
  function stopWatch() { if (!watch) return; clearInterval(watch); watch = null; $("#watch").setAttribute("aria-pressed", "false"); document.title = TITLE; }
  $("#watch").onclick = async () => {
    if (watch) { stopWatch(); return show(cur); }
    const i = cur, was = down(await ask(i)); ctx ??= new (window.AudioContext || window.webkitAudioContext)(); ctx.resume();
    $("#watch").setAttribute("aria-pressed", "true"); $("#watch").textContent = "1분마다 묻는 중. 누르면 그만";
    watch = setInterval(async () => { const a = await ask(i, true); if (!a || down(a) === was) return; stopWatch(); ding(); document.title = `${I[i].name} ${was ? "돌아왔어요" : "고장 났어요"}`; show(i); }, 60000);
  };
  $("#tell").onclick = async () => {
    const url = location.origin + location.pathname + (box.dataset.one ? "" : "#" + cur), b = $("#tell");
    try { if (navigator.share && innerWidth < 1000) return await navigator.share({ text: ans.say, url }); await navigator.clipboard.writeText(`${ans.say} ${url}`); b.textContent = "복사했어요. 붙여 넣으세요"; } catch (x) { if (x?.name !== "AbortError") b.textContent = "주소창의 주소를 복사하세요"; }
  };

  // ---- 지난 고장 때로 돌아가 물어보기: 달력에서 부른다. 회사가 올렸던 글로 답한다 ----
  box.back = (i, h, say) => { stopWatch(); past = { h, say }; show(i); box.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" }); };
  box.can = i => !!I[i];
  const from = () => { const i = box.dataset.one || decodeURIComponent(location.hash.slice(1)); if (I[i]) { past = null; show(i); } };
  addEventListener("hashchange", from); from();
  if (!document.hidden) survey(); else addEventListener("visibilitychange", () => survey(), { once: true });
})();
