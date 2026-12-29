// "나만 안 돼요?": 누른 것을 두 군데에 묻는다. ① 그 회사(상태 페이지) ② 이 기기(그 서비스까지 닿는지).
// 둘을 견줘 회사 고장인지, 내 인터넷인지, 앱이나 로그인인지 가려내고, 같은 일을 하는 곳 가운데 지금 되는 곳을 AI가 많이 추천한 차례로 연다.
// 우리 서버도 열쇠도 거치지 않는다. 무엇을 눌렀는지 우리는 모른다.
(() => {
  const WORD = { none: "정상", minor: "일부 고장", major: "큰 고장", critical: "전체 고장", maintenance: "점검 중" };
  const RANK = { operational: "none", degraded_performance: "minor", partial_outage: "major", major_outage: "critical", under_maintenance: "maintenance" }, HARD = ["none", "maintenance", "minor", "major", "critical"];
  const TEST = new URLSearchParams(location.search).get("state");      // 잘 안 될 때의 화면을 미리 보기: noask, blocked, offline
  // 회사에 묻는다. { state, word, what: [고장 난 부분이나 글 제목], since } 또는 직접 봐야 하는 곳은 null
  window.askNow = async rec => {
    if (!rec.l) return null;
    const out = (state, what = [], since = null) => ({ state, word: WORD[state], what, since });
    const root = new URL("/", rec.url).href, [kind, product] = rec.l.split(":");
    const path = { page: "api/v2/summary.json", slack: "api/v2.0.0/current", better: "index.json", google: "appsstatus/dashboard/incidents.json" }[kind];
    const stop = new AbortController(), late = setTimeout(() => stop.abort(), 8000);
    try {
      if (TEST === "noask" || TEST === "offline") throw 0;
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

  // 한 번 열어 본 쪽은 인터넷이 끊겨도 열린다. 가장 흔한 "나만 안 돼요"가 내 인터넷이라서
  const HOME = new URL(".", document.querySelector('link[rel="manifest"]').href).href;
  navigator.serviceWorker?.register(HOME + "sw.js").catch(() => { /* 막힌 브라우저에서는 그냥 연다 */ });

  const box = document.querySelector("#only");
  if (!box) return;
  const $ = (s, r = box) => r.querySelector(s), all = (s, r = box) => [...r.querySelectorAll(s)];
  const D = JSON.parse(document.querySelector("#d").textContent), O = D.only, I = O.items;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const last = w => w.replace(/\)$/, "").slice(-1), code = w => last(w).charCodeAt(0) - 0xAC00, kor = w => code(w) >= 0 && code(w) < 11172;
  const jo = (w, a, b) => (kor(w) ? code(w) % 28 : "lmnr136780".includes(last(w).toLowerCase())) ? a : b;
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches, slide = calm ? "auto" : "smooth";
  const HERE = !matchMedia("(pointer: coarse)").matches ? "이 컴퓨터" : Math.min(screen.width, screen.height) < 600 ? "이 휴대폰" : "이 태블릿";
  const ans = $("#ans"), sum = $("#sum"), others = $("#others");
  // 같은 물음은 1분 동안 한 번만 보낸다
  const memo = f => { const got = new Map(); return (k, fresh, ...a) => { const old = got.get(k); if (old && !fresh && Date.now() - old.t < 60000) return old.p; const p = f(...a); got.set(k, { t: Date.now(), p }); return p; }; };
  const asked = memo(async i => { try { return await askNow(I[i]); } catch { return { fail: true }; } }), ask = (i, fresh) => asked(I[i].url + I[i].l + (I[i].p || ""), fresh, i);
  // 이 기기에서 그 서비스까지 닿는지. 작은 아이콘 하나를 불러 왔는지만 본다(내용은 못 본다). 닿으면 걸린 초, 아니면 null
  const touch = async u => {
    const t = performance.now(), stop = new AbortController(), late = setTimeout(() => stop.abort(), 8000);
    try { if (TEST === "offline" || TEST === "blocked" && u === I[cur]?.ping) throw 0; await fetch(u, { mode: "no-cors", cache: "no-store", credentials: "omit", referrerPolicy: "no-referrer", signal: stop.signal }); return (performance.now() - t) / 1000; }
    catch { return null; } finally { clearTimeout(late); }
  };
  const touched = memo(touch), reach = (i, fresh) => touched(I[i].ping, fresh, I[i].ping);
  const online = async () => navigator.onLine !== false && await touch(HOME + "manifest.webmanifest?here=" + Date.now()) !== null;
  const known = a => a && !a.fail, down = a => known(a) && a.state !== "none";

  // ---- 단추: 열자마자 지금 상태를 묻는다 ----
  const tiles = () => all(".tile[data-i]").filter(t => t.offsetParent);
  const light = (t, a) => { t.classList.remove("ok", "bad", "na"); t.classList.add(!known(a) ? "na" : down(a) ? "bad" : "ok"); $("i", t).textContent = down(a) ? a.word : ""; };       // 고장 난 곳만 말한다
  const survey = async fresh => {
    if (!sum) return;
    const l = tiles(), res = await Promise.all(l.map(async t => { const a = await ask(t.dataset.i, fresh); light(t, a); return [t.dataset.i, a]; }));
    const bad = res.filter(([, a]) => down(a)), ok = res.filter(([, a]) => known(a) && !down(a)).length;
    sum.innerHTML = !ok && !bad.length ? (await online() ? "지금은 회사들에 못 물어봤어요. 눌러 보면 이 기기에서 닿는지는 알 수 있어요." : "<b>지금 인터넷이 끊겨 있어요.</b> 아무것도 안 되는 게 맞아요.") : bad.length ? `${askedAt()} 지금 <b>${bad.map(([i]) => esc(I[i].name)).join(", ")}</b> 고장이에요.` : `${askedAt()} 지금 고장 글이 뜬 곳은 없어요.`;
  };

  // ---- 길: 이 기기에서 그 서비스까지. 끊긴 자리가 빨갛다 ----
  const road = (p, kind, say, name, state) => { p.className = "road " + kind; $(".ln em", p).textContent = say; $(".sv b", p).textContent = name; $(".sv i", p).textContent = state; };
  // 첫 화면의 보기 셋. 휴대폰에서는 한 줄씩 돌아가며, 컴퓨터에서는 셋을 한꺼번에 보여 준다
  const cases = all("#hero .case"); let turn = 0;
  if (cases.length && !calm) setInterval(() => { if (box.classList.contains("asked") || document.hidden) return; turn++; cases.forEach((c, k) => c.classList.toggle("on", k === turn % cases.length)); }, 2600);

  // ---- 답 ----
  const FIX = {
    app: ["새로고침하거나 앱을 껐다 켜 보세요.", "로그아웃했다가 다시 로그인해 보세요.", HERE === "이 컴퓨터" ? "다른 브라우저로 열어 보세요. 되면 확장 프로그램 탓이에요." : "앱이 안 되면 브라우저로, 브라우저가 안 되면 앱으로 열어 보세요."],
    net: ["와이파이를 끄고 휴대폰 데이터로 열어 보세요.", "회사나 학교 인터넷이면 막아 둔 곳일 수 있어요. 전산 담당에게 물어보세요.", "VPN이나 광고 차단을 켰다면 꺼 보세요."],
    cut: ["와이파이를 껐다 켜거나 휴대폰 데이터로 바꿔 보세요.", "비행기 모드가 켜져 있는지 보세요.", "공유기 전원을 뽑았다가 10초 뒤에 꽂아 보세요."],
  };
  let cur = null, watch = null, past = null;                       // past: 지난 고장 때로 돌아가 묻기 { h, say }
  const broken = (i, h) => (D.recs[I[i].r]?.h || []).filter(x => x[0] <= h && h < x[1]).sort((a, b) => b[1] - b[0] - (a[1] - a[0]))[0];
  const then_ = (i, h) => { if (!D.recs[I[i].r]) return null; const x = broken(i, h); return { state: x ? "minor" : "none", word: x ? "고장" : "정상", what: x ? [x[3]] : [], range: x && x[5] }; };
  // 대신 쓸 곳 하나. 비율은 그 이름의 GenRank.com 쪽으로, 나머지는 어디를 눌러도 그곳이 열린다
  const card = (i, x) => {
    const w = I[i].name, to = I[x.j], n = x.tog >= 0 ? x.tog : x.pct, both = I[i].h >= 5 && x.both >= 0 ? `, ${x.days >= 26 ? 30 : x.days}일 동안 같이 고장 ${x.both ? `${x.both}시간` : "난 적 없음"}` : "";
    return `<li class="alt"><b>${esc(to.name)}</b><a class="gr" style="--w:${n}%" href="https://www.genrank.com/ko-kr/e/${I[i].to[x.j]}" rel="noopener">${x.tog >= 0 ? `${esc(w)} 나온 AI 답 <em>${n}%</em>에 함께 나옴` : `AI 답 <em>${n}%</em>에 나옴`}<u></u></a><span>${past ? known(x.a) ? "그때 정상" : "기록 없는 곳" : known(x.a) ? "지금 정상" : "지금 닿아요"}${both}</span><a class="open" data-j="${x.j}" href="${esc(to.open)}" target="_blank" rel="noopener" aria-label="${esc(to.name)} 열기">열기</a></li>`;
  };
  const show = async (i, fresh) => {
    cur = i; const x = I[i], w = x.name, me = {}; ans.turn = me;
    all(".tile").forEach(t => t.classList.toggle("on", t.dataset.i === i)); ans.hidden = false; box.classList.add("asked"); if (others) others.hidden = false;
    const line = (kind, say, state) => road($("#path"), kind, say, w, state);
    if (!past) { $("#big").innerHTML = `${esc(w)}에 묻는 중…`; line("wait", "", ""); }
    const [a, m] = past ? [then_(i, past.h), 0] : await Promise.all([ask(i, fresh), reach(i, fresh)]);
    const cut = !past && m === null && !known(a) && !await online();     // 아무 데도 안 닿으면 인터넷이 끊긴 것
    if (ans.turn !== me) return;
    const t = all(".tile[data-i]").find(t => t.dataset.i === i); if (t && !past) light(t, a);
    const bad = down(a), hard = bad && ["major", "critical"].includes(a.state), far = m === null;
    $("#when").hidden = !past; $("#when").innerHTML = past ? `${esc(past.say)}에 물었다면 <button class="again" id="today">지금으로</button>` : "";
    if (past) $("#today").onclick = () => { past = null; mark(i); show(i); };
    const topic = `<b>${esc(w)}${jo(w, "은", "는")}</b>`;
    $("#big").innerHTML = cut ? "<b>인터넷이</b> 끊겼어요." : bad ? a.state === "maintenance" ? "<b>아니요,</b> 지금 점검 중이에요." : `<b>아니요,</b> ${hard ? "다 안 돼요." : "다들 그래요."}` : known(a) ? "<b>네,</b> 나만 안 돼요." : `${topic} ${far ? "안 열려요." : "열려 있어요."}`;
    ans.className = bad || cut ? "bad" : "";
    const page = s => `<a href="${esc(x.url)}" rel="noopener">${s}</a>`, since = a?.since && new Date(a.since), when = since && !isNaN(since) ? `${since.toDateString() === new Date().toDateString() ? "" : `${since.getMonth() + 1}월 ${since.getDate()}일 `}${askedAt(since)}부터 ` : "";
    // 어디가 끊겼나: 이 기기에서 그 서비스까지의 길을 그린다. 두 군데에 물은 답이 이 그림 하나에 들어 있다
    const sec = `${Math.max(.1, m || 0).toFixed(1)}초`;
    line(cut ? "cut" : bad ? "down" : past ? "ok" : far ? "net" : known(a) ? "app" : "na", cut ? "여기서 끊겼어요" : far ? "여기서 막혔어요" : past ? "" : bad ? "인터넷은 멀쩡해요" : known(a) ? "인터넷은 멀쩡해요" : `${sec} 만에 닿았어요`, cut ? "못 물어봄" : bad ? a.word : known(a) ? "정상" : "모름");
    $("#why").innerHTML = cut ? `${esc(w)} 탓이 아니에요. ${HERE}${jo(HERE, "은", "는")} 지금 아무 데도 닿지 않아요.`
      : bad ? `${esc(w)} ${page("회사 알림판")}에 ${past ? "고장 글이" : `${when}‘${esc(a.word)}’${jo(a.word, "이라고", "라고")}`} ${past ? "걸려 있던 때예요" : "떠 있어요"}.${a.what.length ? ` <span lang="en">${esc(a.what[0].slice(0, 110))}</span>${a.range ? `, ${esc(a.range)}` : ""}` : ""}`
        : past ? `${esc(w)}${jo(w, "은", "는")} 그때 정상이었어요(${page("회사 알림판")}).`
          : known(a) ? far ? `${esc(w)}${jo(w, "은", "는")} ${askedAt()} 지금 정상이래요(${page("회사 알림판")}). 그런데 ${HERE}에서는 안 닿아요. <b>인터넷 쪽</b>이에요.` : `${esc(w)}${jo(w, "은", "는")} ${askedAt()} 지금 정상이래요(${page("회사 알림판")}). ${HERE}에서도 ${sec} 만에 닿으니 <b>앱이나 로그인 쪽</b>이에요. 회사가 고장 글을 늦게 올리기도 하니, 조금 뒤에 또 눌러 보세요.`
            : far ? `다른 곳은 되는데 ${esc(w)}만 안 닿아요. 그곳이 멈췄거나 이 인터넷에서 막은 거예요. ${page("회사 알림판")}도 열어 보세요.` : `${a ? "회사 알림판이 대답을 안 했어요." : "이 회사는 다른 사이트에서 묻는 것을 막아 두었어요."} 그래도 ${HERE}에서 길은 열려 있어요. 안 되면 ${page("회사 알림판")}을 직접 열어 보세요.`;
    const fix = bad || past ? null : FIX[cut ? "cut" : far ? "net" : "app"]; $("#tips").hidden = !fix; if (fix) $("#tips").innerHTML = fix.map(s => `<li>${s}</li>`).join("");
    // 지금 되는 곳: 같은 일을 하는 곳만, AI 답에 많이 나온 차례. 정상이라고 답한 곳 먼저, 모자라면 상태는 모르지만 닿는 곳으로 채운다
    const near = x.alts.slice(0, 6), res = past || cut ? [] : await Promise.all(near.map(([j]) => Promise.all([ask(j), reach(j)])));
    if (ans.turn !== me) return;
    const can = cut ? [] : near.map(([j, pct, both, tog, days], k) => ({ j, pct, both, tog, days, a: past ? then_(j, past.h) : res[k][0], m: past ? 0 : res[k][1] })).filter(o => !down(o.a) && o.m !== null), up = [...can.filter(o => known(o.a)), ...can.filter(o => !known(o.a))].slice(0, 3);
    const list = $("#alts"), h3 = $("#altsay");
    h3.hidden = list.hidden = $("#from").hidden = !up.length; h3.textContent = x.stay ? `자주 이러면 옮겨 볼 ${x.job}` : bad && known(up[0]?.a) ? `${past ? "그때" : "지금"} 되는 ${x.job}` : `${bad ? "" : "급하면 "}대신 쓸 ${x.job}`;
    ans.insertBefore($("#duo"), x.stay ? h3 : $("#keep"));       // 내 자료가 그 안에 있는 곳은 기다렸다 돌아가는 것이 먼저다
    list.innerHTML = up.map(o => card(i, o)).join(""); if (up.length) $("#from a").href = x.gr;
    $("#carry").hidden = !x.write || !up.length;
    const kin = up.filter(o => I[o.j].q).map(o => I[o.j].name), last1 = kin[kin.length - 1];
    $("#with").textContent = kin.length ? `${kin.join(", ")}${jo(last1, "은", "는")} 그 말이 적힌 채로 열려요.${kin.length < up.length ? " 다른 곳은 복사해 드려요." : ""}` : "여는 순간 복사해 드려요."; fill();
    $("#none").hidden = cut || !!up.length; $("#none").textContent = x.alts.length ? `같은 일을 하면서 ${past ? "그때" : "지금"} 되는 곳을 못 찾았어요.` : "AI 답에 나온 곳 가운데 같은 일을 하는 곳이 없어요.";
    $("#watch").hidden = !!past || !known(a) && !far; if (!watch) $("#watch").textContent = bad ? "고쳐지면 소리로 알려 주기" : far ? "다시 닿으면 소리로 알려 주기" : "고장 글이 뜨면 소리로 알려 주기";
    $("#tell").hidden = !known(a) || !!past;
    ans.say = `${w} ${askedAt()} 지금 ${bad ? `고장이래요(${a.word}). 나만 안 되는 거 아니에요.` : "정상이래요. 안 되면 내 쪽이에요."}${up.some(o => known(o.a)) ? ` 지금 되는 곳: ${up.filter(o => known(o.a)).map(o => I[o.j].name).join(", ")}.` : ""}`;
  };
  const mark = i => history.replaceState(null, "", box.dataset.one ? location.pathname + location.search : "#" + i);
  const pickOne = i => { past = null; stopWatch(); mark(i); show(i); ans.scrollIntoView({ block: "nearest", behavior: slide }); };
  all(".tile[data-i]").forEach(t => t.onclick = e => { if (e.metaKey || e.ctrlKey) return; e.preventDefault(); pickOne(t.dataset.i); });
  if (others) others.onclick = () => { past = null; cur = null; stopWatch(); ans.turn = null; ans.hidden = others.hidden = true; box.classList.remove("asked"); all(".tile").forEach(t => t.classList.remove("on")); history.replaceState(null, "", location.pathname + location.search); };
  const more = $("#more"); if (more) more.onclick = () => { box.classList.add("whole"); more.remove(); survey(); };

  // ---- 하던 말 옮기기: 받아 주는 곳은 그 말이 적힌 채로 열고, 나머지는 여는 순간 복사한다. 적은 말은 여는 곳에만 전해진다 ----
  const words = $("#words"), said = () => words.value.trim();
  const fill = () => { const v = said(); all("#alts .open").forEach(a => { const to = I[a.dataset.j]; a.href = v && to.q && encodeURIComponent(v).length < 6000 ? to.q + encodeURIComponent(v) : to.open; }); };
  words.addEventListener("input", fill);
  $("#alts").addEventListener("click", e => { const a = e.target.closest(".open"), v = said(); if (!a || !v) return; const full = a.href !== new URL(I[a.dataset.j].open).href; navigator.clipboard?.writeText(v).then(() => { $("#copied").textContent = full ? "그 말이 적힌 채로 열었어요. 비어 있으면 붙여 넣으세요. 복사도 해 두었어요." : "복사했어요. 열리면 붙여 넣으세요."; }, () => { $("#copied").textContent = full ? "그 말이 적힌 채로 열었어요." : "복사를 못 했어요. 글을 길게 눌러 복사해 주세요."; }); });

  // ---- 계속 지켜보기: 이 화면을 열어 둔 동안 1분마다 다시 묻는다 ----
  let ctx = null;
  const ding = () => { try { ctx ??= new (window.AudioContext || window.webkitAudioContext)(); [0, .18, .36].forEach((t, k) => { const o = ctx.createOscillator(), g = ctx.createGain(), at = ctx.currentTime + t; o.frequency.value = [660, 880, 1320][k]; g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(.35, at + .01); g.gain.exponentialRampToValueAtTime(.001, at + .5); o.connect(g); g.connect(ctx.destination); o.start(at); o.stop(at + .55); }); navigator.vibrate?.([120, 60, 120]); } catch { /* 소리가 막힌 브라우저 */ } };
  const TITLE = document.title, sick = async (i, fresh) => { const [a, m] = await Promise.all([ask(i, fresh), reach(i, fresh)]); return down(a) || m === null; };
  function stopWatch() { if (!watch) return; clearInterval(watch); watch = null; $("#watch").setAttribute("aria-pressed", "false"); document.title = TITLE; }
  $("#watch").onclick = async () => {
    if (watch) { stopWatch(); return show(cur); }
    const i = cur, was = await sick(i); ctx ??= new (window.AudioContext || window.webkitAudioContext)(); ctx.resume();
    $("#watch").setAttribute("aria-pressed", "true"); $("#watch").textContent = "1분마다 묻는 중. 누르면 그만";
    watch = setInterval(async () => { if (await sick(i, true) === was) return; stopWatch(); ding(); document.title = `${I[i].name} ${was ? "돌아왔어요" : "고장 났어요"}`; show(i); }, 60000);
  };
  $("#tell").onclick = async () => {
    const url = location.origin + location.pathname + (box.dataset.one ? "" : "#" + cur), b = $("#tell");
    try { if (navigator.share && innerWidth < 1000) return await navigator.share({ text: ans.say, url }); await navigator.clipboard.writeText(`${ans.say} ${url}`); b.textContent = "복사했어요. 붙여 넣으세요"; } catch (x) { if (x?.name !== "AbortError") b.textContent = "주소창의 주소를 복사하세요"; }
  };

  // ---- 또 안 될 때 바로 열게: 홈 화면에 두기 ----
  let put = null; const keep = $("#keep");
  addEventListener("beforeinstallprompt", e => { e.preventDefault(); put = e; keep.hidden = false; });
  addEventListener("appinstalled", () => { keep.hidden = true; });
  $("#put").onclick = () => { put?.prompt(); keep.hidden = true; };
  if (navigator.standalone === false) { keep.hidden = false; keep.textContent = "또 안 될 때 바로 열게, 공유 단추를 누르고 ‘홈 화면에 추가’를 눌러 두세요. 인터넷이 끊겨도 열려요."; }      // 아이폰

  // ---- 지난 고장 때로 돌아가 물어보기: 달력과 첫 화면의 보기에서 부른다. 회사가 올렸던 글로 답한다. 주소에도 남는다(#chatgpt@2026-12-14T09) ----
  const ZERO = Date.parse(D.start + "T00:00:00+09:00"), at = h => new Date(ZERO + h * 36e5 + 324e5), stamp = h => at(h).toISOString().slice(0, 13), index = s => Math.round((Date.parse(s + ":00:00+09:00") - ZERO) / 36e5);
  const hourOf = h => { const k = at(h); return `${k.getUTCMonth() + 1}월 ${k.getUTCDate()}일 ${"일월화수목금토"[k.getUTCDay()]}요일 ${k.getUTCHours()}시`; };
  box.back = (i, h, say) => { stopWatch(); past = { h, say: say || hourOf(h) }; if (!box.dataset.one) history.replaceState(null, "", `#${i}@${stamp(h)}`); show(i); box.scrollIntoView({ block: "start", behavior: slide }); };
  box.can = i => !!I[i];
  const ex = $("#ex"); if (ex) ex.onclick = () => box.back(ex.dataset.id, +ex.dataset.h);
  const from = () => { const [i, h] = (decodeURIComponent(location.hash.slice(1)) || box.dataset.one || "").split("@"); if (!I[i]) { if (box.dataset.one) show(box.dataset.one); return; } const k = h ? index(h) : -1; past = k >= 0 && k < 720 ? { h: k, say: hourOf(k) } : null; show(i); };
  addEventListener("hashchange", from); from();
  if (!document.hidden) survey(); else addEventListener("visibilitychange", () => survey(), { once: true });
})();
