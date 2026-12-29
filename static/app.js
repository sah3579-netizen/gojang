// 먼저 맞혀 보고, 그다음 진짜 시간을 켠다. 서버로 보내는 것은 없다.
(() => {
  const $ = (s, r = document) => r.querySelector(s), all = (s, r = document) => [...r.querySelectorAll(s)];
  // 새 기록을 나흘 넘게 못 읽었으면 알린다 (?state=stale 로 미리 보기)
  const st = $("#stale"), at = document.body.dataset.at;
  if (st && at && (Date.now() - Date.parse(at) > 4 * 864e5 || location.search.includes("state=stale"))) st.hidden = false;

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
           <p class="say">${on.length}개를 골랐어요. 모두 조용했던 시간은 ${whole - n}시간이에요.${two ? ` 둘 넘게 겹친 시간은 ${two}시간이에요.` : ""}${on.length > 1 && n - without[1] >= 6 ? ` ${esc(S[without[0]].name)}${jo(S[without[0]].name, "을", "를")} 빼면 ${without[1]}시간으로 줄어요.` : ""}</p>
           <div class="mine"><button id="mine" aria-pressed="${work}">내가 일하는 시간만 세기</button><button id="link" aria-pressed="false">이대로 주소 복사</button>${hoursRow(work)}</div>`
        : `<p class="say">아래에서 내가 쓰는 것을 눌러 보세요. 점이 켜져요.</p>`;
      $("#n2").textContent = `${n}시간`;
      $("#each").innerHTML = on.length ? `<h2>하나씩 보면</h2><ul class="less">${on.map(i => [i, D.recs[S[i].r].h]).map(([i, h]) => [i, new Set(h.flatMap(([a, b]) => Array.from({ length: b - a }, (_, k) => a + k)).filter(h => !work || inMine(h))).size]).sort((a, b) => b[1] - a[1]).map(([i, k]) => `<li><a href="${esc(S[i].page)}">${esc(S[i].name)}</a><b>${k}시간</b></li>`).join("")}</ul>
           ${part.length ? `<p class="small">${part.map(i => esc(S[i].name)).join(", ")}${jo(S[part.at(-1)].name, "은", "는")} 며칠 치 기록만 들어 있어요.</p>` : ""}` : "";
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

  // ==== 하나씩 맞혀 보기 ====
  if (!$("#play")) return;
  const cats = D.cats, g = $("#g"), gv = $("#gv"), box = $("#answer"), guess = $("#guess");
  let ci = 0, pi = 0, kind = "", mine = false, brief = false, run = 0, open = false;
  const cur = () => cats[ci].items[pi], rec = () => D.recs[cur().r];

  // ---- 시간 셈 ----
  const cells = (k, b) => { const s = new Set(); for (const i of rec().h) if ((!k || i[2] === k) && !(b && i[1] - i[0] > 24)) for (let h = i[0]; h < i[1]; h++) s.add(h); return s; };

  const paint = (slow, done) => {
    const every = [...cells("")].sort((a, b) => a - b), pick = cells(kind, brief), on = every.filter(h => pick.has(h) && (!mine || inMine(h))), rest_ = every.filter(h => !(pick.has(h) && (!mine || inMine(h))));
    const n = $("#n"), me = ++run;
    off.setAttribute("d", slow ? "" : rest_.map(spot).join(""));
    if (!slow || calm || !on.length) { lit.setAttribute("d", on.map(spot).join("")); if (n) n.textContent = on.length; done && done(); return on.length; }
    const t0 = performance.now(), long = Math.min(2200, 700 + on.length * 14);
    const step = t => {
      if (me !== run) return;
      const k = Math.min(1, (t - t0) / long), upto = k * 720, now = on.filter(h => h < upto);
      lit.setAttribute("d", now.map(spot).join("")); n.textContent = now.length;
      k < 1 ? requestAnimationFrame(step) : (n.textContent = on.length, done && done());
    };
    requestAnimationFrame(step);
    return on.length;
  };

  const reset = () => {
    const x = cur(), c = cats[ci];
    run++; open = false; kind = ""; mine = brief = false;
    lit.setAttribute("d", ""); off.setAttribute("d", ""); $("#sel").setAttribute("r", 0); bandAt(false);
    const [a, z] = all(".unk", svg), left = Math.ceil(rec().k / 24) * DX, right = Math.ceil((720 - rec().z) / 24) * DX;
    a.setAttribute("width", left); z.setAttribute("width", right); z.setAttribute("x", X0 + 300 - right);
    box.hidden = true; box.innerHTML = ""; guess.hidden = false; tip.textContent = "점 하나가 한 시간이에요." + (left || right ? " 흐린 날은 기록을 못 읽은 날이에요." : "");
    const k = Math.min(c.total, 24), on = Math.round(x.n / c.total * k);
    $("#ai").innerHTML = `<span class="ticks" aria-hidden="true">${Array.from({ length: k }, (_, i) => `<i class="${i < on ? "on" : ""}"></i>`).join("")}</span><span>AI 답 ${c.total}개 중 <b>${x.n}개</b>가 부른 서비스 <a class="gr" href="${esc(x.gr)}" rel="noopener" aria-label="${esc(x.name)}, GenRank.com에서 AI 답 보기">GenRank</a></span>`;
  };

  const verdict = (me, H) => {
    const all_ = H >= 24 ? ` 모으면 꼬박 ${Math.floor(H / 24)}일${H % 24 ? ` ${H % 24}시간` : ""}이에요.` : "";
    if (!H) return me ? `${me}시간이라고 하셨는데, 30일 동안 고장 글이 하나도 없었어요.` : "맞히셨어요. 30일 동안 고장 글이 하나도 없었어요.";
    if (Math.abs(me - H) <= Math.max(2, H * .15)) return `${me}시간이라고 하셨죠? 거의 맞히셨어요.${all_}`;
    return `${me}시간이라고 하셨는데, 그보다 ${me > H ? "짧았어요" : "길었어요"}.${all_}`;
  };


  const show = () => {
    const x = cur(), c = cats[ci], r = rec(), me = +g.value, H = cells("").size;
    guess.hidden = true; box.hidden = false; open = true;
    const by = {}; r.h.forEach(i => (by[i[2]] ??= new Set(), Array.from({ length: i[1] - i[0] }, (_, k) => by[i[2]].add(i[0] + k))));
    const kinds = Object.entries(by).map(([k, s]) => [k, s.size]).sort((a, b) => b[1] - a[1]);
    const longest = [...r.h].sort((a, b) => (b[1] - b[0]) - (a[1] - a[0])).slice(0, 3);
    box.innerHTML =
      `<div class="res"><strong><span id="n">0</span><i>시간</i></strong><p>${r.z - r.k < 624 ? `기록이 있는 ${Math.round((r.z - r.k) / 24)}일 가운데` : "30일 720시간 가운데"}<br><span id="what">고장 글이 걸려 있던 시간</span></p></div>
       <p class="say">${esc(verdict(me, H))}${r.b != null && r.z - r.k >= 624 ? ` 그 앞 30일에는 ${r.b}시간이었어요.` : ""}${x.side ? " " + esc(x.side) : ""}</p>` +
      (H ? `<div class="mine"><button id="mine" aria-pressed="false">내가 일하는 시간만 세기</button>${r.h.some(i => i[1] - i[0] > 24) ? '<button id="brief" aria-pressed="false">하루 넘게 걸린 글은 빼기</button>' : ""}
        ${hoursRow(false)}</div>` : "") +
      (kinds.length > 1 ? `<div class="kinds" role="group" aria-label="고장 종류"><button aria-pressed="true" data-k="">모두</button>${kinds.slice(0, 6).map(([k, n]) => `<button aria-pressed="false" data-k="${esc(k)}">${esc(k)} <i>${n}</i></button>`).join("")}</div>` : "") +
      (longest.length && !D.one ? `<h3>가장 길었던 ${longest.length > 1 ? longest.length + "건" : "것"}</h3><ol class="log">${longest.map(line).join("")}</ol>` : "") +
      `<div class="next"><a href="${esc(r.url)}" rel="noopener">지금은 괜찮은지 보기<span>상태 페이지</span></a>${H ? '<button id="b1">보상 물어볼 말 복사<span></span></button>' : ""}<button id="b2">AI에게 다시 묻기<span></span></button>${
        D.one ? `<a href="#less">고장 시간이 더 짧은 ${esc(c.name)}<span>보기</span></a>` : `<a href="${esc(c.url)}">고장 시간이 더 짧은 ${esc(c.name)}<span>보기</span></a><a href="${esc(x.page)}">무슨 일이 있었나, 갱신 알림<span>보기</span></a>`}<a href="${esc(D.my)}">내가 쓰는 것 모두 모아 보기<span>보기</span></a></div>
       <div id="said" class="said" hidden></div>
       <button class="again" id="re">${!D.one && c.items.length > 1 ? "다음 서비스 맞히기" : "다시 맞히기"}</button> <a class="again" href="${esc(x.gr)}" rel="noopener">AI 추천 원문(GenRank.com)</a>
       <p class="small">기록의 범위: ${esc(r.c)}. </p>`;
    paint(true, () => { if (H) tip.textContent = "빨간 점을 누르면 무슨 일이었는지 보여요."; });

    const label = () => {
      if (svg.getBoundingClientRect().top < 0) $(".field").scrollIntoView({ block: "start" });
      $("#what").textContent = `${mine ? `${rest ? "날마다" : "평일"} ${from}시~${to}시에 ` : ""}${brief ? "하루 안에 끝난 " : ""}${kind ? `‘${kind}’ ` : ""}고장 글이 걸려 있던 시간`;
      bandAt(mine);
      paint(false);
    };
    const mb = $("#mine");
    if (mb) {
      mb.onclick = () => { mine = !mine; mb.setAttribute("aria-pressed", mine); $("#hrs").hidden = !mine; label(); };
      bindHours(label);
    }
    const bb = $("#brief");
    if (bb) bb.onclick = () => { brief = !brief; bb.setAttribute("aria-pressed", brief); label(); };
    all(".kinds button", box).forEach(b => b.onclick = () => { all(".kinds button", box).forEach(o => o.setAttribute("aria-pressed", o === b)); kind = b.dataset.k; label(); });

    const said = $("#said");
    const copy = async (btn, text, more = "") => {
      const note = btn.querySelector("span");
      all(".next button span", box).forEach(s => s.textContent = "");
      said.hidden = false; said.innerHTML = esc(text) + more;
      try { await navigator.clipboard.writeText(text); note.textContent = "복사했어요"; } catch { note.textContent = "아래 글을 복사하세요"; }
    };
    const count = () => [...cells("")].filter(inMine).length, span = `${dayOf(0)}~${dayOf(719)}`, days = rest ? "날마다" : "평일";
    const en = () => `Hi, I'm a paying ${x.en} customer. Your status page (${r.url}) had incidents open for ${H} of the last 720 hours, ${count()} of them during my working hours (${from}:00-${to}:00 KST${rest ? "" : ", weekdays"}). Do you offer service credits or refunds for this, and how do I request one?`;
    const b1 = $("#b1");
    if (b1) b1.onclick = e => {
      copy(e.currentTarget, `${x.name} 유료로 쓰고 있어요. ${span} 30일 동안 상태 페이지에 고장 글이 ${H}시간 걸려 있었고, 제가 일하는 ${days} ${from}시~${to}시에는 ${count()}시간이었어요. 이럴 때 크레딧이나 환불을 주는 기준이 있나요? 있다면 어떻게 신청하나요?`, /[a-z]/i.test(x.en) ? '<br><button class="again" id="en">영어로 복사</button>' : "");
      const b = $("#en"); if (b) b.onclick = () => copy(b1, en());
    };
    $("#b2").onclick = e => copy(e.currentTarget,
      `${c.name} 서비스를 고르고 있어. ${x.name}${jo(x.name, "은", "는")} ${span} 30일 동안 상태 페이지에 고장 글이 ${H}시간 걸려 있었어.${longest.length ? ` 가장 길었던 것은 "${longest[0][3]}"(${longest[0][1] - longest[0][0]}시간)이야.` : ""} 나는 ${days} ${from}시부터 ${to}시까지 써. 그래도 ${x.name}${jo(x.name, "이", "가")} 나을까? 멈췄을 때 대신 쓸 것 2개와 미리 해 둘 일도 알려 줘.`,
      '<br><a href="https://chatgpt.com/" rel="noopener">ChatGPT</a><a href="https://claude.ai/new" rel="noopener">Claude</a><a href="https://gemini.google.com/app" rel="noopener">Gemini</a>');
    $("#re").onclick = () => { if (!D.one && c.items.length > 1) { pi = (pi + 1) % c.items.length; const s = $("#p"); if (s) s.value = pi; } reset(); $("#play").scrollIntoView({ block: "start" }); };
  };
  const line = i => `<li><b>${esc(i[2])}</b><i>${i[1] - i[0]}시간</i><span>${esc(i[5])}</span>${i[4] ? `<a href="${esc(i[4])}" rel="noopener" lang="en">${esc(i[3])}</a>` : `<em lang="en">${esc(i[3])}</em>`}</li>`;

  // ---- 점 누르기: 그 시간에 걸려 있던 글 ----
  svg.onclick = e => {
    if (!open) return;
    const p = hit(e); if (p < 0) return;
    const here = rec().h.filter(i => i[0] <= p && p < i[1]);
    tip.innerHTML = `<b>${dayOf(p)} ${p % 24}시</b> ` + (here.length ? here.slice(0, 2).map(i => i[4] ? `<a href="${esc(i[4])}" rel="noopener" lang="en">${esc(i[3])}</a>` : esc(i[3])).join(", ") + (here.length > 2 ? ` 밖에 ${here.length - 2}건` : "") : p < rec().k || p >= rec().z ? "이 시간은 기록을 못 읽어서 몰라요." : "걸려 있던 고장 글이 없어요.");
  };

  const lists = () => all("[data-list]").forEach(l => l.hidden = +l.dataset.list !== ci);
  lists(); reset();
  g.oninput = () => gv.textContent = g.value + "시간";
  $("#open").onclick = show;
  const sel = $("#p");
  if (sel) sel.onchange = () => { pi = +sel.value; reset(); };
  all(".tabs button").forEach(b => b.onclick = () => {
    all(".tabs button").forEach(o => o.setAttribute("aria-selected", o === b));
    ci = +b.dataset.c; pi = 0;
    sel.innerHTML = cats[ci].items.map((x, i) => `<option value="${i}">${esc(x.name)}</option>`).join("");
    reset(); lists(); b.scrollIntoView({ block: "nearest", inline: "center" });
  });

  // 갱신 2주 전 알림 (달력 파일)
  const ics = $("#ics");
  if (ics) ics.onclick = () => {
    const v = $("#bought").value;
    if (!v) { $("#bought").focus(); return; }
    const d = new Date(v + "T00:00:00"), now = new Date(); 
    do d.setFullYear(d.getFullYear() + +$("#yrs").value); while (d - 14 * 864e5 < now);
    const end = new Date(d); d.setDate(d.getDate() - 14);
    const ymd = t => `${t.getFullYear()}${String(t.getMonth() + 1).padStart(2, "0")}${String(t.getDate()).padStart(2, "0")}`;
    const next = new Date(d); next.setDate(next.getDate() + 1);
    const nm = cur().name, tx = s => s.replace(/([,;\\])/g, "\\$1");
    const t = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//gojang//KO", "BEGIN:VEVENT", `UID:${ymd(d)}-${Math.random().toString(36).slice(2)}@gojang`, `DTSTAMP:${now.toISOString().replace(/[-:]|\.\d+/g, "")}`,
      `DTSTART;VALUE=DATE:${ymd(d)}`, `DTEND;VALUE=DATE:${ymd(next)}`, `SUMMARY:${tx(nm + " 갱신 2주 전, 고장 기록 다시 보기")}`,
      `DESCRIPTION:${tx(`${end.getMonth() + 1}월 ${end.getDate()}일에 다시 결제돼요. 기록: ${location.origin + location.pathname}`)}`, `URL:${location.origin + location.pathname}`, "BEGIN:VALARM", "TRIGGER:PT9H", "ACTION:DISPLAY", `DESCRIPTION:${tx(nm + " 갱신 2주 전")}`, "END:VALARM", "END:VEVENT", "END:VCALENDAR"].join("\r\n");
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([t], { type: "text/calendar" })); a.download = "gojang.ics"; a.click();
    ics.textContent = `${d.getFullYear()}년 ${d.getMonth() + 1}월 ${d.getDate()}일에 알려 드려요`;
  };
})();
