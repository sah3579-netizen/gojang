// 날짜로 하는 말은 모두 여기서 만든다. when.py와 글자 하나까지 같아야 한다(tests/test_when.py가 견준다)
// 세일 하나는 [시작, 끝, 말끝]. 날짜는 1970년부터 센 날수, 끝을 모르면 null. 말끝: 알림(회사가 알린 날) 규칙(달마다 정해진 날) 쯤 무렵(어림)
const When = {
  num: s => s ? Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10)) / 864e5 : null,
  today: () => { const n = new Date(); return Date.UTC(n.getFullYear(), n.getMonth(), n.getDate()) / 864e5 },
  at: x => new Date(x * 864e5),
  md: x => `${When.at(x).getUTCMonth() + 1}월 ${When.at(x).getUTCDate()}일`,
  sl: x => `${When.at(x).getUTCMonth() + 1}/${When.at(x).getUTCDate()}`,
  wd: x => "일월화수목금토"[When.at(x).getUTCDay()] + "요일",
  part: x => { const d = When.at(x).getUTCDate(); return `${When.at(x).getUTCMonth() + 1}월 ${d <= 10 ? "초" : d <= 20 ? "중순" : "말"}` },
  // 받침에 맞는 토씨
  jo: (w, a, b) => { const c = w.replace(/[^0-9a-z가-힣]+$/i, "").slice(-1); return w + (/[가-힣]/.test(c) ? ((c.charCodeAt(0) - 44032) % 28 ? a : b) : /[lmnr136780]/i.test(c) ? a : b) },
  // 어디서 하는지가 중요한 박람회는 이름 뒤에 곳을 붙인다
  place: (name, p) => p && p[3] ? `${name}(${p[3]})` : name,
  end: p => p[1] === null ? p[0] + 60 : p[1],
  on: (P, x) => P.find(p => p[2] !== "무렵" && p[0] <= x && x <= When.end(p)),
  next: (P, x) => P.find(p => When.end(p) >= x),
  left: (p, x) => Math.max(0, p[0] - x),
  // 작은 꼬리표에 들어갈 말
  chip(p, x) {
    if (!p) return ["no", "날짜 못 찾음"];
    const n = When.left(p, x);
    if (p[2] === "무렵") return [n <= 30 ? "soon" : "", When.part(p[0]) + " 무렵"];
    if (!n) return ["on", p[1] === null ? "세일 중" : p[1] === x ? "오늘까지" : `세일 중 ~${When.sl(p[1])}`];
    const z = p[2] === "쯤" ? "쯤" : "";
    return [n <= 30 ? "soon" : "", n > 99 ? `${Math.round(n / 30)}달${z || "쯤"} 뒤` : n === 1 ? `내일${z}` : `${n}일${z} 뒤`];
  },
  // AI 답에 다는 가격표에 들어갈 말: 곧 오는 것에는 "세일"까지 적는다
  hang(p, x) { const [c, t] = When.chip(p, x); return [c, c === "soon" && p[2] !== "무렵" ? `${t} 세일` : t] },
  // 실 길이가 곧 참을 날수다. 이틀과 반년이 한 줄에 들어오게 제곱근으로 줄인다: 이틀이면 10분의 1, 200일이면 끝까지
  far: n => Math.min(1, Math.sqrt(Math.max(0, n) / 200)),
  days: x => 200 * x * x,      // 거꾸로: 실 길이에서 남은 날
  // 이름에서 늘어져 가격표 구멍까지 가는 실
  cord(x) { const r = n => Math.floor(n + .5), a = r(30 - 28 * Math.min(1, x * 3)), s = r(24 + 12 * Math.min(1, x * 2)); return `<svg class="st" viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true"><path d="M${a} 0C${a} ${s} ${r(55 + 10 * Math.min(1, x * 2))} ${s} 100 18" vector-effect="non-scaling-stroke"/></svg>` },
  // 줄자 옆의 가격표들: 줄자를 어디로 당기든 헷갈리지 않게 "며칠 뒤"가 아니라 날짜로 적는다. x는 오늘, d는 줄자가 가리키는 날수. [세일 중인가, 말]
  label(P, x, d) {
    const p = When.next(P, x), now = When.on(P, x + d), z = p && p[2] === "쯤" ? "쯤" : "";
    if (now) return [true, When.tag(now)];
    if (!p) return [false, "날짜 못 찾음"];
    if (p[2] === "무렵") return [false, When.part(p[0]) + " 무렵"];
    if (p[1] !== null && p[1] < x + d) return [false, p[0] <= x ? `${When.sl(p[1])}까지만` : `${When.sl(p[0])}~${When.sl(p[1])}${z}`];      // 다음 세일이 그날에는 이미 끝난 것
    return [false, `${When.sl(p[0])}${z}부터`];
  },
  // 첫 화면 가격표: 언제까지 세일인지
  tag: p => p[1] === null ? "세일 중" : `세일 ~${When.sl(p[1])}${p[2] === "쯤" ? "쯤" : ""}`,
  // 날짜가 아직 안 알려진 세일("1월 중순 무렵")까지 얼마나 참나. 며칠이라고 못 박지 않는다
  about: n => n < 4 ? "조금만" : n < 11 ? "일주일쯤" : n < 25 ? `${Math.round(n / 7)}주쯤` : "한 달쯤",
  // 큰 가격표: [빛깔, 윗줄, 아랫줄, 풀어 쓴 말]
  big(p, x, name, who, lim = 30) {
    if (!p) return ["far", "그냥", "사도 돼요", `${When.jo(who, "은", "는")} 해마다 하는 큰 세일을 못 찾았어요`];
    const n = When.left(p, x), z = p[2] === "쯤" ? "쯤" : ""; name = When.place(name, p);
    if (p[2] === "무렵") return n <= lim ? ["soon", When.about(n), "참아요", `${When.part(p[0])} 무렵, ${name}. 아직 안 알려진 날이에요`] : ["far", "그냥", "사도 돼요", `한 달 안에는 큰 세일이 없어요. 다음은 ${When.part(p[0])} 무렵, ${name}`];
    if (!n) return ["on", p[1] === x ? "오늘이" : "지금이", p[1] === x ? "마지막이에요" : "세일이에요", p[1] === null ? `${name}. 끝나는 날은 아직 안 알려졌어요` : p[1] === x ? `${name}, 오늘 끝나요` : `${name}, ${When.md(p[1])}까지 ${p[1] - x + 1}일 남았어요`];
    if (n <= lim) return ["soon", n === 1 ? `하루${z ? "쯤" : "만"}` : `${n}일${z || "만"}`, "참아요", `${When.md(p[0])}${z || " " + When.wd(p[0])}, ${name}`];
    return ["far", "그냥", "사도 돼요", `한 달 안에는 큰 세일이 없어요. 다음은 ${When.md(p[0])}${z}, ${name}`];
  },
  // 세일 쪽의 큰 가격표: 날짜가 곧 답이다
  sale(p, x, name) {
    if (!p) return ["far", "정해진 날이", "없어요", `${name}, 다음 날짜는 아직 안 알려졌어요`];
    const n = When.left(p, x), z = p[2] === "쯤" ? "쯤" : "", c = n <= 30 ? "soon" : "far";
    if (p[2] === "무렵") return [c, When.part(p[0]), "무렵이에요", "아직 안 알려진 날이라 넓게 적었어요"];
    if (!n) return ["on", "지금", "하고 있어요", p[1] === null ? "끝나는 날은 아직 안 알려졌어요" : p[1] === x ? "오늘 끝나요" : `${When.md(p[1])}까지 ${p[1] - x + 1}일 남았어요`];
    return [c, When.md(p[0]) + z, "시작해요", (n === 1 ? `내일${z}이에요` : `${n}일${z} 남았어요`) + (p[1] === null || p[1] === p[0] ? "" : `. ${When.md(p[1])}${z || "까지"}${z ? " 끝나요" : " 해요"}`) + (p[3] ? `. ${p[3]}에서요` : "")];
  },
};
if (typeof module !== "undefined") module.exports = When;
