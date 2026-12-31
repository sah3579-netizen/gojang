// 캡처를 넣으면, 그 캡처 속 이름마다 실이 묶이고 세일 날짜가 매달린다. 휴대폰에서는 글을 복사하는 것보다 캡처가 빠르다
//   읽기    사진의 글자를 이 휴대폰 안에서 읽는다(Tesseract.js, 한국어와 영어). 사진은 어디에도 보내지 않는다
//   고치기  "로보락 510 MaxV"처럼 잘못 읽은 이름은 GenRank.com 이름표에서 가장 닮은 이름으로 바로잡는다
//   오리기  이름이 적힌 줄을 그 캡처에서 그대로 오려 온다. 실은 거기에 묶인다(see.js의 row, 당기고 끊는 것은 thread.js와 cut.js)
const Shot = (() => {
  // ---------- 읽기. 글자 읽는 것(6MB쯤)은 처음 쓸 때 한 번만 받고, 다음부터는 이 기기에 남은 것을 쓴다 ----------
  const LIB = "https://cdn.jsdelivr.net/npm/tesseract.js@7.0.0/dist/tesseract.min.js", LIMIT = 90000;
  const STEP = { "loading tesseract core": [.05, .3], "initializing tesseract": [.35, .05], "loading language traineddata": [.4, .55], "initializing api": [.95, .05], "recognizing text": [0, .9] };      // 받고 읽는 차례마다 얼마나 왔는지
  let eye = null, tell = () => {}, rest = 0;
  const soon = (p, ms) => new Promise((ok, no) => { const t = setTimeout(() => no(Error("slow")), ms); p.then(v => { clearTimeout(t); ok(v) }, e => { clearTimeout(t); no(e) }) });
  const warm = () => eye ||= soon(Notice.get(LIB).then(() => Tesseract.createWorker(["kor", "eng"], 1, { logger: m => tell(m), errorHandler: () => {} })), LIMIT).catch(e => { eye = null; throw e });
  // 읽기 좋은 크기로: 휴대폰 캡처는 키우고, 아주 긴 캡처와 카메라 사진은 줄인다
  const paper = async file => {
    const b = await createImageBitmap(file), k = Math.min(2, 1400 / b.width, Math.sqrt(9e6 / (b.width * b.height))), c = document.createElement("canvas"), g = c.getContext("2d", { willReadFrequently: true });
    c.width = Math.round(b.width * k); c.height = Math.round(b.height * k); g.imageSmoothingQuality = "high"; g.drawImage(b, 0, 0, c.width, c.height); return c;
  };
  const cell = s => s.trim().replace(/\s{3,}/g, " ¦ ");      // 표의 칸과 칸 사이
  const lines = r => (r.data.blocks || []).flatMap(b => b.paragraphs).flatMap(p => p.lines).filter(l => l.text.trim());
  // 한글을 영어로 잘못 읽은 낱말("스토케"를 "AEH"로). 아는 영어가 아니면 의심하고, 그 줄만 한국어로 한 번 더 읽어 그 낱말을 바꿔 넣는다
  let abc = null;
  const junk = w => /[a-z\d][|\]\[%=]|[|\]\[=][a-z\d]/i.test(w);
  const odd = (w, D) => { abc ||= new Set((D.names.map(n => n[0]).join(" ") + " AI LED OLED QLED TV PC USB GB TB LTE NFC UHD FHD HDR AS SPF PA EDP ANC SPA").toLowerCase().match(/[a-z]{2,}/g)); const m = w.match(/[a-z]{2,}/gi); return junk(w) || !!m && !m.every(x => abc.has(x.toLowerCase())) };
  const mend = (a, b, D) => {      // a: 두 말로 읽은 줄, b: 한국어로만 읽은 줄. 낱말을 차례로 맞춰 본다
    const A = a.split(/\s+/), B = b.split(/\s+/), same = (x, y) => x === y ? 0 : odd(x, D) && /[가-힣]/.test(y) ? .4 : 1, P = Array.from({ length: A.length + 1 }, (_, i) => Array.from({ length: B.length + 1 }, (_, j) => i && j ? 0 : i + j));
    for (let i = 1; i <= A.length; i++) for (let j = 1; j <= B.length; j++) P[i][j] = Math.min(P[i - 1][j - 1] + same(A[i - 1], B[j - 1]), P[i - 1][j] + 1, P[i][j - 1] + 1);
    for (let i = A.length, j = B.length; i && j;) if (P[i][j] === P[i - 1][j - 1] + same(A[i - 1], B[j - 1])) { i--; j--; if (odd(A[i], D) && /[가-힣]/.test(B[j])) A[i] = B[j] } else P[i][j] === P[i - 1][j] + 1 ? i-- : j--;
    return A.join(" ");
  };
  // say(무엇을, 얼마나): "get"은 글자 읽는 것을 받는 중, "read"는 사진을 읽는 중
  const read = async (file, D, say = () => {}) => {
    const c = await paper(file).catch(() => { throw Error("photo") }); let part = 0; say("get", 0);
    tell = m => { const go = m.status === "recognizing text", [a, b] = STEP[m.status] || [0, 0]; part = Math.max(part, a + b * (m.progress || 0)); say(go ? "read" : "get", part) };
    const work = async () => {
      const w = await warm(), look = async o => lines(await w.recognize(c, o, { text: false, blocks: true })); part = 0; say("read", 0);
      const L = (await look({})).map(l => ({ t: cell(l.text), x: l.bbox.x0, r: l.bbox.x1, y: l.bbox.y0, b: l.bbox.y1, w: l.words.map(x => ({ n: x.text.length, x: x.bbox.x0, r: x.bbox.x1 })) }));
      const Q = L.filter(l => l.t.split(/\s+/).some(x => odd(x, D))).slice(0, 12); if (!Q.length) return L;
      tell = () => {}; await w.reinitialize("kor", 1);
      for (const [i, l] of Q.entries()) { say("read", .9 + .1 * i / Q.length); l.t = mend(l.t, (await look({ rectangle: { left: Math.max(0, l.x - 6), top: Math.max(0, l.y - 5), width: l.r - l.x + 12, height: l.b - l.y + 10 } })).map(q => cell(q.text)).join(" "), D) }
      await w.reinitialize("kor+eng", 1); return L;
    };
    clearTimeout(rest); try { return { c, L: await soon(work(), LIMIT) } } finally { rest = setTimeout(() => { eye?.then(w => w.terminate()).catch(() => {}); eye = null }, 60000) }      // 1분 동안 안 쓰면 치워서 기억 자리를 비운다
  };
  // ---------- 고치기. 사진에서 서로 헷갈리는 글자는 한 글자로 본다: S와 5, O와 0, I와 l과 1, B와 8, AI와 "시" ----------
  const SAME = { 5: "s", 0: "o", "ㅇ": "o", 1: "l", i: "l", "|": "l", 8: "b", 시: "@" };
  const shape = s => {
    const l = s.toLowerCase(), k = [], at = [];
    for (let i = 0; i < l.length; i++) {
      const ai = l[i] === "a" && /[il1|]/.test(l[i + 1] || "") && !/[a-z]/.test(l[i + 2] || "") && !/[a-z]/.test(l[i - 1] || ""), c = ai ? "@" : SAME[l[i]] || l[i];
      if (/[0-9a-z가-힣@]/.test(c)) k.push(c), at.push(i); if (ai) i++;
    }
    return { k: k.join(""), at };
  };
  // 긴 줄 b에서 이름 a와 가장 닮은 토막: 몇 글자가 다른지(d), 어디서(s) 어디까지인지(e)
  const near = (a, b) => {
    let p = Array.from({ length: b.length + 1 }, (_, j) => [0, j]);
    for (let i = 1; i <= a.length; i++) {
      const q = [[i, 0]];
      for (let j = 1; j <= b.length; j++) { const x = p[j - 1][0] + (a[i - 1] !== b[j - 1]), y = p[j][0] + 1, z = q[j - 1][0] + 1; q.push(x <= y && x <= z ? [x, p[j - 1][1]] : y <= z ? [y, p[j][1]] : [z, q[j - 1][1]]) }
      p = q;
    }
    let e = 0; for (let j = 1; j <= b.length; j++) if (p[j][0] < p[e][0]) e = j;
    return { d: p[e][0], s: p[e][1], e };
  };
  // S10과 S8은 다른 물건이다. 숫자가 든 낱말은 한 글자도 다르면 안 된다
  let book = null;
  const shelf = D => {
    if (book?.D === D) return book.L;
    const L = [...new Set(D.names.map(n => n[0].replace(/\s*\([^)]*\)/g, "")))].map(name => { const w = name.split(/\s+/); return { name, k: shape(name).k, w: w.map(x => shape(x).k).filter(x => x.length > 1), num: w.filter(x => /\d/.test(x)).map(x => shape(x).k) } });
    return (book = { D, L: L.filter(n => n.k.length > 4 && n.w.length > 1) }).L;
  };
  const fix = (text, D) => {
    for (let n = 0, from = 0; n < 4; n++) {
      const { k, at } = shape(text.slice(from)); let top = null;
      for (const o of shelf(D)) {
        if (!o.w.some(w => k.includes(w))) continue;
        const m = near(o.k, k), got = k.slice(m.s, m.e); if (m.d > o.k.length / 6 || !o.num.every(w => got.includes(w))) continue;
        const v = o.k.length - 3 * m.d; if (!top || v > top.v) top = { v, o, a: from + at[m.s], z: from + at[m.e - 1] + 1 };
      }
      if (!top) break;
      text = text.slice(0, top.a) + top.o.name + text.slice(top.z).replace(/^[)）]/, ""); from = top.a + top.o.name.length;
    }
    return text;
  };
  // 화면 끝에서 꺾인 줄은 다시 잇는다. 안 그러면 "추천드 / 려요"의 "려"를 샴푸 상표로 읽는다
  const flow = (L, T) => {
    const edge = Math.max(...L.map(l => l.r)); let out = "";
    T = T.map(t => t.includes("¦") ? `| ${t.replace(/¦/g, "|")} |` : t);
    L.forEach((l, i) => { const n = L[i + 1], h = l.b - l.y, on = n && l.r > edge - h * 1.6 && n.y - l.b < h * .9 && n.y > l.y && !/^(?:[*•·○◦\-–|]|o\s|\(?\d{1,2}[.)]|[①-⑳@])/.test(T[i + 1]) && !/[.!?:]$/.test(T[i]); out += T[i] + (on ? /^[0-9a-z]/i.test(T[i + 1]) ? " " : "" : "\n") });
    return out;
  };
  // ---------- 오리기. 찾은 이름마다 그 이름이 적힌 줄 하나 ----------
  // 이름이 그 줄의 어디에 있는지: 닮은 토막의 첫 글자와 끝 글자의 자리
  const spot = (l, say) => {
    const { k, at } = shape(l.t), m = near(shape(say).k, k); if (m.e <= m.s) return [l.x, l.r];
    const no = i => l.t.slice(0, i).replace(/[\s¦]/g, "").length, from = no(at[m.s]), to = no(at[m.e - 1]); let n = 0, a = l.x, z = l.r;
    const at_ = (w, i) => w.x + (w.r - w.x) * Math.max(0, Math.min(1, i / w.n));      // "1.LG"처럼 붙어 읽힌 낱말은 글자 수만큼 나눈다
    for (const w of l.w) { if (n <= from) a = at_(w, from - n); if (n <= to) z = at_(w, to - n + 1); n += w.n } return a < z ? [a, z] : [l.x, l.r];
  };
  // 종이 빛깔: 오릴 자리에서 가장 많이 나오는 빛깔
  const tone = (c, y, b) => {
    const p = c.getContext("2d").getImageData(0, Math.max(0, y), c.width, Math.max(1, Math.min(c.height, b) - Math.max(0, y))).data, n = {}; let top = "";
    for (let i = 0; i < p.length; i += 4 * 7) { const k = `${p[i]},${p[i + 1]},${p[i + 2]}`; n[k] = (n[k] || 0) + 1; if (!top || n[k] > n[top]) top = k }
    const [r, g, u] = top.split(",").map(Number); return { pa: `rgb(${top})`, dark: r * .3 + g * .59 + u * .11 < 128 };
  };
  // 읽은 줄들에서 이름을 찾고, 이름마다 그것이 적힌 줄을 짝지어 준다: [{o: 찾은 이름, l: 그 줄}]
  const find = (L, D) => {
    if (!L.length) return []; const T = L.map(l => fix(l.t, D)), F = T.map(Paste.flat);
    const line = o => { const f = [Paste.flat(o.say), o.hit?.f].filter(Boolean), i = F.findIndex(x => f.some(y => x.includes(y))); if (i >= 0) return L[i]; const k = shape(o.say).k, m = L.map(l => near(k, shape(l.t).k).d), j = m.indexOf(Math.min(...m)); return m[j] < k.length * .5 ? L[j] : null };
    // 뒤쪽을 잘못 읽은 이름("잉글레시나 HE|FI")은 이름표에 적힌 이름으로 부른다
    return Paste.find(flow(L, T), D).map(o => { const l = line(o); if (o.hit && o.say.split(/\s+/).some(junk)) o.say = Paste.call(o.hit); return { o, l } });
  };
  const names = ({ c, L }, D, wide = 350) => {
    const H = find(L, D), G = H.filter(h => h.l); if (!G.length) return { L: H.map(h => h.o) };
    for (const h of G) h.at = spot(h.l, h.o.say);
    G.sort((a, b) => a.l.y - b.l.y || a.at[0] - b.at[0]);
    // 오리는 너비를 하나로 맞춰 글자 크기가 모두 같아 보이게. 너무 커지지도 작아지지도 않게
    const tall = Math.max(...G.map(h => h.l.b - h.l.y)), x = Math.max(0, Math.min(...G.map(h => Math.max(h.l.x, h.at[0] - tall * 1.6))) - tall * .35), r = Math.max(...G.map(h => h.at[1])) + tall * .6, w = Math.min(c.width - x, Math.max(r - x, wide * tall / 27)), { pa, dark } = tone(c, G[0].l.y, G[0].l.b);
    for (const h of G) {
      const high = h.l.b - h.l.y, pad = tall * .3, y = h.l.y - pad, t = high + pad * 2, k = Math.min(1, 1050 / w), n = document.createElement("canvas"), g = n.getContext("2d"); n.width = Math.round(w * k); n.height = Math.round(t * k);
      // 읽은 이름에 형광펜을 긋는다. 밝은 종이에서는 글자 밑에 깔리고, 어두운 화면에서는 밑줄이 된다
      const u = tall * .3 * k, pen = (top, u) => { g.fillStyle = "#ffd51e"; g.fillRect((h.at[0] - x) * k, top, (h.at[1] - h.at[0]) * k, u) }, foot = (high + pad * 1.05) * k;
      if (dark) g.drawImage(c, x, y, w, t, 0, 0, n.width, n.height), pen(foot + u * .1, Math.max(3, u * .28));
      else g.fillStyle = "#fff", g.fillRect(0, 0, n.width, n.height), pen(foot - u, u), g.globalCompositeOperation = "multiply", g.drawImage(c, x, y, w, t, 0, 0, n.width, n.height);
      h.o.cut = n.toDataURL("image/jpeg", .88); h.o.tip = dark ? 1 : Math.min(1, (h.at[1] - x) / w + .012);      // tip: 이름이 끝나는 자리. 단톡방에 보낼 그림에서 실을 묶는 곳(card.js)
    }
    return { L: [...G, ...H.filter(h => !h.l)].map(h => h.o), pa, dark };
  };
  return { warm, read, find, names, fix, mend };
})();
if (typeof module !== "undefined") module.exports = Shot;
