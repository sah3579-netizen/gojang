// 단톡방에 보낼 그림 한 장. 화면의 큰 가격표를 이 기기에서 그대로 그린다. 그림도 글도 우리에게 오지 않는다
const Card = {
  ink: "#17181a", hue: { on: ["#dd2c18", "#fff"], soon: ["#ffd51e", "#17181a"], far: ["#17181a", "#fff"], no: ["#eceae4", "#17181a"] },
  // 너비에 맞게 줄을 나눈다. 낱말 가운데서는 자르지 않고, 칸이 모자라면 줄임표
  wrap(g, s, w, most) {
    const out = [""]; for (const x of s.split(" ")) { const t = out[out.length - 1]; g.measureText((t + " " + x).trim()).width <= w || !t ? out[out.length - 1] = (t + " " + x).trim() : out.push(x) }
    if (out.length > most) { out.length = most; out[most - 1] += "…" }
    return out.map(t => { while (g.measureText(t).width > w && t.length > 2) t = t.replace(/.…?$/, "…"); return t });
  },
  fit(g, s, w, size) { do g.font = `800 ${size}px G,"Apple SD Gothic Neo","Noto Sans KR",sans-serif`; while (g.measureText(s).width > w && (size -= 4) > 30); return size },
  tag(g, x, y, w, h, cut, c, dot) { g.fillStyle = c; g.beginPath(); g.moveTo(x + cut * .62, y); g.lineTo(x + w, y); g.lineTo(x + w, y + h); g.lineTo(x + cut * .62, y + h); g.lineTo(x, y + h - cut); g.lineTo(x, y + cut); g.fill(); g.fillStyle = "#fff"; g.beginPath(); g.arc(x + cut * .72, y + h / 2, dot, 0, 7); g.fill() },
  // 이름에서 가격표 구멍까지 늘어진 실: 화면의 것과 같다
  string(g, a, b, c, d, e, f, h, i, w = 4, hue = Card.ink) { g.strokeStyle = hue; g.lineWidth = w; g.lineCap = "round"; g.beginPath(); g.moveTo(a, b); g.bezierCurveTo(c, d, e, f, h, i); g.stroke() },
  // t: 큰 가격표 [빛깔, 윗줄, 아랫줄, 풀어 쓴 말], rows: [[이름, 날짜, 빛깔(없으면 글자만), AI 몇 곳이 추천한 몇 위인지, 캡처에서 오려 온 줄]], foot: 맨 아래의 [한마디, 그 끝의 빨간 수, 주소, 추천 차례를 잰 기간], head: 하나를 고른 목록이면 [무엇, 고른 것]
  async draw(t, rows, foot, head) {
    await Promise.all(["800 60px G", "500 30px G"].map(f => document.fonts.load(f, "가"))).catch(() => {});
    const cuts = await Promise.all(rows.map(r => r[4] && new Promise(ok => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = r[4] })));      // 캡처를 넣었으면 이름 대신 그 캡처에서 오려 온 줄
    const c = document.createElement("canvas"), g = c.getContext("2d"), L = rows.slice(0, head ? 2 : 3), M = 64, W = 1080 - M * 2, body = (s, w = 500) => g.font = `${w} ${s}px G,"Apple SD Gothic Neo","Noto Sans KR",sans-serif`, gap = v => { if ("letterSpacing" in g) g.letterSpacing = v };
    c.width = c.height = 1080; g.fillStyle = "#fff"; g.fillRect(0, 0, 1080, 1080); g.textBaseline = "alphabetic";
    g.fillStyle = head ? "#5a6067" : Card.ink; body(head ? 38 : 40, head ? 500 : 800); g.fillText(head ? `AI가 골라 준 ${head[0]}` : "AI가 골라 준 거, 지금 사도 돼요?", M, 98);
    if (head) { g.fillStyle = Card.ink; gap("-0.045em"); Card.fit(g, head[1], W, 92); g.fillText(Card.wrap(g, head[1], W, 1)[0], M - 3, 196); gap("0px") }
    const [bg, fg] = Card.hue[t[0].split(" ")[0]], top = head ? 236 : 134, H = L.some(r => r[3]) ? 122 : 88, h = 928 - top - L.length * H;
    Card.tag(g, M, top, W, h, 120, bg, 24); if (head) Card.string(g, M + 14, 214, M - 40, 214 + h * .2, M - 6, top + h / 2 - 30, M + 86, top + h / 2, 5, bg === Card.ink ? "#8d897f" : Card.ink);
    const x = M + 150, w = W - 196; g.fillStyle = fg;
    body(38, 800); const sub = t[3].split(". ").flatMap((s, k, A) => Card.wrap(g, k < A.length - 1 ? s + "." : s, w, 2)).slice(0, 3), room = h - 74 - sub.length * 50, size = Math.min(Card.fit(g, t[1], w, 196), Card.fit(g, t[2], w, 196), Math.floor(room / 2.2));
    g.font = `800 ${size}px G,"Apple SD Gothic Neo","Noto Sans KR",sans-serif`; gap("-0.05em");
    const y = top + 26 + size; g.fillText(t[1], x, y); g.fillText(t[2], x, y + size * 1.12); gap("0px");
    body(38, 800); sub.forEach((s, k) => g.fillText(s, x, top + h - 34 - (sub.length - 1 - k) * 50));
    // 이름마다 달린 가격표: 화면과 같은 모양. 받은 사람이 언제 봐도 맞게 "2일 뒤"가 아니라 날짜로
    L.forEach(([name, day, hue, gr], k) => {
      const q = top + h + 16 + k * H, mid = q + 38; if (k) g.fillStyle = "#d9d6ce", g.fillRect(M, q - 2, W, 2);
      body(34, 800); const d = g.measureText(day).width, wide = d + (hue ? 82 : 0); if (hue) Card.tag(g, M + W - wide, mid - 29, wide, 58, 19, Card.hue[hue][0], 7);
      g.fillStyle = hue ? Card.hue[hue][1] : "#5a6067"; g.fillText(day, M + W - d - (hue ? 26 : 0), mid + 13);
      const cut = cuts[k], room = W - wide - 44; let a = M + 10; const z = M + W - wide + 14;
      if (cut) { const w = Math.min(room, 62 * cut.width / cut.height); g.drawImage(cut, 0, 0, w * cut.height / 62, cut.height, M, mid - 31, w, 62); a += Math.min(w, 62 * cut.width / cut.height * L[k][5]) }
      else { g.fillStyle = Card.ink; body(39, 800); const say = Card.wrap(g, name, W - wide - 60, 1)[0]; a += g.measureText(say).width; g.fillText(say, M, mid + 14) }
      if (hue && z - a > 24) Card.string(g, a, mid - 4, a + (z - a) * .26, mid + 26, a + (z - a) * .74, mid + 26, z, mid, 3.4);
      if (gr) g.fillStyle = "#5a6067", body(29), g.fillText(Card.wrap(g, gr, W - 20, 1)[0], M, mid + 60);
    });
    g.fillStyle = Card.ink; g.fillRect(0, 964, 1080, 116); g.fillStyle = "#fff"; for (let z = 36; body(--z, 800), z > 24 && g.measureText(foot.slice(0, 2).join(" ")).width > W;); g.fillText(foot[0], M, 1016); if (foot[1]) { const n = g.measureText(foot[0] + " ").width; g.fillStyle = "#ffd51e"; g.fillText(foot[1], M + n, 1016) }
    g.fillStyle = "#c9c7c0"; body(27); g.fillText(foot[2], M, 1056); if (foot[3]) g.textAlign = "right", g.fillText(foot[3], M + W, 1056), g.textAlign = "left";
    const blob = await new Promise(ok => c.toBlob(ok, "image/png")); return new File([blob], "sale.png", { type: "image/png" });
  },
};
