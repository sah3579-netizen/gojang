// "안 되면 여기로": 쓰는 것마다 예비를 하나씩 정해 두는 한 장. 같은 일을 하면서, 지난 30일에 같이 고장 난 시간이 가장 적은 곳을 골라 둔다.
// 쓰는 것이나 예비를 바꿀 수 있고, 다 되면 단톡방에 글로 보내거나 그림 한 장으로 저장한다. 고른 것은 이 브라우저에만 남는다.
(() => {
  const box = document.querySelector("#spare");
  if (!box) return;
  const $ = (s, r = box) => r.querySelector(s), D = JSON.parse(document.querySelector("#d").textContent), G = D.spare, rows = [...box.querySelectorAll("#duos > li")];
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  // 같이 고장 난 시간을 아는 곳 먼저, 그 시간이 적은 차례, 같으면 AI가 같은 답에 나란히 많이 적은 차례 (build.py의 spare_of와 같은 셈)
  const best = (g, i) => g.u.map((_, j) => j).filter(j => j !== i).sort((a, b) => (g.b[i][a] < 0) - (g.b[i][b] < 0) || g.b[i][a] - g.b[i][b] || g.t[i][b] - g.t[i][a] || a - b)[0];
  const KEY = "gojang-spare", now = G.map(g => ({ i: g.i, j: best(g, g.i) }));      // 줄마다 쓰는 것(i, 안 쓰면 -1)과 예비(j)
  try { const was = JSON.parse(localStorage.getItem(KEY) || "null"); if (was) G.forEach((g, k) => { const [a, b] = was[g.job] || []; const i = a === "" ? -1 : g.u.findIndex(x => x.id === a), j = g.u.findIndex(x => x.id === b); if (a === "") now[k].i = -1; else if (i >= 0 && j >= 0 && i !== j) now[k] = { i, j }; }); } catch { /* 저장이 막힌 브라우저 */ }
  const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(Object.fromEntries(G.map((g, k) => [g.job, [g.u[now[k].i]?.id || "", g.u[now[k].j].id]])))); } catch { /* 저장이 막힌 브라우저 */ } };
  const both = (g, n) => { const h = g.b[n.i][n.j], d = g.d[n.i][n.j], when = d >= 26 ? "지난 30일" : `기록이 있는 ${d}일`; return h < 0 ? "고장 기록을 공개하지 않는 곳" : h ? `${when} 같이 고장 ${h}시간` : `${when} 같이 고장 난 적 없음`; };
  // 두 곳의 30일을 두 줄로 포갠 띠와, 둘 가운데 하나는 괜찮았던 시간 (build.py의 lanes, always와 같은 셈)
  const rec = (g, i) => D.recs[D.only.items[g.u[i].id]?.r], run = r => r.h.map(([a, b]) => `M${a} 0h${b - a}v7h-${b - a}z`).join("");
  const bed = (r, y) => `<rect x="${r.k}" y="${y}" width="${r.z - r.k}" height="7"/>`;      // 기록을 모르는 날은 비워 둔다
  const lanes = (a, b) => `<svg class="lanes" viewBox="0 0 720 15" preserveAspectRatio="none" aria-hidden="true">${bed(a, 0)}${bed(b, 8)}<path d="${run(a)}"/><path transform="translate(0 8)" d="${run(b)}"/></svg>`;
  const code = w => w.charCodeAt(w.length - 1) - 0xAC00, wa = w => (code(w) >= 0 && code(w) < 11172 ? code(w) % 28 : "lmnr136780".includes(w.slice(-1).toLowerCase())) ? "과" : "와";
  const sure = () => {
    const span = ({ g, n }) => { const p = rec(g, n.i), q = rec(g, n.j); return p && q ? Math.min(p.z, q.z) - Math.max(p.k, q.k) : 0; };
    const x = G.map((g, k) => ({ g, n: now[k] })).find(o => o.n.i >= 0 && span(o) >= 624);
    if (!x) return "";
    const H = span(x), h = x.g.b[x.n.i][x.n.j], a = x.g.u[x.n.i].name; return `${H === 720 ? "지난 30일" : "기록이 있는"} ${H}시간 ${h ? `가운데 ${H - h}시간은` : "내내"} ${a}${wa(a)} ${x.g.u[x.n.j].name} 가운데 하나는 고장 글이 없었어요.`;
  };
  const draw = () => { $("#sure").textContent = sure(); rows.forEach(row); };
  const row = (r, k) => {
    const g = G[k], n = now[k], off = n.i < 0, [a, b] = r.querySelectorAll(".who");
    r.classList.toggle("none", off); $("b", a).textContent = off ? "안 써요" : g.u[n.i].name; $("b", b).textContent = g.u[n.j].name; b.hidden = $(".to", r).hidden = off;
    const gr = $(".gr", r), u = g.u[n.j]; gr.hidden = off; gr.href = u.gr; gr.textContent = `AI 답 ${u.pct}%`; gr.setAttribute("aria-label", `${u.name}, AI 답의 ${u.pct}%. GenRank.com에서 보기`);
    $(".t", r).textContent = off ? "" : both(g, n); $("select", a).value = n.i; $("select", b).value = n.j; [...$("select", b).options].forEach(o => { o.disabled = +o.value === n.i; });
    $(".lanes", r)?.remove(); const p = off ? null : rec(g, n.i), q = rec(g, n.j); if (p && q) r.insertAdjacentHTML("beforeend", lanes(p, q));
  };
  rows.forEach((r, k) => {
    const g = G[k], [a, b] = r.querySelectorAll(".who"), make = (w, label, more, f) => { const s = document.createElement("select"); s.setAttribute("aria-label", label); s.innerHTML = g.u.map((x, i) => `<option value="${i}">${esc(x.name)}</option>`).join("") + more; w.append(s); s.onchange = () => { f(+s.value); keep(); draw(); }; };
    make(a, `${g.job}: 지금 쓰는 것`, '<option value="-1">안 써요</option>', v => { now[k] = { i: v, j: v < 0 ? now[k].j : best(g, v) }; });
    make(b, `${g.job}: 안 되면 쓸 것`, "", v => { now[k].j = v; });
  });
  draw();

  // 처음에는 셋만. 나머지는 쓰는 사람이 더 넣는다
  const add = $("#add"), list = $("#duos"); try { if (localStorage.getItem(KEY + "-all")) list.classList.add("all"); } catch { /* 저장이 막힌 브라우저 */ }
  if (add) { add.hidden = list.classList.contains("all"); add.onclick = () => { list.classList.add("all"); add.hidden = true; try { localStorage.setItem(KEY + "-all", "1"); } catch { /* 저장이 막힌 브라우저 */ } }; }

  const live = () => now.map((n, k) => ({ g: G[k], n, k })).filter(x => x.n.i >= 0 && (x.k < 3 || list.classList.contains("all"))), HOME = location.origin + location.pathname;
  const today = () => { const d = new Date(); return `${d.getMonth() + 1}월 ${d.getDate()}일`; };
  $("#pass").onclick = async () => {
    const text = `안 되면 여기로 (${today()})\n` + live().map(({ g, n }) => `${g.u[n.i].name} → ${g.u[n.j].name} ${g.u[n.j].open}`).join("\n") + `\n진짜 고장인지 보기: ${HOME}`, b = $("#pass");
    try { if (navigator.share && innerWidth < 1000) return await navigator.share({ text }); await navigator.clipboard.writeText(text); b.textContent = "복사했어요. 단톡방에 붙여 넣으세요"; } catch (x) { if (x?.name !== "AbortError") b.textContent = "복사를 못 했어요. 그림으로 저장해 주세요"; }
  };
  // 그림 한 장(1080x1350). 인쇄해서 붙여 둘 수 있게 흰 바탕에 큰 글씨
  const poster = async () => {
    await Promise.all([document.fonts.load("800 60px G"), document.fonts.load("500 30px G")]).catch(() => { });
    const c = document.createElement("canvas"), g = c.getContext("2d"), INK = "#14171a", RD = "#d92b1a", SUB = "#525b64", l = live(), TOP = 330, H = Math.min(272, 830 / l.length), BIG = Math.round(Math.min(92, H * .42));
    c.width = 1080; c.height = 1350;
    const put = (t, x, y, size, color, bold, align = "left") => { g.font = `${bold ? 800 : 500} ${size}px G, sans-serif`; g.fillStyle = color; g.textAlign = align; g.fillText(t, x, y); return g.measureText(t).width; };
    g.fillStyle = "#fff"; g.fillRect(0, 0, 1080, 1350);
    const w = put("안 되면 ", 60, 190, 132, INK, true); put("여기로", 60 + w, 190, 132, RD, true);
    put("새로고침 그만 누르고, 오른쪽을 여세요.", 66, 262, 38, SUB); put(today(), 1016, 262, 38, INK, true, "right");
    g.fillStyle = INK; g.fillRect(64, TOP - 24, 952, 5);
    l.forEach(({ g: u, n }, k) => {
      const y = TOP + k * H, a = u.u[n.i].name, b = u.u[n.j].name; let size = BIG;
      const Y = y + 42 + BIG * 1.02; put(u.job, 64, y + 32, 27, SUB); put(both(u, n).replace("지난 30일 ", "30일 "), 1016, y + 32, 25, SUB, false, "right");
      g.font = `800 ${size}px G, sans-serif`; while (size > 34 && g.measureText(`${a} → ${b}`).width > 905) { size -= 2; g.font = `800 ${size}px G, sans-serif`; }
      let x = 64 + put(a, 64, Y, size, INK, true); x += put(" → ", x, Y, size, SUB, true); g.fillStyle = INK; g.fillRect(x, Y - size * .98, g.measureText(b).width + 40, size * 1.32); put(b, x + 20, Y, size, "#fff", true);
      g.fillStyle = "#d9dde1"; g.fillRect(64, y + H - 14, 952, 2);
    });
    put("같은 일을 하는 곳 가운데 같이 고장 난 시간이 적은 곳이에요.", 64, 1204, 28, INK);
    put(`이름 출처: GenRank.com, ${box.dataset.weeks}. 고장 글은 각 회사 상태 페이지`, 64, 1246, 23, SUB);
    put("나만 안 돼요?", 64, 1306, 42, INK, true); put(HOME.replace(/^https?:\/\//, "").replace(/\/$/, ""), 1016, 1306, 26, INK, true, "right");
    return new Promise(ok => c.toBlob(ok, "image/png"));
  };
  $("#card").onclick = async () => {
    const blob = await poster(), file = new File([blob], "안 되면 여기로.png", { type: "image/png" });
    try { if (innerWidth < 1000 && navigator.canShare?.({ files: [file] })) return await navigator.share({ files: [file] }); } catch (x) { if (x?.name === "AbortError") return; }
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = file.name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9000);
    $("#card").textContent = "저장했어요";
  };
  box.poster = poster;
})();
