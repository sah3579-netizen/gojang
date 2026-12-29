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
