// 못 참겠어요: 가위를 누르면 실이 끊기고 가격표가 뚝 떨어진다
//   실은 참을 날이니, 실을 끊는 것은 "안 기다릴래요"라는 말이다. 기다리던 것은 다 떨어지고 지금 세일 중인 것만 남는다. 답도 바뀐다(말은 see.js의 quit)
//     같은 물건의 AI 추천(GenRank.com 순위) 가운데 지금 세일 중이고 가장 앞선 것
//     그런 것이 없으면 없다고, 가장 빠른 것이 며칠 뒤인지
//   "다시 묶기"를 누르면 기다리던 답으로 돌아온다
const Cut = ({ rows: R, btn: B, stop, answer }) => {
  const still = matchMedia("(prefers-reduced-motion:reduce)").matches, wait = ms => new Promise(q => setTimeout(q, ms));
  // 실 한 가닥(3차 곡선)을 k에서 둘로 나눈다. 앞 토막은 이름 밑에 늘어지고, 뒤 토막은 가격표를 따라간다
  const split = (d, k) => {
    const n = d.match(/-?[\d.]+/g).map(Number), P = [0, 2, 4, 6].map(i => [n[i], n[i + 1]]), mid = (a, b) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k];
    const a = mid(P[0], P[1]), b = mid(P[1], P[2]), c = mid(P[2], P[3]), e = mid(a, b), f = mid(b, c), g = mid(e, f), path = L => `M${L[0]}C${L[1]} ${L[2]} ${L[3]}`;
    return [path([P[0], a, e, g]), path([g, f, c, P[3]])];
  };
  // 이름 밑에 남는 토막이 다음 이름을 가리지 않을 만큼만 남기고 자른다
  const snip = st => { const q = st.getBoundingClientRect(), [near, far] = split(st.firstElementChild.getAttribute("d"), Math.min(.42, 46 / q.width)), e = near.match(/-?[\d.]+/g).map(Number); return { q, near, far, x: e[0], to: [e[6], e[7]] } };
  const drop = (hang, n) => {
    const st = hang.querySelector(".st"), tag = hang.querySelector(".tg"); if (!st || !tag) return;
    const o = hang.getBoundingClientRect(), tail = st.cloneNode(true), { q, near, far, x, to } = snip(st), down = Math.atan2((to[0] - x) * q.width / 100, to[1]) * 57.3;      // down: 앞 토막이 똑바로 늘어지는 각도
    tail.style.cssText = `position:absolute;left:${q.left - o.left}px;top:${q.top - o.top}px;width:${q.width}px;margin:0;transform-origin:100% 45%;z-index:6`;
    st.firstElementChild.setAttribute("d", near); tail.firstElementChild.setAttribute("d", far); st.after(tail); st.style.transformOrigin = `${x}% 0`;
    st.animate([0, 1.35, .7, 1.12, .92, 1].map(a => ({ transform: `rotate(${a * down}deg)` })), { duration: 1300, easing: "ease-in-out", fill: "forwards" });
    // 가격표와 뒤 토막은 구멍을 축으로 한 몸이 되어, 중력만큼 점점 빨리 떨어진다
    const deep = innerHeight - tag.getBoundingClientRect().top + 90, turn = [62, -48, 70, -56][n % 4], side = [26, -18, 34, -30][n % 4], fall = [{ transform: "none", easing: "ease-out" }, { transform: `translate(${side * .08}px,3px) rotate(${turn * .16}deg)`, offset: .14, easing: "cubic-bezier(.33,0,.67,.33)" }, { transform: `translate(${side}px,${deep}px) rotate(${turn}deg)` }];
    tag.style.zIndex = 6;
    for (const e of [tag, tail]) e.animate(fall, { duration: 420 + deep * .55, fill: "forwards" }).onfinish = () => e.style.visibility = "hidden";
  };
  // 가위가 단추에서 첫 실로 날아가 한 번 벌렸다 오므린다
  const fly = async st => {
    const s = B.querySelector("svg"), a = s.getBoundingClientRect(), { q, to } = snip(st), c = s.cloneNode(true); c.classList.add("fly");
    c.style.cssText = `left:${a.left}px;top:${a.top}px`; document.body.append(c);
    await c.animate([{ transform: "none" }, { transform: `translate(${q.left + q.width * to[0] / 100 - a.left - a.width / 2}px,${q.top + to[1] + 6 - a.top}px) rotate(90deg) scale(1.5)` }], { duration: 300, easing: "cubic-bezier(.3,.7,.3,1)", fill: "forwards" }).finished;
    c.classList.add("snip"); await wait(130); setTimeout(() => c.remove(), 420);
  };
  // 여기 가위가 있다고, 처음에 한 번 스스로 가위질해 보인다
  const wink = () => { const s = B.querySelector("svg"); if (still || document.hidden || B.hidden) return; s.classList.add("snip"); setTimeout(() => s.classList.remove("snip"), 400) };
  setTimeout(wink, 6200);
  B.onclick = async () => {
    if (R.classList.contains("snapped")) return; stop(); R.classList.add("snapped"); const H = [...R.querySelectorAll(".hg")].filter(h => h.querySelector(".st") && !h.querySelector(".tg.on"));      // 지금 세일 중인 가격표는 떨어지지 않고 남는다
    if (!still && H.length) { await fly(H[0].querySelector(".st")); navigator.vibrate?.(14); H.forEach((h, n) => setTimeout(() => drop(h, n), n * 90)); await wait(260 + H.length * 90) }
    answer();
  };
};
