// 첫 화면 아래의 달력: AI가 품목마다 가장 많이 추천한 곳들로 일한 한 달. 고장 난 날이 빨간 날이다.
// 빨간 날을 누르면 무슨 일이었는지, 그때 열었다면 뭐라고 답했을지 보여 준다. 자리를 바꾸면 날 수가 다시 세어진다.
// 고른 것은 이 브라우저에만 남는다. 서버로 보내는 것은 없다.
(() => {
  const box = document.querySelector("#month");
  if (!box) return;
  const $ = (s, r = box) => r.querySelector(s), all = (s, r = box) => [...r.querySelectorAll(s)];
  const D = JSON.parse(document.querySelector("#d").textContent), M = D.month;
  const OPEN = 9, DAY = 9, RED = 60, WHOLE = 26 * 24;      // 여는 시각, 하루 몇 시간, 몇 분부터 빨간 날, 이만큼은 기록이 있어야 대신 앉힌다
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const last = w => w.replace(/\)$/, "").slice(-1), code = w => last(w).charCodeAt(0) - 0xAC00, kor = w => code(w) >= 0 && code(w) < 11172;
  const jo = (w, a, b) => (kor(w) ? code(w) % 28 : "lmnr136780".includes(last(w).toLowerCase())) ? a : b;
  const dateOf = d => { const x = new Date(D.start + "T00:00:00Z"); x.setUTCDate(x.getUTCDate() + M.days[d]); return x; };
  const sayDay = d => { const x = dateOf(d); return `${x.getUTCMonth() + 1}월 ${x.getUTCDate()}일 ${"일월화수목금토"[x.getUTCDay()]}요일`; };
  const short = w => w.length > 6 && w.includes(" ") ? w.split(" ").at(-1) : w;
  const NUM = ["", "한", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉", "열"];
  const pct = (x, c) => Math.round(x.n / c.total * 100);

  const now = $("#now"), one = $("#one"), why = $("#onewhy"), num = $("#n"), back = $("#back");
  const cells = all(".day[data-d]").sort((a, b) => a.dataset.d - b.dataset.d), rows = all("#ten > li"), HINT = now.innerHTML, kick = $("#kick"), KICK = kick.textContent;

  // ---- 열 자리에 누가 앉았는지 ----
  const seats = M.seats.map((s, i) => ({ ...s, cat: D.cats[s.c], items: D.cats[s.c].items, row: rows[i], first: s.pick }));
  const reds = x => D.recs[x.r].m.filter(([, m]) => m >= RED).length, tired = x => D.recs[x.r].m.reduce((n, [, m]) => n + m, 0);
  const sit = s => { const x = s.x = s.items[s.pick] || null, r = s.rec = x && D.recs[x.r]; s.min = new Map(x ? r.m : []); };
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
      const go = () => { mark(d, red.get(d)); if (slow && !red.has(d)) cells[d].classList.add("wipe"); num.textContent = n += red.has(d) ? 1 : -1; };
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
      set(picks().map((o, j) => seats[j] === b.s ? b.p : o), true);
      now.innerHTML = `${esc(was)}${jo(was, "이", "가")} 안 될 때 ${esc(b.to.name)}${jo(b.to.name, "을", "를")} 썼다면 빨간 날은 ${n}일이 아니라 <b>${b.m}일</b>이에요.${price([b.to])}`;
      box.scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" });
    };
  };
  const price = l => { const p = l.filter(x => x.pr); return p.length ? ` ${p.map(x => `<a href="${esc(x.pr)}" rel="noopener">${esc(x.name)} 요금</a>`).join(", ")}` : ""; };

  // ---- 날짜 누르기: 그날 무슨 일이었는지 ----
  const look = d => {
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
  const KEY = "gojang-month-seats", ids = () => seats.map(s => s.x ? s.x.id : "no").join("+");
  const keep = () => { try { moved() ? localStorage.setItem(KEY, ids()) : localStorage.removeItem(KEY); } catch { /* 저장이 막힌 브라우저 */ } };
  const set = (to, slow) => { seats.forEach((s, i) => { s.pick = to[i]; sit(s); }); cells.forEach(c => c.classList.remove("here")); keep(); paint(slow); };
  seats.forEach(s => {
    sit(s);
    const sel = document.createElement("select"); sel.setAttribute("aria-label", `${s.cat.name} 가운데 고르기`);
    sel.innerHTML = s.items.map((x, k) => `<option value="${k}">${esc(x.name)}</option>`).join("") + '<option value="-1">안 써요</option>'; $(".who", s.row).append(sel);
    sel.onchange = () => { set(seats.map(o => o === s ? +sel.value : o.pick), true); now.innerHTML = `지금 고른 곳들로 일했다면 빨간 날은 <b>${redOf(picks()).size}일</b>이에요.`; };
  });
  back.onclick = () => { set(first.slice(), true); now.innerHTML = HINT; };

  // ---- 처음 열 때: 지난번에 고른 것, 지난번과 달라진 것 ----
  const read = () => {
    let v = ""; try { v = localStorage.getItem(KEY) || ""; } catch { /* 저장이 막힌 브라우저 */ }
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
})();
