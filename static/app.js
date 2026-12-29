// 먼저 맞혀 보고, 세어 둔 고장 이야기를 점으로 켠다. 서버로 보내는 것은 없다.
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  // 새 주 자료가 오래 안 왔으면 알린다 (?state=stale 로 미리 보기)
  const st = $("#stale"), wk = document.body.dataset.week;
  if (st && wk && ((Date.now() - Date.parse(wk + "T00:00:00+09:00")) / 864e5 > 16 || location.search.includes("state=stale"))) st.hidden = false;

  const raw = $("#d");
  if (!raw || !$("#play")) return;
  const D = JSON.parse(raw.textContent), cats = D.cats || [{ name: D.cat, items: [D.one] }];
  let ci = 0, pi = 0;
  const field = $(".dots.big"), g = $("#g"), gv = $("#gv"), box = $("#answer"), guess = $("#guess");
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const cur = () => cats[ci].items[pi];
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const num = r => r === 0 ? "0" : r < 9.95 ? r.toFixed(1) : r.toFixed(0);

  const reset = () => {
    const x = cur();
    field.innerHTML = ""; box.hidden = true; box.innerHTML = ""; guess.hidden = false;
    const k = Math.min(x.total, 24), on = Math.round(x.n / x.total * k);
    $("#ai").innerHTML = x.n
      ? `<span class="ticks" aria-hidden="true">${Array.from({ length: k }, (_, i) => `<i class="${i < on ? "on" : ""}"></i>`).join("")}</span><span>AI 답 ${x.total}개 중 <b>${x.n}개</b>가 부른 제품</span>`
      : `<span>이번 네 주 AI 답 ${x.total}개에는 안 나온 제품</span>`;
  };

  const verdict = (me, r) => {
    if (r === 0) return me === 0 ? "맞히셨어요. 읽은 후기에는 고장 이야기가 없었어요." : `${me}개라고 하셨는데, 읽은 후기에는 하나도 없었어요.`;
    const near = Math.abs(me - r) <= Math.max(1, r * 0.3);
    if (near) return `${me}개라고 하셨죠? 거의 맞히셨어요.`;
    const rare = r < 0.5 ? ` ${Math.round(1000 / r / 100) * 100}개에 하나꼴이라 점이 안 켜져요.` : "";
    return me > r ? `${me}개라고 하셨는데, 그보다 적었어요.${rare}` : `${me}개라고 하셨는데, 그보다 많았어요.`;
  };

  const show = () => {
    const x = cur(), me = +g.value;
    guess.hidden = true; box.hidden = false;
    const kinds = x.kinds || [], counted = kinds.some(k => k.r !== null);
    box.innerHTML =
      `<div class="res"><strong><span id="n">0</span><i>개</i></strong><p>후기 1,000개 가운데<br><span id="what">고장 이야기</span></p></div>
       <p class="say">${esc(verdict(me, x.rate))}${x.side ? " " + esc(x.side) : ""}</p>
       <p class="small">후기 ${x.reviews.toLocaleString("ko-KR")}개. ${esc(x.how)}(${esc(x.on)}).</p>` +
      (kinds.length ? `<h3>${counted ? "걱정되는 고장을 눌러 보세요" : "어떤 고장이었나"}</h3>` + (counted
        ? `<div class="kinds"><button aria-pressed="true" data-k="-1">모두</button>${kinds.map((k, i) => `<button aria-pressed="false" data-k="${i}">${esc(k.t)}</button>`).join("")}</div>`
        : `<p>${kinds.map(k => esc(k.t)).join(", ")}</p>`) : "") +
      `<div class="next"><button id="b1">판매자에게 물을 말 복사<span></span></button><button id="b2">AI에게 다시 묻기<span></span></button>${
        D.cats ? `<a href="${esc(cats[ci].url)}">고장 이야기가 더 적은 ${esc(cats[ci].name)}<span>보기</span></a><a href="${esc(x.url)}">이 제품 자세히, 무상 수리 알림<span>보기</span></a>` : `<a href="#less">고장 이야기가 더 적은 ${esc(D.cat)}<span>보기</span></a>`}</div>
       <div id="said" class="said" hidden></div>
       <button class="again" id="re">${D.cats && cats[ci].items.length > 1 ? "다음 제품 맞히기" : "다시 맞히기"}</button>${x.gr ? ` <a class="again" href="${esc(x.gr)}" rel="noopener">AI 추천 원문(GenRank.com)</a>` : ""}`;
    const n = $("#n"), dots = x.spots.map(([a, b]) => { const i = document.createElement("i"); i.style.left = (a + .5) * 2 + "%"; i.style.top = (b + .5) * 5 + "%"; return i; });
    if (calm || !dots.length) { dots.forEach(d => field.append(d)); n.textContent = num(x.rate); }
    else dots.forEach((d, i) => setTimeout(() => { if (box.hidden) return; d.className = "new"; field.append(d); n.textContent = i === dots.length - 1 ? num(x.rate) : i + 1; }, 180 + i * Math.min(260, 1800 / dots.length)));

    box.querySelectorAll(".kinds button").forEach(b => b.onclick = () => {
      box.querySelectorAll(".kinds button").forEach(o => o.setAttribute("aria-pressed", o === b));
      const k = +b.dataset.k, r = k < 0 ? x.rate : kinds[k].r, on = k < 0 ? dots.length : Math.max(1, Math.round(r)), from = k < 0 ? 0 : kinds.slice(0, k).reduce((s, q) => s + Math.max(1, Math.round(q.r)), 0) % Math.max(1, dots.length);
      dots.forEach((d, i) => { d.className = k < 0 || (i - from + dots.length) % dots.length < on ? "" : "off"; if (!d.isConnected) field.append(d); });
      n.textContent = num(r); $("#what").textContent = k < 0 ? "고장 이야기" : `‘${kinds[k].t}’ 이야기`;
    });
    const said = $("#said");
    const copy = async (btn, text, more = "") => {
      let ok = true;
      try { await navigator.clipboard.writeText(text); } catch { ok = false; }
      box.querySelectorAll(".next button span").forEach(s => s.textContent = "");
      btn.querySelector("span").textContent = ok ? "복사했어요" : "아래 글을 복사하세요";
      said.hidden = false; said.innerHTML = `${esc(text)}${more}`;
    };
    $("#b1").onclick = e => copy(e.currentTarget, `${x.name} 사려고 하는데요. ${x.ask}`);
    $("#b2").onclick = e => copy(e.currentTarget, x.ai, '<br><a href="https://chatgpt.com/" rel="noopener">ChatGPT</a><a href="https://claude.ai/new" rel="noopener">Claude</a><a href="https://gemini.google.com/app" rel="noopener">Gemini</a>');
    $("#re").onclick = () => { if (D.cats && cats[ci].items.length > 1) { pi = (pi + 1) % cats[ci].items.length; const s = $("#p"); if (s) s.value = pi; } reset(); $("#play").scrollIntoView({ block: "start" }); };
  };

  const lists = () => document.querySelectorAll("[data-list]").forEach(l => l.hidden = +l.dataset.list !== ci);
  lists();
  g.oninput = () => gv.textContent = g.value + "개";
  $("#open").onclick = show;
  const sel = $("#p");
  if (sel) sel.onchange = () => { pi = +sel.value; reset(); };
  document.querySelectorAll(".tabs button").forEach(b => b.onclick = () => {
    document.querySelectorAll(".tabs button").forEach(o => o.setAttribute("aria-selected", o === b));
    ci = +b.dataset.c; pi = 0;
    sel.innerHTML = cats[ci].items.map((x, i) => `<option value="${i}">${esc(x.name)}</option>`).join("");
    reset(); lists();
  });

  // 무상 수리가 끝나기 2주 전 알림 (달력 파일)
  const ics = $("#ics");
  if (ics) ics.onclick = () => {
    const v = $("#bought").value;
    if (!v) { $("#bought").focus(); return; }
    const d = new Date(v + "T00:00:00"); d.setFullYear(d.getFullYear() + +$("#yrs").value);
    const end = new Date(d); d.setDate(d.getDate() - 14);
    const ymd = t => `${t.getFullYear()}${String(t.getMonth() + 1).padStart(2, "0")}${String(t.getDate()).padStart(2, "0")}`;
    const day2 = new Date(d); day2.setDate(day2.getDate() + 1);
    const look = (D.faults || []).length ? D.faults.join(", ") : "켜지는지, 소리가 커졌는지, 새거나 깨진 곳이 있는지";
    const line = s => s.replace(/([,;\\])/g, "\\$1");
    const t = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//gojang//KO", "BEGIN:VEVENT", `UID:${ymd(d)}-${Math.random().toString(36).slice(2)}@gojang`, `DTSTAMP:${new Date().toISOString().replace(/[-:]|\.\d+/g, "")}`,
      `DTSTART;VALUE=DATE:${ymd(d)}`, `DTEND;VALUE=DATE:${ymd(day2)}`, `SUMMARY:${line(D.one.name + " 무상 수리 끝나기 2주 전")}`,
      `DESCRIPTION:${line(`${end.getMonth() + 1}월 ${end.getDate()}일에 끝나요. 살펴볼 것: ${look}`)}`, "BEGIN:VALARM", "TRIGGER:PT9H", "ACTION:DISPLAY", `DESCRIPTION:${line(D.one.name + " 점검")}`, "END:VALARM", "END:VEVENT", "END:VCALENDAR"].join("\r\n");
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([t], { type: "text/calendar" })); a.download = "gojang.ics"; a.click();
    ics.textContent = `${d.getFullYear()}년 ${d.getMonth() + 1}월 ${d.getDate()}일에 알려 드려요`;
  };
})();
