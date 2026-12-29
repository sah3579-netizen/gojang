// 모두 보기: 열면 44곳의 상태 페이지에 한 번에 묻는다. 묻는 법은 only.js의 askNow에 있다.
(() => {
  const btn = document.querySelector("#asknow"); if (!btn) return;
  const $ = s => document.querySelector(s), D = JSON.parse($("#d").textContent), ids = Object.keys(D.items), say = $("#nowsay"), down = $("#down");
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const go = async () => {
    btn.disabled = true; down.innerHTML = "";
    const keyOf = i => D.items[i].url + D.items[i].l + (D.items[i].p || ""), pages = new Map(ids.map(i => [keyOf(i), D.items[i]])), got = {}; let n = 0;      // 한 회사의 여러 제품은 제품마다 따로 본다
    btn.textContent = `${ids.length}곳에 묻는 중`; say.textContent = "답이 오는 대로 켜져요.";
    ids.forEach(i => { const t = $("#lamp-" + i); t.className = ""; t.querySelector(".st").textContent = "묻는 중"; });
    await Promise.all([...pages].map(async ([key, rec]) => {
      let a = null; try { a = await askNow(rec); } catch { /* 못 물어본 곳은 직접 열어 보게 한다 */ }
      ids.filter(i => keyOf(i) === key).forEach(i => { got[i] = a; const t = $("#lamp-" + i); t.className = !a ? "na" : a.state === "none" ? "ok" : "bad"; t.querySelector(".st").textContent = a ? a.word : "직접 보기"; });
      btn.textContent = `${pages.size}곳 가운데 ${++n}곳이 답했어요`;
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
