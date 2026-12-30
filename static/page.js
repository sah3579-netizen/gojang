// 물건 쪽과 세일 쪽: 만든 날이 아니라 여는 날에 맞춰 며칠 남았는지 다시 적는다
{
const W = When, T = W.today(), P = el => JSON.parse(el.dataset.p).map(p => [W.num(p[0]), W.num(p[1]), p[2], p[3]]), $ = i => document.getElementById(i);
for (const el of document.querySelectorAll(".chip[data-p]")) { const [c, t] = W.chip(W.next(P(el), T), T); el.className = "chip " + c; el.textContent = t }
for (const el of document.querySelectorAll(".rows .tg[data-p]")) { const [c, t] = W.hang(W.next(P(el), T), T); el.className = "tg " + c; el.textContent = t; el.parentElement.style.setProperty("--x", W.far(W.next(P(el), T) ? W.left(W.next(P(el), T), T) : 0)) }
for (const el of document.querySelectorAll(".big[data-p]")) { const p = W.next(P(el), T), s = el.classList.contains("sale"), [c, a, b, t] = s ? W.sale(p, T, el.dataset.n) : W.big(p, T, el.dataset.n, el.dataset.w); el.className = `big ${c}${s ? " sale" : ""}`; el.firstElementChild.replaceChildren(a, document.createElement("br"), b); el.lastElementChild.textContent = t.replace(/(\d월) (?=\d)/g, "$1\u00a0") }
// 인터넷이 끊겼거나 며칠째 새로 만들지 못한 화면이면 맨 위에 띠로 알린다
const band = () => {
  const b = $("band"), x = BUILT ? W.num(BUILT) : T, off = !navigator.onLine; b.dataset.old ??= b.hidden ? "" : b.textContent;
  b.textContent = off ? `인터넷이 끊겼어요. ${W.md(x)}에 만든 화면을 보고 있어요.` : T - x > 2 ? `${W.md(x)}에 만든 화면이에요. 그 뒤에 새로 알려진 세일은 빠졌을 수 있어요.` : b.dataset.old; b.hidden = !b.textContent;
};
band(); addEventListener("online", band); addEventListener("offline", band);
const g = document.querySelector(".go[data-p]");
if (g) {
  const p = W.next(P(g), T), n = W.place(g.dataset.n, p), i = g.dataset.i, w = p && W.left(p, T), z = p && p[2] === "쯤" ? "쯤" : "", msg = $("msg");
  const text = !p ? (i ? `${W.jo(g.dataset.w, "은", "는")} 해마다 하는 큰 세일이 없나 봐. ${i} 살 거면 그냥 사자.` : `${n}, 다음 날짜는 아직 몰라.`) : !w ? `${i ? i + " 살 거면 지금! " : ""}${n}${p[1] === null ? " 지금 하고 있대." : `, ${W.md(p[1])}까지래.`}` : p[2] === "무렵" ? `${i ? i + " 살 거면 조금 참자. " : ""}${W.part(p[0])} 무렵에 ${n} 한대.` : `${i ? `${i} 살 거면 ${w}일${z || "만"} 참자. ` : ""}${W.md(p[0])}${z}에 ${n} 시작이래.`;
  if (!p) $("cal").remove(), g.style.gridTemplateColumns = "1fr";
  else if (p[2] === "무렵") $("cal").onclick = () => Send.wait(n, g.dataset.f, msg);
  else {
    const cal = () => Send.cal(w ? p[0] : p[1] ?? T, `${i ? i + " 살 날: " : ""}${n} ${w ? "시작" + (z ? " (어림)" : "") : "마지막 날"}`, msg, g.dataset.f);
    $("cal").onclick = cal;
    // 지금 세일 중이면 할 일은 기다리기가 아니라 사러 가기다
    if (!w && g.dataset.u) {
      const a = Send.link(g.dataset.u, "세일하는 곳 열기"); a.id = "cal"; a.className = "buy"; $("cal").replaceWith(a);
      if (p[1] !== null && p[1] !== T) { const b = document.createElement("button"); b.type = "button"; b.className = "ln"; b.textContent = `끝나는 날(${W.md(p[1])}) 알림 받기`; b.onclick = cal; msg.replaceChildren(b) }
    }
  }
  $("tell").onclick = () => Send.tell(text, location.href, msg);
}
if ("serviceWorker" in navigator && BUILT) navigator.serviceWorker.register(BASE + "/sw.js").catch(() => {});
}
