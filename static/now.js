// 지금 괜찮은지: 보는 사람의 브라우저가 그 회사의 공개 상태 페이지에 바로 묻는다. 우리 서버도 열쇠도 거치지 않는다.
// 돌려주는 것: { state: "none" | "minor" | "major" | "critical" | "maintenance", word }. 직접 열어 봐야 하는 곳은 null
window.askNow = async rec => {
  const WORD = { none: "정상", minor: "일부 고장", major: "큰 고장", critical: "전체 고장", maintenance: "점검 중" };
  const out = state => ({ state, word: WORD[state] });
  if (!rec.l) return null;
  const root = new URL("/", rec.url).href, [kind, product] = rec.l.split(":");
  const path = { page: "api/v2/status.json", slack: "api/v2.0.0/current", better: "index.json", google: "appsstatus/dashboard/incidents.json" }[kind];
  const stop = new AbortController(), late = setTimeout(() => stop.abort(), 8000);
  try {
    if (location.search.includes("state=noask")) throw 0;          // 못 읽었을 때의 화면을 미리 보기
    const r = await fetch(root + path, { signal: stop.signal, credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store" });
    if (!r.ok) throw r.status;
    const j = await r.json();
    if (kind === "page") return out(WORD[j.status.indicator] ? j.status.indicator : "minor");
    if (kind === "slack") return out(j.status === "ok" ? "none" : (j.active_incidents || []).some(i => i.type === "outage") ? "major" : "minor");
    if (kind === "better") return out({ operational: "none", degraded: "minor", downtime: "critical", maintenance: "maintenance" }[j.data.attributes.aggregate_state] || "minor");
    return out(j.some(i => !i.end && (i.affected_products || []).some(p => p.title === product)) ? "minor" : "none");
  } finally { clearTimeout(late); }
};
window.askedAt = () => { const t = new Date(); return `${t.getHours()}시 ${t.getMinutes()}분`; };

// ==== 지금 고장 난 곳: 열면 바로 묻는다 ====
(() => {
  const btn = document.querySelector("#asknow"); if (!btn) return;
  const $ = s => document.querySelector(s), D = JSON.parse($("#d").textContent), ids = Object.keys(D.items), say = $("#nowsay"), down = $("#down");
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const go = async () => {
    btn.disabled = true; down.innerHTML = "";
    const pages = new Map(ids.map(i => [D.items[i].url + D.items[i].l, D.items[i]])), got = {}; let n = 0;
    btn.textContent = `${ids.length}곳에 묻는 중`; say.textContent = "답이 오는 대로 켜져요.";
    ids.forEach(i => { const t = $("#lamp-" + i); t.className = ""; t.querySelector(".st").textContent = "묻는 중"; });
    await Promise.all([...pages].map(async ([key, rec]) => {
      let a = null; try { a = await askNow(rec); } catch { /* 못 물어본 곳은 직접 열어 보게 한다 */ }
      ids.filter(i => D.items[i].url + D.items[i].l === key).forEach(i => { got[i] = a; const t = $("#lamp-" + i); t.className = !a ? "na" : a.state === "none" ? "ok" : "bad"; t.querySelector(".st").textContent = a ? a.word : "직접 보기"; });
      btn.textContent = `${pages.size}쪽 가운데 ${++n}쪽이 답했어요`;
    }));
    const bad = ids.filter(i => got[i] && got[i].state !== "none"), na = ids.filter(i => !got[i]), ok = ids.length - bad.length - na.length;
    say.innerHTML = na.length === ids.length ? "지금은 한 곳에도 못 물어봤어요. 인터넷을 확인하고 다시 눌러 주세요."
      : `${askedAt()}에 물었어요. ` + (bad.length ? `<b>${bad.length}곳</b>에 고장 글이 떠 있어요.` : `답한 ${ok}곳 모두 정상이라고 해요.`) + (na.length ? ` ${na.length}곳은 직접 열어 봐야 해요.` : "");
    down.innerHTML = bad.map(i => {
      const x = D.items[i], alt = D.cats.map(c => [c, c.ids.find(([j]) => j === i)]).filter(([, me]) => me).map(([c, me]) => [me[2] || c.name, c.ids.filter(([j, , k]) => k === me[2] && got[j]?.state === "none").sort((a, b) => b[1] - a[1]).slice(0, 3)]).filter(([, l]) => l.length);      // 같은 일을 하는 곳만
      return `<li><p><a class="nm" href="${esc(x.page)}">${esc(x.name)}</a> <b>${esc(got[i].word)}</b> <a class="st" href="${esc(x.url)}" rel="noopener">상태 페이지</a></p>${alt.map(([c, l]) => `<p class="alt">지금 정상인 ${esc(c)}: ${l.map(([j, p]) => `<span><a href="${esc(D.items[j].page)}">${esc(D.items[j].name)}</a> <i>AI ${p}%</i></span>`).join(", ")}</p>`).join("")}</li>`;
    }).join("");
    btn.disabled = false; btn.textContent = "다시 물어보기";
  };
  btn.onclick = go;
  if (!document.hidden) go(); else addEventListener("visibilitychange", go, { once: true });
})();
