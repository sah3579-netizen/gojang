// 서비스 쪽과 내 것만 쪽의 단추. 숫자와 점은 처음 받은 글에 이미 들어 있다. 우리 서버로 보내는 것은 없다.
(() => {
  const $ = (s, r = document) => r.querySelector(s), all = (s, r = document) => [...r.querySelectorAll(s)];
  // 새 기록을 나흘 넘게 못 읽었으면 알린다 (?state=stale 로 미리 보기)
  const at = document.body.dataset.at;
  if (at && (Date.now() - Date.parse(at) > 4 * 864e5 || location.search.includes("state=stale"))) {
    const p = document.createElement("p"); p.className = "stale"; p.setAttribute("role", "status");
    p.textContent = `새 기록을 아직 못 읽었어요. ${+at.slice(5, 7)}월 ${+at.slice(8, 10)}일에 읽은 것으로 보여 드려요.`; $("main").before(p);
  }

  const raw = $("#d");
  if (!raw || !$("#grid")) return;
  const D = JSON.parse(raw.textContent), X0 = 26, Y0 = 4, DX = 10, DY = 8;
  const svg = $("#grid"), lit = $("#lit"), off = $("#off"), band = $(".band", svg), tip = $("#tip");
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const jo = (w, a, b) => { const c = w.replace(/\)$/, "").slice(-1), k = c.charCodeAt(0) - 0xAC00; return k >= 0 && k < 11172 ? (k % 28 ? a : b) : "lmnr136780".includes(c.toLowerCase()) ? a : b; };
  let from = 9, to = 18, rest = false;
  const inMine = h => (rest || !D.off[Math.floor(h / 24)]) && (from < to ? h % 24 >= from && h % 24 < to : h % 24 >= from || h % 24 < to);
  const spot = h => `M${X0 + (Math.floor(h / 24) + .5) * DX} ${Y0 + (h % 24 + .5) * DY}h0`;
  const dayOf = h => { const d = new Date(D.start + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + Math.floor(h / 24)); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일`; };
  const hourSel = (id, v, a, b) => `<select id="${id}">${Array.from({ length: b - a + 1 }, (_, i) => `<option${a + i === v ? " selected" : ""} value="${a + i}">${a + i}시</option>`).join("")}</select>`;
  const hoursRow = on => `<p id="hrs"${on ? "" : " hidden"}>${hourSel("hf", from, 0, 23)}부터 ${hourSel("ht", to, 1, 24)}까지 <label><input type="checkbox" id="hw"${rest ? " checked" : ""}>쉬는 날도</label></p>`;
  const bindHours = go => { $("#hf").onchange = e => { from = +e.target.value; go(); }; $("#ht").onchange = e => { to = +e.target.value; go(); }; $("#hw").onchange = e => { rest = e.target.checked; go(); }; };
  const bandAt = on => { band.classList.toggle("on", on); band.setAttribute("y", Y0 + (on ? (from < to ? from : 0) : 9) * DY); band.setAttribute("height", (on ? (from < to ? to - from : 24) : 9) * DY); };
  // 누른 점이 몇 번째 시간인지
  const hit = e => {
    const b = svg.getBoundingClientRect(), k = 330 / b.width, d = Math.floor(((e.clientX - b.left) * k - X0) / DX), h = Math.floor(((e.clientY - b.top) * k - Y0) / DY);
    if (d < 0 || d > 29 || h < 0 || h > 23) return -1;
    const s = $("#sel"); s.setAttribute("cx", X0 + (d + .5) * DX); s.setAttribute("cy", Y0 + (h + .5) * DY); s.setAttribute("r", 5.4);
    return d * 24 + h;
  };

  // ==== 내가 쓰는 것만: 고른 것 가운데 하나라도 고장이었던 시간 ====
  if (D.mine) {
    const S = Object.fromEntries(D.items.map(x => [x.id, x])), box = $("#answer");
    let on = [], work = false;
    const read = () => { let v = decodeURIComponent(location.hash.slice(1)).split("+").filter(i => S[i]); if (!v.length) try { v = JSON.parse(localStorage.getItem("gojang") || "[]").filter(i => S[i]); } catch { v = []; } return v; };
    const keep = () => { history.replaceState(null, "", on.length ? "#" + on.join("+") : location.pathname); try { localStorage.setItem("gojang", JSON.stringify(on)); } catch { /* 저장이 막힌 브라우저 */ } };
    const union = ids => { const m = new Map(); new Set(ids.map(i => S[i].r)).forEach(r => { for (const [a, b] of D.recs[r].h) for (let h = a; h < b; h++) m.set(h, (m.get(h) || new Set()).add(r)); }); return m; };
    const draw = () => {
      const m = union(on), all_ = [...m.keys()], now = all_.filter(h => !work || inMine(h)), n = now.length;
      const whole = work ? Array.from({ length: 720 }, (_, h) => h).filter(inMine).length : 720;
      lit.setAttribute("d", now.map(spot).join("")); off.setAttribute("d", work ? all_.filter(h => !inMine(h)).map(spot).join("") : ""); $("#sel").setAttribute("r", 0); bandAt(work);
      const without = on.map(i => [i, [...union(on.filter(j => S[j].r !== S[i].r)).keys()].filter(h => !work || inMine(h)).length]).sort((a, b) => a[1] - b[1])[0];
      const two = now.filter(h => m.get(h).size > 1).length, part = on.filter(i => D.recs[S[i].r].z - D.recs[S[i].r].k < 624);
      box.innerHTML = on.length
        ? `<div class="res"><strong><span id="n">${n}</span><i>시간</i></strong><p>${work ? `${rest ? "날마다" : "평일"} ${from}시~${to}시 ${whole}시간 가운데` : "30일 720시간 가운데"}<br>하나라도 고장 글이 걸려 있던 시간</p></div>
           <p class="say">${on.length}개를 골랐어요. 모두 조용했던 시간은 ${whole - n}시간이에요.${two ? ` 둘 이상 겹친 시간은 ${two}시간이에요.` : ""}${on.length > 1 && n - without[1] >= 6 ? ` ${esc(S[without[0]].name)}${jo(S[without[0]].name, "을", "를")} 빼면 ${without[1]}시간으로 줄어요.` : ""}</p>
           <div class="mine"><button id="mine" aria-pressed="${work}">내가 일하는 시간만 세기</button><button id="link" aria-pressed="false">이대로 주소 복사</button>${hoursRow(work)}</div>`
        : `<p class="say">아래에서 내가 쓰는 것을 눌러 보세요. 점이 켜져요.</p>`;
      $("#n2").textContent = `${n}시간`;
      $("#each").innerHTML = on.length ? `<h2>하나씩 보면</h2><ul class="less">${on.map(i => [i, D.recs[S[i].r].h]).map(([i, h]) => [i, new Set(h.flatMap(([a, b]) => Array.from({ length: b - a }, (_, k) => a + k)).filter(h => !work || inMine(h))).size]).sort((a, b) => b[1] - a[1]).map(([i, k]) => `<li><a href="${esc(S[i].page)}">${esc(S[i].name)}</a><b>${k}시간</b></li>`).join("")}</ul>
           ${part.length ? `<p class="small">${part.map(i => { const r = D.recs[S[i].r]; return `${esc(S[i].name)} ${Math.round((r.z - r.k) / 24)}일`; }).join(", ")} 치 기록만 들어 있어요.</p>` : ""}` : "";
      all(".picks button").forEach(b => b.setAttribute("aria-pressed", on.includes(b.dataset.i)));
      if (!on.length) return;
      $("#mine").onclick = () => { work = !work; draw(); };
      if (work) bindHours(draw);
      $("#link").onclick = async e => { const b = e.currentTarget; try { await navigator.clipboard.writeText(location.href); b.textContent = "복사했어요. 다음에 이대로 열려요"; } catch { b.textContent = "주소창의 주소를 복사하세요"; } };
    };
    all(".picks button").forEach(b => b.onclick = () => { const i = b.dataset.i; on = on.includes(i) ? on.filter(x => x !== i) : [...on, i]; keep(); draw(); });
    $("#none").onclick = () => { on = []; keep(); draw(); };
    svg.onclick = e => {
      const p = hit(e); if (p < 0) return;
      const here = [...new Set(on.map(i => S[i].r))].flatMap(r => D.recs[r].h.filter(i => i[0] <= p && p < i[1]).map(i => [r, i]));
      tip.innerHTML = `<b>${dayOf(p)} ${p % 24}시</b> ` + (here.length ? here.slice(0, 2).map(([r, i]) => `${esc(on.map(x => S[x]).find(x => x.r === r).name)} <a href="${esc(i[3])}" rel="noopener" lang="en">${esc(i[2])}</a>`).join(", ") + (here.length > 2 ? ` 밖에 ${here.length - 2}건` : "") : "고른 것에는 걸려 있던 고장 글이 없어요.");
    };
    on = read(); if (!on.length) on = [...D.first];
    onhashchange = () => { on = read(); draw(); };
    draw();
    return;
  }

  // ==== 서비스 하나 ====
  if (!$("#play")) return;
  const c = D.cats[0], x = c.items[0], r = D.recs[x.r], box = $("#answer");
  let kind = "", mine = false, brief = false;

  // ---- 시간 셈 ----
  const cells = (k, b) => { const s = new Set(); for (const i of r.h) if ((!k || i[2] === k) && !(b && i[1] - i[0] > 24)) for (let h = i[0]; h < i[1]; h++) s.add(h); return s; };
  const every = [...cells("")].sort((a, b) => a - b), H = every.length;
  const paint = () => {
    const pick = cells(kind, brief), on = every.filter(h => pick.has(h) && (!mine || inMine(h)));
    lit.setAttribute("d", on.map(spot).join("")); off.setAttribute("d", every.filter(h => !on.includes(h)).map(spot).join("")); $("#n").textContent = on.length;
  };
  // 처음 열면 점이 날짜 차례로 켜진다. 숫자는 처음부터 다 센 숫자다
  if (H && !calm && !document.hidden) {
    const t0 = performance.now(), long = 900;
    const step = t => { const k = Math.min(1, (t - t0) / long); if (kind || mine || brief) return; lit.setAttribute("d", every.filter(h => h < k * 720).map(spot).join("")); if (k < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  }
  const label = () => {
    if (svg.getBoundingClientRect().top < 0) $(".field").scrollIntoView({ block: "start" });
    $("#what").textContent = `${mine ? `${rest ? "날마다" : "평일"} ${from}시~${to}시에 ` : ""}${brief ? "하루 안에 끝난 " : ""}${kind ? `‘${kind}’ ` : ""}고장 글이 걸려 있던 시간`;
    bandAt(mine);
    paint();
  };
  const mb = $("#mine"), bb = $("#brief");
  if (mb) {
    $("#hrs").outerHTML = hoursRow(false);
    mb.onclick = () => { mine = !mine; mb.setAttribute("aria-pressed", mine); $("#hrs").hidden = !mine; label(); };
    bindHours(label);
  }
  if (bb) bb.onclick = () => { brief = !brief; bb.setAttribute("aria-pressed", brief); label(); };
  all(".kinds button", box).forEach(b => b.onclick = () => { all(".kinds button", box).forEach(o => o.setAttribute("aria-pressed", o === b)); kind = b.dataset.k; label(); });

  // ---- 복사할 말 ----
  const said = $("#said");
  const copy = async (btn, text, more = "") => {
    const note = btn.querySelector("span");
    all(".next button span", box).forEach(s => s.textContent = "");
    btn.closest(".next").after(said); said.hidden = false; said.innerHTML = esc(text) + more;
    try { await navigator.clipboard.writeText(text); note.textContent = "복사했어요"; } catch { note.textContent = "아래 글을 복사하세요"; }
  };
  const count = () => every.filter(inMine).length, span = `${dayOf(0)}~${dayOf(719)}`, longest = [...r.h].sort((a, b) => (b[1] - b[0]) - (a[1] - a[0]))[0];
  const b1 = $("#b1"), b2 = $("#b2");
  if (b1) b1.onclick = e => {
    const days = rest ? "날마다" : "평일";
    copy(e.currentTarget, `${x.name} 유료로 쓰고 있어요. ${span} 30일 동안 상태 페이지에 고장 글이 ${H}시간 걸려 있었고, 제가 일하는 ${days} ${from}시~${to}시에는 ${count()}시간이었어요. 이럴 때 크레딧이나 환불을 주는 기준이 있나요? 있다면 어떻게 신청하나요?`, /[a-z]/i.test(x.en) ? '<br><button class="again" id="en">영어로 복사</button>' : "");
    const b = $("#en"); if (b) b.onclick = () => copy(b1, `Hi, I'm a paying ${x.en} customer. Your status page (${r.url}) had incidents open for ${H} of the last 720 hours, ${count()} of them during my working hours (${from}:00-${to}:00 KST${rest ? "" : ", weekdays"}). Do you offer service credits or refunds for this, and how do I request one?`);
  };
  if (b2) b2.onclick = e => copy(e.currentTarget,
    `${c.name} 서비스를 고르고 있어. ${x.name}${jo(x.name, "은", "는")} ${span} 30일 동안 상태 페이지에 고장 글이 ${H}시간 걸려 있었어.${longest ? ` 가장 길었던 것은 "${longest[3]}"(${longest[1] - longest[0]}시간)이야.` : ""} 나는 ${rest ? "날마다" : "평일"} ${from}시부터 ${to}시까지 써. 그래도 ${x.name}${jo(x.name, "이", "가")} 나을까? 값과 기능까지 견줘서 답해 줘. 멈췄을 때 대신 쓸 것 2개와 미리 해 둘 일도 알려 줘.`,
    '<br><a href="https://chatgpt.com/" rel="noopener">ChatGPT</a><a href="https://claude.ai/new" rel="noopener">Claude</a><a href="https://gemini.google.com/app" rel="noopener">Gemini</a>');

  // ---- 점 누르기: 그 시간에 걸려 있던 글 ----
  svg.onclick = e => {
    const p = hit(e); if (p < 0) return;
    const here = r.h.filter(i => i[0] <= p && p < i[1]);
    tip.innerHTML = `<b>${dayOf(p)} ${p % 24}시</b> ` + (here.length ? here.slice(0, 2).map(i => i[4] ? `<a href="${esc(i[4])}" rel="noopener" lang="en">${esc(i[3])}</a>` : esc(i[3])).join(", ") + (here.length > 2 ? ` 밖에 ${here.length - 2}건` : "") : p < r.k || p >= r.z ? "이 시간은 기록을 못 읽어서 몰라요." : "걸려 있던 고장 글이 없어요.");
  };

  // ---- 지금 괜찮은지 상태 페이지에 묻기 ----
  const still = $("#still"), page = `<a href="${esc(r.url)}" rel="noopener">상태 페이지</a>`;
  if (still && r.l) {
    still.innerHTML = `지금 괜찮은지 ${page}에 묻고 있어요.`;
    askNow(r).then(a => {
      still.classList.add(a.state === "none" ? "ok" : "bad");
      still.innerHTML = a.state === "none" ? `<b>지금은 정상이라고 해요.</b> ${askedAt()}에 ${page}에 물었어요.` : `<b>지금 ‘${a.word}’${jo(a.word, "이라고", "라고")} 떠 있어요.</b> ${askedAt()}에 ${page}에 물었어요.`;
    }, () => { still.innerHTML = `지금 괜찮은지는 못 물어봤어요. ${page}에서 바로 볼 수 있어요.`; });
  }

  // ---- 갱신 2주 전 알림 (달력 파일) ----
  const ics = $("#ics");
  if (ics) ics.onclick = () => {
    const v = $("#bought").value;
    if (!v) { $("#bought").focus(); return; }
    const d = new Date(v + "T00:00:00"), now = new Date();
    do d.setFullYear(d.getFullYear() + +$("#yrs").value); while (d - 14 * 864e5 < now);
    const end = new Date(d); d.setDate(d.getDate() - 14);
    const ymd = t => `${t.getFullYear()}${String(t.getMonth() + 1).padStart(2, "0")}${String(t.getDate()).padStart(2, "0")}`;
    const next = new Date(d); next.setDate(next.getDate() + 1);
    const tx = s => s.replace(/([,;\\])/g, "\\$1");
    const t = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//gojang//KO", "BEGIN:VEVENT", `UID:${ymd(d)}-${Math.random().toString(36).slice(2)}@gojang`, `DTSTAMP:${now.toISOString().replace(/[-:]|\.\d+/g, "")}`,
      `DTSTART;VALUE=DATE:${ymd(d)}`, `DTEND;VALUE=DATE:${ymd(next)}`, `SUMMARY:${tx(x.name + " 갱신 2주 전, 고장 기록 다시 보기")}`,
      `DESCRIPTION:${tx(`${end.getMonth() + 1}월 ${end.getDate()}일에 다시 결제돼요. 기록: ${location.origin + location.pathname}`)}`, `URL:${location.origin + location.pathname}`, "BEGIN:VALARM", "TRIGGER:PT9H", "ACTION:DISPLAY", `DESCRIPTION:${tx(x.name + " 갱신 2주 전")}`, "END:VALARM", "END:VEVENT", "END:VCALENDAR"].join("\r\n");
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([t], { type: "text/calendar" })); a.download = "gojang.ics"; a.click();
    ics.textContent = `${d.getFullYear()}년 ${d.getMonth() + 1}월 ${d.getDate()}일에 알려 드려요`;
  };
})();
