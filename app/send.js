// 알림 받기(내 달력에 넣기)와 단톡방에 알리기. 물건 쪽, 세일 쪽, 붙여 넣기 쪽이 함께 쓴다
const Send = {
  iso: x => When.at(x).toISOString().slice(0, 10).replace(/-/g, ""),
  link(href, text) { const a = document.createElement("a"); a.href = href; a.textContent = text; if (/^http/.test(href)) a.target = "_blank", a.rel = "noopener"; return a },
  // 하루짜리 일정을 내려받게 하고, 구글 달력 주소와 저절로 고쳐지는 달력(feed)도 같이 준다
  cal(day, name, msg, feed) {
    const say = name.replace(/[,;]/g, "\\$&"), d = Send.iso(day), e = Send.iso(day + 1);
    const ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//sale//ko", "BEGIN:VEVENT", `UID:${d}-${location.pathname.replace(/\W/g, "")}@sale`, `DTSTAMP:${Send.iso(When.today())}T000000Z`, `DTSTART;VALUE=DATE:${d}`, `DTEND;VALUE=DATE:${e}`, `SUMMARY:${say}`, `URL:${location.href.split("#")[0]}`, "BEGIN:VALARM", "TRIGGER:PT9H", "ACTION:DISPLAY", `DESCRIPTION:${say}`, "END:VALARM", "END:VEVENT", "END:VCALENDAR"].join("\r\n");
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([ics], { type: "text/calendar" })); a.download = "sale.ics"; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4e3);
    msg.replaceChildren(`${When.md(day)} 아침 9시에 알려 주는 일정을 내려받았어요. 열면 내 달력에 들어가요. `, Send.link(`https://calendar.google.com/calendar/render?action=TEMPLATE&text=${encodeURIComponent(name)}&dates=${d}/${e}&details=${encodeURIComponent(location.href.split("#")[0])}`, "구글 달력에 넣기"));
    if (!feed) return;
    const p = document.createElement("span"); p.className = "feed"; p.append("날짜가 바뀌면 내 달력도 저절로 바뀌게 하려면 ", Send.sub(feed)); msg.append(p);
  },
  // 저절로 고쳐지는 달력을 구독하는 곳: 애플 기기는 바로, 나머지는 구글 달력으로
  sub(feed) {
    const u = new URL(feed, location.href).href.replace(/^https?:/, "webcal:"), apple = /iPhone|iPad|Macintosh/.test(navigator.userAgent);
    return Send.link(apple ? u : `https://calendar.google.com/calendar/render?cid=${encodeURIComponent(u)}`, apple ? "이 세일 달력 구독하기" : "구글 달력에서 구독하기");
  },
  // 날짜가 아직 안 알려진 세일: 구독해 두면 날짜가 나온 날 내 달력에 저절로 들어온다
  wait(name, feed, msg) { msg.replaceChildren(`${name}은 날짜가 아직 안 알려졌어요. 달력을 구독해 두면 날짜가 나왔을 때 저절로 들어와요. `.replace(name + "은", When.jo(name, "은", "는")), Send.sub(feed)) },
  async tell(text, url, msg) {
    try { if (navigator.share) await navigator.share({ text, url }); else { await navigator.clipboard.writeText(text + "\n" + url); msg.textContent = `복사했어요. 단톡방에 붙여 넣으세요: ${text}` } }
    catch (x) { if (x.name !== "AbortError") msg.textContent = text + " " + url }
  },
};
