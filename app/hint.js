// 이름을 다 안 적어도 되게: "로보"까지만 적으면 아래에 이름이 나오고, 누르면 바로 답이 나온다. 아무것도 안 적었거나 못 찾았을 때는 많이 찾는 물건을 보여 준다
const Hint = ({ at, things, names, pick }) => {
  const flat = s => s.toLowerCase().replace(/[\s\-·()]+/g, "");
  // 물건 이름이 먼저, 그다음 제품 이름. 그 글자로 시작하는 것을 앞에
  const find = (t, N, n = 4) => {
    const w = flat(t); if (!w || t.includes("\n") || t.length > 20 || things.some(x => flat(x) === w)) return [];
    const L = [...things, ...N].filter(x => { const f = flat(x); return f.includes(w) && f !== w }).map((x, k) => [x, k]);
    return [...new Set(L.sort((a, b) => !flat(a[0]).startsWith(w) - !flat(b[0]).startsWith(w) || a[1] - b[1]).map(x => x[0]))].slice(0, n);
  };
  const draw = (L, lead) => { at.hidden = !L.length; at.replaceChildren(...lead && L.length ? [Object.assign(document.createElement("span"), { textContent: lead })] : [], ...L.map(x => Object.assign(document.createElement("button"), { type: "button", textContent: x, onclick: () => pick(x) }))) };
  return { find, off: () => draw([]), few: () => draw(things.slice(0, 4), "이런 물건은 알아요"), show: t => { const L = find(t, names()); draw(L); return L.length } };
};
if (typeof module !== "undefined") module.exports = Hint;
