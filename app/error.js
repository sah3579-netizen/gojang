// 안 될 때 화면에 적는 일은 모두 이 파일이 맡는다: 느린 응답, 오류, 빈 결과, 끊긴 인터넷. tests/phones.py가 하나씩 일부러 일으켜 본다
const Notice = {
  // 붙여 넣기 한 번을 지켜본다. say(말, 다시 할 일)는 붙여 넣은 칸 바로 아래의 빨간 칸에 적는다(answer.js의 oops)
  async watch(say, job, again, word = Notice) {
    const late = setTimeout(() => say(word.slow), Notice.slowAfter);                // 느린 응답: 1초가 넘으면 기다리고 있다고 적는다. 늦게라도 오면 이어서 답한다
    try { const found = await job(); if (!found.length) say(word.none); return found }      // 빈 결과: 아는 이름이 하나도 없으면 없다고 적는다
    catch (e) { say(word[e?.message] || word.failed, again); return [] }                                    // 오류: 못 받았다고 적고 "다시 하기" 단추를 준다
    finally { clearTimeout(late) }
  },
  // 캡처를 넣었을 때(shot.js). 읽는 동안에는 사진 위에 얼마나 읽었는지 적는다
  photo: {
    get: p => `처음 한 번만 글자 읽는 것을 받아요. ${Math.round(p * 100)}%`, read: p => `사진에서 이름을 읽고 있어요. ${Math.round(p * 100)}%`, slow: "",
    none: "<b>사진에서 아는 물건 이름을 못 찾았어요.</b> 이름이 나온 곳만 크게 캡처하거나 글로 붙여 넣어 주세요.",
    failed: "<b>글자 읽는 것을 못 받았어요.</b> 인터넷이 되는지 보고 다시 눌러 주세요.", photo: "<b>사진을 열지 못했어요.</b> 다른 사진으로 해 보거나 글로 붙여 넣어 주세요.",
  },
  // 파일 하나를 받는다. 15초 안에 안 오면 실패로 친다
  get: src => new Promise((ok, no) => {
    const s = document.createElement("script"), end = f => { clearTimeout(t); f() }, t = setTimeout(() => { s.remove(); no() }, Notice.giveUp);
    s.src = src; s.onload = () => end(ok); s.onerror = () => end(() => { s.remove(); no() }); document.head.append(s);
  }),
  slowAfter: 1000, slow: "물건 이름표를 받고 있어요. 인터넷이 느린 것 같아요.",
  giveUp: 15000, failed: "<b>물건 이름표를 못 받았어요.</b> 인터넷이 되는지 보고 다시 눌러 주세요.", again: "다시 하기",
  none: "<b>아는 물건 이름을 못 찾았어요.</b> 제품이나 상표 이름이 들어 있는 답을 붙여 넣어 주세요.",
  nosave: "이 브라우저는 저장을 막아 두어 걸 수 없어요",      // 걸어 두기를 눌렀는데 남길 수 없을 때, 단추에
  empty: "아직 없는 물건이에요. 다른 말로 찾아보거나 갈래에서 골라 주세요.",
  // 끊긴 인터넷과 묵은 화면은 맨 위 띠에(page.js의 band). GenRank.com에서 새 주를 두 주 넘게 못 받았을 때의 띠는 build.py의 band()가 적는다
  offline: made => `인터넷이 끊겼어요. ${made}에 만든 화면을 보고 있어요.`,
  stale: made => `${made}에 만든 화면이에요. 그 뒤에 새로 알려진 세일은 빠졌을 수 있어요.`,
};
