// 살 것 목록을 놓고 며칠 참으면 되는지 정한다. 첫 화면(answer.js)이 쓰고, 사이트를 만들 때 build.py도 같은 것을 node로 부른다
// 목록 한 줄: {say: 적힌 이름, sale: 세일, item: 물건, no: 그 물건에서 AI 추천 몇 위, slug: GenRank.com 이름, ai: 추천한 AI 수}
const See = (() => {
  const W = typeof module !== "undefined" ? require("./when.js") : When;
  const E = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const G = s => s.replace(/(\d월) (?=\d)/g, "$1\u00a0");      // "1월"과 "14일"이 두 줄로 갈라지지 않게
  const GR = "https://www.genrank.com/ko-kr", per = (o, D) => o.sale && D.sales[o.sale] ? D.sales[o.sale].p : [];
  // 해마다 날짜가 들쭉날쭉해 "1월 중순 무렵"으로만 아는 세일이 그날쯤인가
  const may = (o, D, x) => per(o, D).find(p => p[2] === "무렵" && p[0] <= x && x <= (p[1] ?? p[0] + 60)) || null;
  const on = (o, D, x) => W.on(per(o, D), x), next = (o, D, T) => W.next(per(o, D), T), z = p => p && p[2] === "쯤" ? "쯤" : "";
  // 한 달 안에서 가장 많이 세일하는 첫날. 오늘이 이미 가장 많으면 오늘. 며칠인지 아는 세일이 하나도 없으면 "무렵"인 것으로(top은 0, may에 몇 가지인지)
  const most = (L, D, T) => {
    const at = f => { const c = Array.from({ length: D.lim + 1 }, (_, k) => L.filter(o => f(o, D, T + k)).length), n = Math.max(...c); return [c.indexOf(n), n] }, [k, top] = at(on), [j, m] = top ? [0, 0] : at(may);
    if (m) return { k: j, top: 0, may: m, n: L.length, hot: L.filter(o => may(o, D, T + j)), z: "무렵" };
    return { k, top, n: L.length, hot: L.filter(o => on(o, D, T + k)), z: top && L.some(o => { const p = on(o, D, T + k); return p && p[0] === T + k && z(p) }) ? "쯤" : "" };
  };
  // 태블릿 셋을 물어본 사람이 셋을 다 사지는 않는다. 한 물건을 견주는 목록이면 답은 GenRank.com 순위가 가장 앞선 것 하나를 놓고 한다.
  // 글이 무엇을 물은 답인지 알면(top) 그 물건에서, 모르면 절반 넘게 나온 물건에서. 서로 다른 물건을 모은 목록이면 고르지 않는다
  const lead = (L, D) => {
    const kin = o => (D.kin || {})[o.item] || o.item, K = L.filter(o => o.slug), c = {}; if (L.length < 2 || !K.length) return null;
    for (const o of K) c[kin(o)] = (c[kin(o)] || 0) + 1;
    const top = K.find(o => o.top), key = top ? kin(top) : Object.keys(c).sort((a, b) => c[b] - c[a])[0]; if (!top && (c[key] < 2 || c[key] * 2 <= K.length)) return null;
    // TV와 가성비 TV처럼 순위가 둘이면 이름이 더 많이 나온 쪽으로
    const M = K.filter(o => kin(o) === key), n = {}; for (const o of M) n[o.item] = (n[o.item] || 0) + 1;
    return M.sort((a, b) => n[b.item] - n[a.item] || a.no - b.no)[0];
  };
  const said = (o, D) => `AI ${D.six}${o.ai === D.of ? "이 모두" : ` 중 ${o.ai}곳이`} 추천, 합쳐서 ${o.no}위`;      // 여섯이 저마다 1위로 뽑았다는 뜻이 아니다
  // 며칠 참을까: 하나를 고르는 목록이면 가장 앞선 것이 세일하는 첫날(한 달 안에 없으면 오늘 사도 된다), 여러 물건을 살 거면 가장 많이 겹치는 첫날
  const best = (L, D, T) => {
    const o = lead(L, D), p = o && next(o, D, T), k = p ? W.left(p, T) : D.lim + 1; if (!o) return most(L, D, T);
    if (k > D.lim) return { k: 0, top: 0, may: 0, n: L.length, hot: [], z: "", lead: o };
    const wide = p[2] === "무렵", hot = [o, ...L.filter(x => x !== o && (wide ? may : on)(x, D, T + k))];
    return { k, top: wide ? 0 : hot.length, may: wide ? hot.length : 0, n: L.length, hot, z: wide ? "무렵" : k ? z(p) : "", lead: o };
  };
  // 큰 가격표에 적을 것: [빛깔, 윗줄, 아랫줄, 풀어 쓴 말]
  const tag = (L, D, T) => {
    const b = best(L, D, T), { k, top, n } = b, day = `${W.md(T + k)}${b.z || " " + W.wd(T + k)}`;
    if (b.lead) {
      if (!b.hot.length) return ["far", "그냥", "사도 돼요", `${b.lead.say}, ${next(b.lead, D, T) ? "한 달 안에 큰 세일이 없어요" : "해마다 하는 큰 세일을 못 찾았어요"}. ${said(b.lead, D)}`];
      const o = b.lead, w = (D.sales[o.sale].w ? `. ${D.sales[o.sale].w}` : "") + `. ${said(o, D)}`, p = b.may ? may(o, D, T + k) : on(o, D, T + k);
      return b.may ? ["soon", W.about(k), "참아요", `${o.say}, ${W.part(p[0])} 무렵 세일해요${w}`] : k ? ["soon", k === 1 ? `하루${b.z || "만"}` : `${k}일${b.z || "만"}`, "참아요", `${o.say}, ${W.md(T + k)}${b.z}부터 세일해요${w}`]
        : ["on", "지금이", "세일이에요", (p[1] === null ? o.say : `${o.say}, ${W.md(p[1])}까지 해요`) + w];
    }
    if (b.may) {
      const m = b.may, S = D.sales[b.hot[0].sale], p = `${W.part(may(b.hot[0], D, T + k)[0])} 무렵`;
      if (m * 2 < n) return ["soon long", `${m}가지는`, `${W.about(k)} 참아요`, `${b.hot.map(o => o.say).slice(0, 2).join(", ")}, ${p}. 나머지는 한 달 안에 찾은 세일이 없어요`];
      return ["soon", W.about(k), "참아요", `${p}, ` + (n === 1 ? `${S.n}. 아직 안 알려진 날이에요` : m < n ? `${n}가지 중 ${m}가지가 세일해요` : n === 2 ? "둘 다 세일해요" : `${n}가지가 다 세일해요`)];
    }
    if (!top) { const f = L.map(o => next(o, D, T)).filter(Boolean).sort((a, c) => a[0] - c[0])[0]; return ["far", "그냥", "사도 돼요", !f ? "해마다 하는 큰 세일을 못 찾았어요" : `한 달 안에는 큰 세일이 없어요. 가장 빠른 것이 ${f[2] === "무렵" ? W.part(f[0]) + " 무렵" : W.md(f[0]) + z(f)}이에요`] }
    // 누구나 되는 세일이 아니면 그것도 말한다: 애플 신학기 행사는 대학생과 교직원만
    const only = b.hot.filter(o => D.sales[o.sale].w), w = only.length ? `. ${only.length < top ? `${only.length}가지는 ` : ""}${D.sales[only[0].sale].w}` : "";
    const who = n === 1 ? D.sales[L[0].sale].n : top === n ? (n === 2 ? "둘 다 세일해요" : `${n}가지가 다 세일해요`) : `${n}가지 중 ${top}가지가 세일해요`;
    if (top * 2 < n) {      // 절반도 안 되면 다 참으라고 하지 않는다. 그것만 참고, 나머지는 어떤지 말한다
      const rest = L.filter(o => !b.hot.includes(o)).some(o => { const p = next(o, D, T); return p && W.left(p, T) <= D.lim });
      return [k ? "soon long" : "on long", `${top}가지는`, k ? `${k === 1 ? "하루" : k + "일"}${b.z || "만"} 참아요` : "지금이 세일", `${b.hot.map(o => o.say).slice(0, 2).join(", ")}. 나머지는 ${rest ? "날이 달라요" : "한 달 안에 찾은 세일이 없어요"}`];
    }
    if (n === 1 && !k) { const p = on(L[0], D, T); return ["on", "지금이", "세일이에요", `${who}${p[1] === null ? "" : `. ${W.md(p[1])}까지 해요`}${w}`] }
    return k ? ["soon", k === 1 ? `하루${b.z || "만"}` : `${k}일${b.z || "만"}`, "참아요", `${day}, ${who}${w}`] : ["on", "지금이", "세일이에요", who.replace("세일해요", "세일 중이에요") + w];
  };
  // 실을 k일 감았을 때의 큰 가격표. 그새 세일이 끝났고 다음 날짜를 모르면 "그냥 사도 돼요"가 아니라 끝났다고 한다
  const then = (L, D, T, k) => {
    const o = lead(L, D) || L[0], p = k && o && !next(o, D, T + k) && next(o, D, T);
    if (p) return ["far", "세일이", "끝났어요", `${o.say}. ${W.md(W.end(p))}까지였어요`];
    const q = k && o && !on(o, D, T + k) && may(o, D, T + k); return q ? ["on", "이 무렵", "세일해요", `${o.say}, ${W.part(q[0])} 무렵. 아직 안 알려진 날이에요`] : tag(L, D, T + k);
  };
  // 이번 주 AI들은 그 세일을 말해 줬나. 넣은 물건의 상표로, 모르면 그 물음으로 센다. GenRank.com이 모은 답 원문에서 센 것(read_answers.py)
  const hush = (o, D) => {
    const r = (D.rec || {})[o.tie || o.sale], a = r || ((D.hush || {})[o.item] ? ["", ...D.hush[o.item]] : null); if (!a || !D.wk) return "";
    return `<p class="hush">${D.wk}, ${r ? `${E(a[0])} 것을 골라 준` : `${E(W.jo(D.things[o.item], "을", "를"))} 묻고 받은`} AI 답 ${a[1].toLocaleString("ko-KR")}개 중 세일 날을 말해 준 답은 <b>${a[2]}개</b>${a[2] ? "뿐이에요" : "예요"}. 출처: <a class="nb" href="${E((D.qs || {})[o.item] || GR)}">GenRank.com 답 원문</a> <a class="nb" href="${D.base}/said/${D.tail}">센 방법</a></p>`;
  };
  // 큰 가격표 아래 두 줄: 무엇을 보고 골랐고 나머지는 어떤지, 그 순위가 GenRank.com의 어느 쪽에서 온 어느 주의 것인지
  const one = (L, D, T) => {
    const o = lead(L, D); if (!o) return "";
    const b = best(L, D, T), n = L.length, cite = `<p class="cite">출처: <a href="${E((D.qs || {})[o.item] || GR)}">GenRank.com ${E(D.things[o.item])}</a>${D.from_ ? ` <span class="nb">${G(D.from_)}</span>` : ""}. <a class="nb" href="${D.base}/how/${D.tail}#rank">합친 방법</a></p>${hush(o, D)}`, say = x => `<p class="one-pick">AI 추천이 가장 앞선 것으로 골랐어요. ${G(x)} <a class="nb" href="${D.base}/p/${o.item}/${D.tail}">${E(D.things[o.item])} 열 가지 다 보기</a></p>${cite}`;
    const m = most(L, D, T);
    if (!b.hot.length) {      // 앞선 것은 곧 세일하지 않지만 다른 것이 곧 세일하면, 그것도 알려 준다
      const x = [...m.hot].sort((a, c) => (a.no || 99) - (c.no || 99))[0], p = x && (m.may ? may : on)(x, D, T + m.k);
      const more = !p ? "나머지도 한 달 안에 찾은 세일이 없어요." : !m.k && !m.may ? `지금 세일 중인 것은 <b>${E(x.say)}</b>${x.item === o.item ? `(${x.no}위)` : ""}예요.` : `기다릴 수 있으면 <b>${E(x.say)}</b>${x.item === o.item ? `(${x.no}위)` : ""}, ${m.may ? W.part(p[0]) + " 무렵" : W.md(T + m.k) + m.z + "부터"} 세일해요.`;
      return say(more);
    }
    const c = b.hot.length, w = m.hot.filter(x => D.sales[x.sale].w), k = n === 2 ? "나머지 하나" : `나머지 ${n - 1}가지`, too = b.may ? "그 무렵에 세일해요" : b.k ? "그날 세일해요" : "지금 세일 중이에요";
    const rest = m.top > c ? `${m.top < n ? m.top + "가지가 함께" : n === 2 ? "둘 다" : n + "가지가 다"} 세일하는 날은 <b>${W.md(T + m.k)}${m.z}</b>이에요.${w.length ? ` ${w.length < m.top ? `${w.length}가지는 ` : ""}${E(D.sales[w[0].sale].w)}.` : ""}`
      : c === n ? `${k}도 ${too}.` : c > 1 ? `${k} 중 ${c - 1}가지도 ${too}.`
      : L.some(x => { const p = !b.hot.includes(x) && next(x, D, T); return p && W.left(p, T) <= D.lim }) ? "나머지는 날이 달라요." : `나머지는 한 달 안에 찾은 세일이 없어요.`;
    return say(rest);
  };
  const big = t => `<div class="big ${t[0]}"><b>${E(t[1])}<br>${E(t[2])}</b><span>${G(E(t[3]))}</span></div>`;
  // AI 답의 한 줄에 다는 가격표: 이름 옆에 언제 세일하는지, 아래에 어느 세일인지와 AI 몇 곳이 추천한 몇 위인지(GenRank.com의 그 이름으로 가는 링크)
  // 실을 k일 감았을 때 가격표가 어떻게 되나. 실 길이(x)가 남은 날이라, 감을수록 짧아지다가 세일 날에 이름에 닿는다
  const hang = (o, D, T, k = 0) => {
    const d = Math.floor(k + 1e-6), p = next(o, D, T + d); if (!p) return next(o, D, T) ? { c: "", t: "세일 끝", x: 0 } : { c: "no", t: W.hang(p, T)[1], x: 0 };
    const [c, t] = W.hang(p, T + d), wide = p[2] === "무렵"; if (k && wide && p[0] <= T + d) return { c: "on", t: "이 무렵 세일!", x: 0 };
    return { c, t: k && !wide && p[0] === T + d ? "세일 시작!" : t, x: W.far(p[0] - T - k) };
  };
  // one: 한 물건을 견주는 목록이면 줄마다 "태블릿"을 되풀이하지 않는다
  const row = (o, D, T, one) => {
    const S = D.sales[o.sale], p = next(o, D, T), h = hang(o, D, T);
    const by = o.slug ? `<span class="by"><a class="gr" href="${GR}/e/${encodeURIComponent(o.slug)}"><span class="vh">${E(o.say)} </span>GenRank ${one ? "" : E(D.things[o.item]) + " "}${o.new ? "새 " : ""}${o.no}위</a></span>` : "";
    const sl = p ? `<small><a class="sl" href="${D.base}/sale/${o.sale}/${D.tail}">${E(W.place(S.n, p))}</a>${S.w && S.w.length < 16 ? `. ${E(S.w)}` : ""}</small>` : "";
    // 캡처를 넣었으면(shot.js) 이름 대신 그 캡처에서 오려 온 줄. 가격표 옆에는 GenRank.com 순위를 적는다
    return `<li${o.cut ? ' class="ph"' : ""}><p class="nm">${o.cut ? `<img src="${o.cut}" alt="${E(o.say)}">` : `<b>${E(o.say)}</b>`}</p><div class="hg${h.x > .5 ? " long" : ""}" style="--x:${h.x.toFixed(3)}">${p ? W.cord(h.x) : ""}<em class="tg ${h.c}">${h.t}</em>${o.cut && by ? `<small>${by}</small>` : sl}</div>${o.cut ? "" : by}</li>`;
  };
  const rows = (L, D, T) => { const kin = o => (D.kin || {})[o.item] || o.item, one = L.length > 1 && L.every(o => !o.slug || kin(o) === kin(L.find(x => x.slug))); return L.map(o => row(o, D, T, one)).join("") };
  // 한 달 안에 세일이 없을 때 알림을 걸 다음 세일: 답으로 고른 것의, 아니면 목록에서 가장 빠른 것의
  const later = (L, D, T) => { const b = best(L, D, T); return b.top || b.may ? null : (b.lead ? [b.lead] : L).map(o => ({ o, p: next(o, D, T) })).filter(x => x.p).sort((x, y) => x.p[0] - y.p[0])[0] || null };
  // 기다리기 싫을 때: 같은 물건 가운데 지금 세일 중이고 AI가 가장 많이 추천한 것
  const alt = (L, N, D, T) => {
    const b = best(L, D, T); if (!L.length || !b.k && b.top || b.lead && !b.hot.length) return null;
    const c = {}; for (const o of L) if (o.item) c[o.item] = (c[o.item] || 0) + 1;
    const it = Object.keys(c).sort((a, b) => c[b] - c[a])[0];
    return it && N.filter(n => n.item === it && on(n, D, T)).sort((a, b) => a.no - b.no)[0] || null;
  };
  const other = (o, D, T) => o ? `기다리기 싫으면 <a href="${GR}/e/${encodeURIComponent(o.slug)}">${E(W.jo(o.name, "\0이", "\0가")).replace("\0", "</a>")} 지금 세일 중이에요. ${E(D.things[o.item])} ${o.no}위예요.` : "";
  // 못 참겠을 때(cut.js): 기다리라는 답이 나온 물건. 실을 끊을 수 있는 것은 이때뿐이다
  // 대신 살 것을 찾아야 하니, 한 물건을 묻고 받은 목록에만: 순위를 아는 이름이 절반이 넘고 모두 같은 물건인 것
  const keen = (L, D, T) => {
    const b = best(L, D, T), kin = o => (D.kin || {})[o.item] || o.item, K = L.filter(o => o.slug).sort((a, c) => a.no - c.no); if (!b.k && !b.may) return null;
    return b.lead || (K.length * 2 >= L.length && K.length && K.every(o => kin(o) === kin(K[0])) ? K[0] : null);
  };
  // 같은 물건의 추천(N) 가운데 지금 세일 중이고 가장 앞선 것. 없으면 없다고 하고, 가장 빠른 것이 언제인지
  const quit = (L, N, D, T) => {
    const o = keen(L, D, T), K = [...new Map(N.filter(n => n.item === o.item).sort((a, b) => b.no - a.no).map(n => [n.slug, n])).values()].reverse(), t = D.things[o.item], a = K.find(n => on(n, D, T)), link = n => `<a href="${GR}/e/${encodeURIComponent(n.slug)}">${E(n.name)}</a>`;
    const cite = `<p class="cite">출처: <a href="${E((D.qs || {})[o.item] || GR)}">GenRank.com ${E(t)}</a>${D.from_ ? ` <span class="nb">${G(D.from_)}</span>` : ""}</p>`;
    if (a) { const p = on(a, D, T); return { a, big: ["on", "대신 이건", "지금 세일", `${a.name}${p[1] === null ? "" : `, ${W.md(p[1])}까지 해요`}. ${said(a, D)}`], under: `<p class="one-pick">AI가 추천한 ${E(t)} ${K.length}개 가운데 지금 세일하는 것 중 가장 앞서요. ${link(a)}</p>${cite}` } }
    const f = K.map(n => [n, next(n, D, T)]).filter(x => x[1]).sort((x, y) => x[1][0] - y[1][0])[0], when = f[1][2] === "무렵" ? `${W.part(f[1][0])} 무렵이에요` : `${W.left(f[1], T) === 1 ? "내일이에요" : `${W.left(f[1], T)}일${z(f[1])} 뒤예요`}`;
    return { a: null, big: ["far long", "대신 살 것도", "세일 전이에요", `AI가 추천한 ${t} ${K.length}개 가운데 지금 세일하는 것이 없어요. 가장 빠른 것이 ${f[0].name}, ${when}`], under: cite };
  };
  // 해마다 하는 세일을 못 찾은 것에는: 상표를 가리지 않는 온라인몰 세일 가운데 가장 가까운 것
  const mall = (L, D, T) => {
    if (L.every(o => next(o, D, T))) return "";
    const [s, p] = D.malls.map(s => [s, W.next(D.sales[s].p, T)]).filter(x => x[1]).sort((a, b) => a[1][0] - b[1][0])[0], a = `<a href="${D.base}/sale/${s}/${D.tail}">${E(D.sales[s].n)}</a>`;
    return `<b>날짜 못 찾음</b>이라고 나온 것은 상표를 가리지 않는 온라인몰 세일을 노려 보세요. ` + (W.left(p, T) ? `다음은 ${a}, ${G(p[2] === "무렵" ? W.part(p[0]) + " 무렵" : W.md(p[0]) + z(p))}이에요.` : `${a}, 지금 하고 있어요.`);
  };
  // 단톡방에 보낼 말
  const tell = (L, D, T) => {
    const { k, top, z: q, hot, may: m, lead: o } = best(L, D, T), t = o && D.things[o.item], who = o && `AI ${D.six}${o.ai === D.of ? "이 다" : ` 중 ${o.ai}곳이`} 추천했고 합치면 ${t} ${o.no}위래.`;
    if (o && !hot.length) return `AI가 골라 준 ${W.jo(o.say, "은", "는")} 곧 하는 세일이 없으니 그냥 사도 된대. ${who}`;
    // 하나를 고른 목록이면: 며칠 차이로 놓칠 뻔했는지부터. 단톡방에서는 정보보다 이야기가 읽힌다
    if (o) { const p = m ? may(o, D, T + k) : on(o, D, T + k), a = `AI가 골라 준 ${o.say}, `; return a + (m ? `${W.about(k)} 참으면 세일이래. ${W.part(p[0])} 무렵이야. ` : k ? `오늘 샀으면 ${k === 1 ? "하루" : k + "일"}${q} 차이로 세일 놓칠 뻔. ${W.md(T + k)}${q}부터 세일해. ` : `지금 세일 중이래. ${p[1] === null ? "" : `${W.md(p[1])}까지야. `}`) + who }
    const names = (top || m ? hot : L).map(o => o.say).slice(0, 3).join(", ");
    if (m) return `${names} 살 거면 ${W.about(k)} 참자. ${W.part(may(hot[0], D, T + k)[0])} 무렵에 ${W.jo(D.sales[hot[0].sale].n, "이", "가")} 있대.`;
    if (!top) return `${names}, 곧 하는 세일이 없대. 그냥 사도 되겠어.`;
    const s = D.sales[hot[0].sale].n, p = on(hot[0], D, T + k), many = new Set(hot.map(o => o.sale)).size > 1;
    return k ? `${names} 살 거면 ${k === 1 ? "하루" : k + "일"}${q || "만"} 참자. ` + (many ? `${W.md(T + k)}${q}이면 다 세일이래.` : `${W.md(T + k)}${q}에 ${W.jo(s, "이", "가")} 있대.`) : `${names}, 지금 세일 중이래. ${s}${p[1] === null ? "" : `, ${W.md(p[1])}까지`}.`;
  };
  // AI에게 되돌려 줄 말: 세일 날은 AI가 모르는 것이니 알려 주고 다시 골라 달라고 한다
  const back = (L, D, T, url) => {
    const a = W.at(T), { k, top, z: q } = best(L, D, T);
    return `오늘은 ${a.getUTCFullYear()}년 ${W.md(T)}이야. 네가 추천한 것의 다음 세일 날${L.some(o => o.slug) ? `과, AI ${D.six}에게 물은 추천 순위` : ""}를 찾아왔어.\n` + L.map(o => {
      const p = next(o, D, T), S = D.sales[o.sale], ai = o.slug ? `. AI ${D.six}${o.ai === D.of ? "이 모두" : ` 중 ${o.ai}곳이`} 추천, ${D.things[o.item]} ${o.no}위` : ""; if (!p) return `- ${o.say}: 해마다 하는 큰 세일을 못 찾음${ai}`;
      const who = `(${W.place(S.n, p)}${S.w && S.w.length < 16 ? `, ${S.w}` : ""})`;
      return `- ${o.say}: ` + (p[2] === "무렵" ? `${W.part(p[0])} 무렵 세일 ${who}, 어림한 때` : p[0] <= T ? `지금 세일 중 ${who}${p[1] === null ? "" : `, ${W.md(p[1])}까지`}` : `${W.md(p[0])}${z(p)}부터 세일 ${who}${z(p) ? ", 지난 해들로 어림한 날" : ""}`) + ai;
    }).join("\n") + `\n값과 할인율은 나도 몰라. 모르는 값은 지어내지 말고 모른다고 해 줘.\n이 날짜까지 따져서 지금 살지, 기다릴지, 다른 것을 살지 다시 골라 줘.${top && k ? ` 알림을 걸 수 있으면 ${W.md(T + k)} 아침에 알려 줘.` : ""}\n${L.some(o => o.slug) ? "추천 순위 출처: GenRank.com\n" : ""}날짜 출처: ${url}`;
  };
  // 그 AI에게 맡기기. 세일 날을 한 번도 말해 주지 않던 AI가, 세일 날 아침에는 먼저 말을 걸게 한다(챗GPT의 예약 알림처럼 때맞춰 알려 주는 AI에서)
  // 돌려주는 것: [맡길 말, 언제, 그때 AI가 걸어 올 말]. 맡길 것이 없으면 null
  const ask = (L, D, T, url) => {
    const { k, hot, may: m, lead: o } = best(L, D, T), far = later(L, D, T), H = far ? [far.o] : o && hot.length ? [o] : hot.slice(0, 3); if (!H.length) return null;
    const p = far ? far.p : m ? may(H[0], D, T + k) : on(H[0], D, T + k), n = [...new Set(H.map(x => D.sales[x.sale].n))].join(", "), who = H.map(x => x.say).join(", "), more = `그때 값도 찾아보고, 더 나은 추천이 세일 중이면 그것도 말해 줘. 모르는 값은 모른다고 해 줘.\n날짜 출처: ${url}`;
    if (p[2] === "무렵") return [`${W.jo(n, "이", "가")} 며칠에 시작하는지 월요일 아침마다 찾아보고, 날짜가 나오면 나한테 먼저 알려 줘. 지난 해들로 보면 ${W.part(p[0])} 무렵이야. ${who} 살 날을 기다리고 있어.\n${more}`, "날짜가 나온 월요일 아침", `${n} 날짜가 나왔어요. ${W.jo(who, "은", "는")} 그날까지만 참으세요.`];
    if (p[0] <= T) return p[1] === null || p[1] <= T ? null : [`${W.md(p[1])} 아침 9시에 나한테 먼저 알려 줘. ${who} 세일이 그날 끝나(${n}).\n${more}`, `${W.md(p[1])} ${W.wd(p[1])} 아침 9시`, `${who} 세일이 오늘 끝나요.`];
    return [`${W.md(p[0])} 아침 9시에 나한테 먼저 알려 줘. 그날 ${who} 세일이 시작해(${n}${z(p) ? ", 지난 해들로 어림한 날" : ""}).\n${more}`, `${W.md(p[0])} ${W.wd(p[0])} 아침 9시`, `오늘이에요. ${who} 세일이 시작했어요.`];
  };
  return { E, G, GR, on, may, next, lead, later, hush, one, best, tag, then, big, hang, row, rows, keen, quit, alt, other, mall, tell, back, ask };
})();
if (typeof module !== "undefined") module.exports = See;
