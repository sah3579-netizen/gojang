// 첫 화면: AI가 품목마다 가장 많이 추천한 곳들로 산 한 달 달력. 고장 난 날이 빨간 날이다.
// '살아 보기'는 일하는 시간(평일 9~18시)만 이어 붙여 30초로 산다. 반나절 넘는 고장이고 더 나은 곳이 있으면 멈추고, 기다릴지 바꿀지 고른다.
// 고른 것은 이 브라우저와 주소에만 남는다. 서버로 보내는 것은 없다.
(() => {
  const box = document.querySelector("#month");
  if (!box) return;
  const $ = (s, r = box) => r.querySelector(s), all = (s, r = box) => [...r.querySelectorAll(s)];
  const D = JSON.parse(document.querySelector("#d").textContent), M = D.month;
  const OPEN = 9, DAY = 9, RED = 60, LONG = 4, WHOLE = 26 * 24;      // 여는 시각, 하루 몇 시간, 몇 분부터 빨간 날, 몇 시간부터 멈출까, 이만큼은 기록이 있어야 대신 앉힌다
  const DAYS = M.days.length, N = DAYS * DAY, LEN = 30, RATE = N / LEN;
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const last = w => w.replace(/\)$/, "").slice(-1), code = w => last(w).charCodeAt(0) - 0xAC00, kor = w => code(w) >= 0 && code(w) < 11172;
  const jo = (w, a, b) => (kor(w) ? code(w) % 28 : "lmnr136780".includes(last(w).toLowerCase())) ? a : b;
  const ro = w => kor(w) && ![0, 8].includes(code(w) % 28) ? "으로" : "로";
  const dateOf = d => { const x = new Date(D.start + "T00:00:00Z"); x.setUTCDate(x.getUTCDate() + M.days[d]); return x; };
  const sayDay = d => { const x = dateOf(d); return `${x.getUTCMonth() + 1}월 ${x.getUTCDate()}일 ${"일월화수목금토"[x.getUTCDay()]}요일`; };
  const HOUR = Array.from({ length: N }, (_, p) => M.days[p / DAY | 0] * 24 + OPEN + p % DAY);      // 일하는 시간의 p번째는 30일 가운데 몇째 시간인가
  const short = w => w.length > 6 && w.includes(" ") ? w.split(" ").at(-1) : w;
  const NUM = ["", "한", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉", "열"];
  const pct = (x, c) => Math.round(x.n / c.total * 100);

  const btn = $("#bp"), now = $("#now"), pick = $("#pick"), one = $("#one"), why = $("#onewhy"), num = $("#n"), back = $("#back"), team = $("#team"), oops = $("#oops");
  const cells = all(".day[data-d]").sort((a, b) => a.dataset.d - b.dataset.d), rows = all("#ten > li"), HINT = now.innerHTML, kick = $("#kick"), KICK = kick.textContent;

  // ---- 열 자리에 누가 앉았는지 ----
  const seats = M.seats.map((s, i) => ({ ...s, cat: D.cats[s.c], items: D.cats[s.c].items, row: rows[i], first: s.pick }));
  const reds = x => D.recs[x.r].m.filter(([, m]) => m >= RED).length, tired = x => D.recs[x.r].m.reduce((n, [, m]) => n + m, 0);
  const sit = s => {
    const x = s.x = s.items[s.pick] || null, r = s.rec = x && D.recs[x.r];
    s.on = new Uint8Array(N); s.out = []; s.min = new Map(x ? r.m : []);
    if (!x) return;
    HOUR.forEach((h, p) => { if ((s.min.get(p / DAY | 0) || 0) >= RED && r.h.some(([a, b]) => a <= h && h < b)) { s.on[p] = 1; s.out.length && s.out.at(-1)[1] === p ? s.out.at(-1)[1]++ : s.out.push([p, p + 1]); } });
    s.k = HOUR.filter(h => h < r.k).length; s.z = HOUR.filter(h => h < r.z).length; s.loud = x.n / s.cat.total;
  };
  // 빨간 날: 일하는 날 차례 → 그날 고장 난 곳(오래 걸린 차례)
  const redOf = picks => {
    const out = new Map();
    picks.forEach((p, i) => { const x = seats[i].items[p]; if (x) D.recs[x.r].m.forEach(([d, m]) => { if (m >= RED) out.set(d, [...(out.get(d) || []), [m, x]]); }); });
    out.forEach((v, d) => out.set(d, v.sort((a, b) => b[0] - a[0]).map(v => v[1])));
    return out;
  };
  const picks = () => seats.map(s => s.pick), first = seats.map(s => s.first), moved = () => seats.some(s => s.pick !== s.first);
  // 같은 일을 하는 곳 가운데 빨간 날이 가장 적은 곳. 같으면 덜 걸려 있던 쪽, 그다음은 AI가 더 많이 추천한 쪽
  const kin = s => s.items.map((x, p) => [p, x]).filter(([p, x]) => p !== s.pick && x.j === s.x.j && D.recs[x.r].z - D.recs[x.r].k >= WHOLE).sort(([p, x], [q, y]) => reds(x) - reds(y) || tired(x) - tired(y) || p - q)[0];
  const better = s => { const k = s.x && kin(s); return k && reds(k[1]) < reds(s.x) ? k : null; };

  // ---- 달력과 목록 그리기 ----
  let shown = new Map(all(".day.red").map(c => [+c.dataset.d, 1])), timers = [];
  const mark = (d, who) => {
    const c = cells[d]; c.classList.toggle("red", !!who);
    $("span", c).textContent = who ? short(who[0].name) + (who.length > 1 ? ` +${who.length - 1}` : "") : "";
    c.setAttribute("aria-label", who ? `${sayDay(d)}, ${who.map(x => x.name).join(", ")} 고장 난 날` : `${sayDay(d)}, 별일 없던 날`);
  };
  const list = () => seats.forEach(s => {
    const x = s.x, r = s.row, sel = $("select", r);
    r.classList.toggle("none", !x); $(".who b", r).textContent = x ? x.name : "안 써요"; if (sel) sel.value = s.pick;
    $(".gr", r).hidden = $(".h", r).hidden = !x;
    $(".bars .on", r).setAttribute("d", x ? D.recs[x.r].m.filter(([, m]) => m >= RED).map(([d]) => `M${d * 10} 0h9v8h-9z`).join("") : "");
    if (!x) return;
    $(".gr", r).textContent = `${pct(x, s.cat)}%`; $(".gr", r).href = x.gr; $(".gr", r).setAttribute("aria-label", `${x.name}, AI 답의 ${pct(x, s.cat)}%. GenRank.com에서 보기`);
    $(".h", r).href = x.page; $(".h b", r).textContent = reds(x);
  });
  // 빨간 날이 하나씩 지워지거나 생긴다. 큰 숫자도 같이 움직인다
  const paint = slow => {
    timers.forEach(clearTimeout); timers = [];
    const red = redOf(picks()), change = cells.map((_, d) => d).filter(d => red.has(d) !== shown.has(d)); let n = shown.size;
    cells.forEach((c, d) => { c.classList.remove("wipe"); if (!change.includes(d)) mark(d, red.get(d)); });
    change.forEach((d, i) => {
      const go = () => { mark(d, red.get(d)); if (slow && !red.has(d)) cells[d].classList.add("wipe"); num.textContent = n += red.has(d) ? 1 : -1; if (slow && song.state === "running" && !red.has(d)) song.click("tick", .2); };
      slow && !calm ? timers.push(setTimeout(go, 160 + i * 130)) : go();
    });
    const k = seats.filter(s => s.pick !== s.first).length;
    kick.textContent = k ? `안 될 때 대신 쓸 곳을 ${NUM[k]} 군데 정해 두었더니` : KICK;
    shown = red; list(); offer(); back.hidden = !k; box.classList.toggle("won", moved() && red.size < redOf(first).size);
  };
  // 한 자리만 바꿔서 가장 많이 줄이는 길. 빨간 날을 누르면 그날 고장 난 곳을 바꾸는 길을 권한다
  const offer = want => {
    const n = redOf(picks()).size; let b = null;
    seats.forEach((s, i) => { const k = better(s); if (!k || want && s !== want) return; const m = redOf(picks().map((o, j) => j === i ? k[0] : o)).size; if (m < n && (!b || m < b.m)) b = { s, to: k[1], p: k[0], m }; });
    if (!b && want) return offer();
    one.hidden = why.hidden = !b;
    if (!b) return;
    one.innerHTML = `${esc(b.s.x.name)} 안 될 때 ${esc(b.to.name)}${jo(b.to.name, "을", "를")} 쓰면 <i>${n}→${b.m}일</i>`;
    why.innerHTML = `AI 답에 ${[b.s.x, b.to].map(x => `<a href="${esc(x.gr)}" rel="noopener">${esc(x.name)} ${pct(x, b.s.cat)}%</a>`).join(", ")} 나왔어요. <i>GenRank.com, ${esc(M.weeks)}</i>`;
    one.onclick = () => {
      const was = b.s.x.name;
      song.wake(); set(picks().map((o, j) => seats[j] === b.s ? b.p : o), true);
      now.innerHTML = `${esc(was)}${jo(was, "이", "가")} 안 될 때 ${esc(b.to.name)}${jo(b.to.name, "을", "를")} 썼다면 빨간 날은 ${n}일이 아니라 <b>${b.m}일</b>이에요.${price([b.to])}`;
      box.scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" });
    };
  };
  const price = l => { const p = l.filter(x => x.pr); return p.length ? ` ${p.map(x => `<a href="${esc(x.pr)}" rel="noopener">${esc(x.name)} 요금</a>`).join(", ")}` : ""; };

  // ---- 날짜 누르기: 그날 무슨 일이었는지 ----
  const look = d => {
    if (live) return;
    const a = M.days[d] * 24 + OPEN, b = a + DAY, red = shown.has(d);
    const got = seats.flatMap(s => s.x ? s.rec.h.filter(i => i[0] < b && i[1] > a).map(i => ({ s, i, m: s.min.get(d) || 0, h: Math.min(i[1], b) - Math.max(i[0], a) })) : []).sort((x, y) => y.m - x.m || y.h - x.h);
    cells.forEach((c, k) => c.classList.toggle("here", k === d));
    if (!got.length) { now.innerHTML = `${sayDay(d)}은 일하는 시간에 아무 일 없었어요.`; return offer(); }
    const { s, i } = got[0], k = better(s), other = !k && s.x && kin(s), n = reds(s.x);
    now.innerHTML = `<b>${esc(s.x.name)}</b> ‘${esc(i[2])}’ 고장, ${esc(i[5])}. 회사가 올린 글: ` + (i[4] ? `<a href="${esc(i[4])}" rel="noopener" lang="en">${esc(i[3])}</a>` : esc(i[3])) + (got.length > 1 ? ` 말고도 ${got.length - 1}건.` : "")
      + (!red ? " 한 시간이 안 돼서 빨간 날로 안 셌어요." : other && reds(other[1]) >= n ? ` 같은 일을 하는 ${esc(other[1].name)}${jo(other[1].name, "은", "는")} 빨간 날이 ${reds(other[1])}일이에요.` : "");
    offer(red && k ? s : null);
    const only = document.querySelector("#only"), at = Math.max(i[0], a);
    if (red && only?.can?.(s.x.id)) { const b = document.createElement("button"); b.className = "again"; b.textContent = "이때 열었다면?"; b.onclick = () => only.back(s.x.id, at, `${sayDay(d)} ${at % 24}시`); now.append(" ", b); }
  };
  cells.forEach((c, d) => c.onclick = () => look(d));

  // ---- 바꿔 앉히기, 기억하기 ----
  const KEY = "gojang-band", ids = () => seats.map(s => s.x ? s.x.id : "no").join("+");
  const keep = () => { if (moved()) history.replaceState(null, "", "#" + ids()); else if (location.hash.includes("+")) history.replaceState(null, "", location.pathname + location.search); try { moved() ? localStorage.setItem(KEY, ids()) : localStorage.removeItem(KEY); } catch { /* 저장이 막힌 브라우저 */ } };
  const set = (to, slow) => { if (live) end(false); seats.forEach((s, i) => { s.pick = to[i]; sit(s); }); cells.forEach(c => c.classList.remove("here")); keep(); paint(slow); };
  seats.forEach(s => {
    sit(s);
    const sel = document.createElement("select"); sel.setAttribute("aria-label", `${s.cat.name} 가운데 고르기`);
    sel.innerHTML = s.items.map((x, k) => `<option value="${k}">${esc(x.name)}</option>`).join("") + '<option value="-1">안 써요</option>'; $(".who", s.row).append(sel);
    sel.onchange = () => { set(seats.map(o => o === s ? +sel.value : o.pick), true); now.innerHTML = `지금 고른 곳들로 일했다면 빨간 날은 <b>${redOf(picks()).size}일</b>이에요.`; };
  });
  back.onclick = () => { set(first.slice(), true); now.innerHTML = HINT; };

  // ---- 살아 보기 ----
  const song = Song({ base: M.base, v: M.v, rate: RATE });
  let live = null, sound = null, turn = 0, phase = "run", stop = null, since = 0, base = 0;      // phase: run 일하는 중, halt 멈춤, wait 기다리는 중
  let lived = new Map(), done = -1, told = "", hold = 0, line = "", waited = 0, hits = [], start0 = 0;      // 겪은 빨간 날, 어디까지 살았나, 자막, 기다린 시간, 바꾼 것
  const files = () => seats.filter(s => s.x).map(s => [s.n + 1, s]);
  const faces = () => { team.innerHTML = seats.map(s => s.x ? `<li><svg viewBox="0 0 24 24"><use href="#i${s.n}"/></svg><b>${esc(s.x.name)}</b><i>AI 답 ${pct(s.x, s.cat)}%</i></li>` : '<li class="none"></li>').join(""); seats.forEach((s, i) => { s.face = team.children[i]; s.off = false; }); };
  const open = () => { lived = new Map(); done = -1; faces(); hint(); team.hidden = false; box.classList.add("live"); if (innerWidth < 1000) document.documentElement.classList.add("staged"); };
  const close = () => {
    box.classList.remove("live", "halted", "hurt"); document.documentElement.classList.remove("staged"); team.hidden = true; pick.innerHTML = "";
    cells.forEach(c => { c.classList.remove("past", "here", "todo", "stuck"); c.style.removeProperty("--q"); });
  };
  const head = (p, cap) => { const l = `<b class="date">${sayDay(p / DAY | 0)}</b> <span class="tot">빨간 날 <b>${lived.size}</b>일</span> <span class="cap">${cap}</span>`; if (l !== line) now.innerHTML = line = l; };
  const why1 = (s, p) => s.rec.h.filter(i => i[0] <= HOUR[p] && HOUR[p] < i[1]).sort((a, b) => b[1] - b[0] - (a[1] - a[0]))[0];
  const draw = t => {
    const p = Math.min(N - 1, Math.max(0, Math.floor(t * RATE + 1e-6))), d = p / DAY | 0; let fresh = null;
    for (let q = done + 1; q <= p; q++) for (const s of seats) if (s.on[q] && !lived.has(q / DAY | 0)) lived.set(q / DAY | 0, [s.x]);
    done = Math.max(done, p);
    for (const s of seats) {
      const off = !!s.on[p];
      if (off !== s.off) { s.off = off; s.face.classList.toggle("off", off); }
      if (off && (!fresh || s.min.get(d) > fresh.min.get(d))) fresh = s;
    }
    box.classList.toggle("hurt", !!fresh);
    cells.forEach((c, i) => { c.classList.toggle("past", i < d); c.classList.toggle("here", i === d); c.classList.toggle("todo", i > d); if (c.classList.contains("red") !== lived.has(i) || i === d) mark(i, lived.get(i)); });
    cells[d].style.setProperty("--q", (p % DAY + 1) / DAY);
    if (fresh || t >= hold) {
      const i = fresh && why1(fresh, p), say = fresh ? `<b>${esc(fresh.x.name)}</b> ‘${esc(i[2])}’ 고장, ${esc(i[5])}` : t < 3 ? `AI가 가장 많이 추천한 ${files().length}곳과 일을 시작해요.` : "모두 별일 없이 일하고 있어요.";
      if (fresh ? say !== told || t >= hold : true) { if (fresh) hold = t + 1.3; told = say; }
    }
    if (phase === "run") head(p, told);
  };

  // 반나절 넘는 고장인데 더 나은 곳이 있으면 거기서 멈춘다
  const nextStop = t => seats.filter(s => s.x && better(s)).flatMap(s => s.out.filter(([a, b]) => b - a >= LONG && b / RATE > t + .03).map(([a, b]) => { const from = Math.max(a, Math.round(t * RATE)); return { s, a: from, b, at: from / RATE, end: b / RATE, h: b - from }; })).sort((x, y) => x.at - y.at || y.h - x.h)[0] || null;
  const halt = st => {
    phase = "halt"; stop = st;
    const s = st.s, d = st.a / DAY | 0, k = better(s), i = why1(s, st.a), days = ((st.b - 1) / DAY | 0) - d + 1;
    if (st.a) draw((st.a - 1) / RATE); else draw(0);
    cells.forEach((c, j) => { c.classList.toggle("past", j < d); c.classList.toggle("here", j === d); c.classList.toggle("todo", j > d); }); cells[d].classList.add("stuck"); cells[d].style.setProperty("--q", st.a % DAY / DAY); $("span", cells[d]).textContent = short(s.x.name);
    box.classList.add("halted"); s.off = true; s.face.classList.add("off");
    now.setAttribute("aria-live", "polite");
    head(st.a, `<b>${esc(s.x.name)}에 고장 글이 떴어요.</b> ‘${esc(i[2])}’ 고장이고, ${days > 1 ? `일하는 날 ${days}일 동안` : st.b % DAY ? `${st.h}시간 동안` : "퇴근할 때까지"} 안 내려가요.`);
    pick.innerHTML = `<button id="stay">그냥 기다리기 <i>${st.h}시간</i></button><button id="move">${esc(k[1].name)}${ro(k[1].name)} 이어 하기 <i>AI 답 ${pct(k[1], s.cat)}%에 나온 곳, 빨간 날 ${reds(k[1])}일</i></button>`;
    $("#stay").onclick = pass; $("#move").onclick = move; $("#move").focus({ preventScroll: true });
  };
  const LAST = st => 700 + Math.min(st.h, 27) * 60;                // 기다리는 동안 보여 줄 길이(밀리초)
  const passing = k => { const st = stop, p = Math.min(st.b - 1, st.a + Math.floor(st.h * k)); draw(p / RATE); head(p, `<b>${p - st.a + 1}시간째</b> 기다리는 중이에요.`); };
  const hint = () => { pick.innerHTML = "<p>고장이 반나절을 넘으면 멈춰요. 그때 골라요.</p>"; };
  const resume = () => { box.classList.remove("halted"); cells.forEach(c => c.classList.remove("stuck")); hint(); now.setAttribute("aria-live", "off"); phase = "run"; line = ""; };
  const passed = () => { const st = stop; passing(.999); waited += st.h; resume(); told = `${st.h}시간을 기다렸어요. 다시 일해요.`; hold = st.end + 1.4; };
  const swapped = () => {
    const s = stop.s, k = better(s), was = s.x.name;
    s.pick = k[0]; sit(s); hits.push(s.x); resume(); done = stop.a - 1;
    $("b", s.face).textContent = s.x.name; $("i", s.face).textContent = `AI 답 ${pct(s.x, s.cat)}%`; s.off = false; s.face.classList.remove("off", "new"); void s.face.offsetWidth; s.face.classList.add("new");
    told = `${esc(was)} 대신 <b class="ink">${esc(s.x.name)}</b>${ro(s.x.name)} 이어 해요.`; hold = stop.at + 1.8;
  };
  const pass = () => { if (phase !== "halt") return; phase = "wait"; since = performance.now(); hint(); if (sound) for (let i = 0, n = Math.min(stop.h, 27); i < n; i++) song.click("tick", .16, i / n * LAST(stop) / 1000); };
  const move = () => { if (phase !== "halt") return; const at = stop.at; swapped(); if (sound) song.click("plug", .8); try { navigator.vibrate?.(30); } catch { /* 안 떨려도 된다 */ } roll(at, .09); };
  // from초부터 다음에 멈출 곳까지
  const roll = (from, lead = .12) => {
    stop = nextStop(from);
    if (stop && stop.at - from < .06) return halt(stop);
    if (sound) { sound.stop(); sound = live = song.play(files(), from, stop ? Math.min(LEN, stop.at + song.STOP + .03) : LEN, lead, stop); }
    else base = performance.now() + lead * 1000 - from * 1000;
  };
  const end = finished => {
    turn++; live?.stop(); live = sound = stop = null; phase = "run";
    const staged = document.documentElement.classList.contains("staged");
    shown = lived.size || finished ? new Map(lived) : shown; close(); now.setAttribute("aria-live", "polite");
    btn.classList.remove("busy"); btn.textContent = finished ? "다시 살아 보기" : LABEL; note("");
    num.textContent = shown.size; keep(); paint(finished && !!hits.length);
    const n = redOf(picks()).size;
    now.innerHTML = hits.length ? `대신 쓸 곳을 정해 두면 빨간 날은 ${start0}일이 아니라 <b>${n}일</b>이에요.${price(hits)}` : finished ? `빨간 날 <b>${n}일</b>을 다 겪었어요.${waited ? ` 기다린 시간은 모두 ${waited}시간이에요.` : ""}` : HINT;
    if (staged) box.scrollIntoView({ block: "start", behavior: "auto" });
  };
  const LABEL = btn.textContent, note = t => { oops.textContent = t; oops.hidden = !t; };
  btn.onclick = async () => {
    if (live || btn.classList.contains("busy")) return end(false);
    const me = ++turn, l = files();
    if (!l.length) { now.innerHTML = "아래에서 쓰는 것을 골라 주세요."; return; }
    timers.forEach(clearTimeout); timers = []; hits = []; waited = 0; start0 = redOf(picks()).size; told = line = ""; hold = 0; sound = null; note("");
    btn.classList.add("busy"); btn.textContent = "준비하는 중"; now.setAttribute("aria-live", "off");      // 사는 동안 화면 읽기 프로그램이 날짜를 줄줄이 읽지 않게
    const slow = setTimeout(() => { if (me === turn) note("연결이 느려서 소리를 아직 받고 있어요. 다시 누르면 그만둬요."); }, 3500);
    try {
      song.wake();
      if (location.search.includes("state=nosound")) throw 0;
      await song.load(l, n => { if (me === turn && !live) btn.textContent = `준비하는 중 ${n}/${l.length}`; });
      if (me === turn) { stop = nextStop(0); sound = song.play(l, 0, stop ? stop.at + song.STOP + .03 : LEN, .12, stop); note(song.state === "suspended" ? "소리가 안 들리면 화면을 한 번 더 눌러 주세요." : ""); }
    } catch { note("소리를 못 받아서 그림만 보여 드려요. 인터넷을 확인하고 다시 눌러 주세요."); }
    clearTimeout(slow);
    if (me !== turn) return;
    if (!sound) stop = nextStop(0);
    base = performance.now() + 120;
    live = sound || { stop() { } };
    btn.classList.remove("busy"); btn.textContent = "그만하기"; open();
    const clock = () => sound ? song.now() - sound.T : (performance.now() - base) / 1000;
    const step = () => {
      if (me !== turn) return;
      requestAnimationFrame(step);
      if (phase === "halt") return;
      if (phase === "wait") { const k = (performance.now() - since) / LAST(stop); if (k < 1) return passing(k); const at = stop.end; passed(); return at >= LEN - .05 ? end(true) : roll(at, .06); }
      const t = clock();
      if (stop && t >= stop.at + song.STOP - .02) return halt(stop);
      if (t >= LEN) return end(true);
      draw(Math.max(0, stop ? Math.min(t, (stop.a - .5) / RATE) : t));
    };
    step();
  };
  // 시연 영상을 찍을 때 쓴다: 시작, t초의 모습, 멈춤, 기다림(0에서 1), 바꿈, 끝, 한 토막의 소리
  Object.assign(box, { begin() { turn++; hits = []; waited = 0; start0 = redOf(picks()).size; told = line = ""; hold = 0; live = { stop() { } }; btn.textContent = "그만하기"; open(); }, at: draw, next: nextStop, halt, passing, passed, swapped, done: () => end(true), cut: (from, to, st) => song.play(files(), from, to, .12, st), song });

  // ---- 보내기 ----
  const send = $("#send"), pic = $("#pic");
  send.onclick = async () => {
    const url = location.origin + location.pathname + (moved() ? "#" + ids() : ""), n = redOf(picks()).size, text = moved() ? `AI가 추천한 곳들로 일하면 한 달에 빨간 날(고장 난 날)이 ${redOf(first).size}일인데, 대신 쓸 곳을 정해 두니 ${n}일이에요.` : `AI가 가장 많이 추천한 ${files().length}곳으로 한 달을 일하면 빨간 날(고장 난 날)이 ${n}일이래요.`;
    try { if (navigator.share && innerWidth < 1000) return await navigator.share({ title: "나만 안 돼요?", text, url }); await navigator.clipboard.writeText(`${text} ${url}`); send.textContent = "복사했어요. 붙여 넣어 보내세요"; } catch (x) { if (x?.name !== "AbortError") send.textContent = "주소창의 주소를 복사하세요"; }
  };
  // 한 장(1080x1350): 지금 고른 곳들의 달력
  const poster = async () => {
    await Promise.all([document.fonts.load("800 60px G"), document.fonts.load("500 30px G")]).catch(() => { });
    const c = document.createElement("canvas"), g = c.getContext("2d"), INK = "#14171a", RD = "#d92b1a", SUB = "#525b64", red = redOf(picks()), n = red.size, n0 = redOf(first).size, two = moved() && n !== n0;
    c.width = 1080; c.height = 1350;
    const put = (t, x, y, size, color, bold, align = "left") => { g.font = `${bold ? 800 : 500} ${size}px G, sans-serif`; g.fillStyle = color; g.textAlign = align; g.fillText(t, x, y); return g.measureText(t).width; };
    g.fillStyle = "#fff"; g.fillRect(0, 0, 1080, 1350);
    put(two ? "안 될 때 대신 쓸 곳을 정해 두었더니" : `AI가 가장 많이 추천한 ${files().length}곳으로 한 달을 일했더니`, 64, 104, 36, SUB);
    let x = 60 + put("빨간 날 ", 60, 236, 116, INK, true);
    if (two) { x += put(`${n0}`, x, 236, 116, "#b7bec5", true); x += put("→", x + 10, 228, 76, SUB, true) + 20; }
    put(`${n}일`, x, 236, 116, RD, true);
    // 달력: 화면에 있는 칸을 그대로 옮긴다
    const grid = all("#cal .day"), W = 180, H = grid.length > 25 ? 118 : 138, G = 13, Y = 334;
    ["월", "화", "수", "목", "금"].forEach((w, i) => put(w, 64 + i * (W + G) + W / 2, Y - 18, 28, SUB, false, "center"));
    grid.forEach((el, i) => {
      if (el.classList.contains("out")) return;
      const X = 64 + i % 5 * (W + G), T = Y + Math.floor(i / 5) * (H + G), who = el.dataset.d === undefined ? null : red.get(+el.dataset.d), off = el.classList.contains("off");
      g.fillStyle = who ? RD : off ? "#eef1f3" : "#fff"; g.fillRect(X, T, W, H); if (!who && !off) { g.strokeStyle = "#cfd5da"; g.lineWidth = 3; g.strokeRect(X + 1.5, T + 1.5, W - 3, H - 3); }
      put($("b", el).textContent, X + 16, T + 44, 34, who ? "#fff" : off ? SUB : INK, true); if (who || off) put(off ? "쉬는 날" : short(who[0].name) + (who.length > 1 ? ` +${who.length - 1}` : ""), X + 16, T + H - 20, 29, who ? "#fff" : SUB, !!who);
    });
    const changed = seats.filter(s => s.x && s.pick !== s.first).map(s => `${s.items[s.first].name} 안 될 때 ${s.x.name}`);
    put(changed.length ? changed.slice(0, 2).join(", ") : "쉬는 날이 아니라 고장 난 날이에요.", 64, 1144, 36, INK, true);
    put(`고장 이야기를 한 AI 답은 ${M.said[0].toLocaleString("ko-KR")}개 가운데 ${M.said[1]}개`, 64, 1196, 30, INK);
    put(`출처: GenRank.com, ${M.weeks}. 고장 글은 각 회사 상태 페이지, 평일 9~18시`, 64, 1240, 23, SUB);
    put("나만 안 돼요?", 64, 1302, 40, INK, true); put(location.host + location.pathname.replace(/\/$/, ""), 1016, 1302, 26, INK, true, "right");
    return new Promise(ok => c.toBlob(ok, "image/png"));
  };
  pic.onclick = async () => {
    const blob = await poster(), file = new File([blob], "gojang.png", { type: "image/png" });
    try { if (innerWidth < 1000 && navigator.canShare?.({ files: [file] })) return await navigator.share({ files: [file] }); } catch (x) { if (x?.name === "AbortError") return; }
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = file.name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9000);
    pic.textContent = "저장했어요";
  };
  box.poster = poster;

  // ---- 처음 열 때: 주소나 지난번에 고른 것, 지난번과 달라진 것 ----
  const read = () => {
    let v = decodeURIComponent(location.hash.slice(1));
    if (!v.includes("+")) try { v = localStorage.getItem(KEY) || ""; } catch { v = ""; }
    const a = v.split("+");
    return a.length === seats.length ? seats.map((s, i) => a[i] === "no" ? -1 : Math.max(0, s.items.findIndex(x => x.id === a[i]))) : null;
  };
  const mine = read();
  if (mine) { seats.forEach((s, i) => { s.pick = mine[i]; sit(s); }); paint(); now.innerHTML = `지난번에 고른 곳들로는 빨간 날이 <b>${redOf(picks()).size}일</b>이에요.`; } else offer();
  try {
    const was = JSON.parse(localStorage.getItem("gojang-month") || "null"), n = redOf(picks()).size;
    if (was && was.d < D.start && was.w === ids() && was.n !== n) now.innerHTML = `지난번에 봤을 때보다 빨간 날이 ${Math.abs(n - was.n)}일 ${n > was.n ? "늘었어요" : "줄었어요"}. ` + HINT;
    addEventListener("pagehide", () => { try { localStorage.setItem("gojang-month", JSON.stringify({ d: D.start, n: redOf(picks()).size, w: ids() })); } catch { /* 저장이 막힌 브라우저 */ } });
  } catch { /* 저장이 막힌 브라우저 */ }
  addEventListener("hashchange", () => { const m = location.hash.includes("+") && read(); if (m && location.hash.slice(1) !== ids()) set(m, true); });
})();
