// 하루가 1초. 고장 글이 걸려 있던 시간에는 그 서비스가 맡은 악기의 소리를 끈다. 서버로 보내는 것은 없다.
(() => {
  const box = document.querySelector("#band");
  if (!box) return;
  const $ = (s, r = box) => r.querySelector(s), all = (s, r = box) => [...r.querySelectorAll(s)];
  const D = JSON.parse(document.querySelector("#d").textContent), B = D.band, HOURS = 720, LEN = 30, RATE = HOURS / LEN;
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const jo = (w, a, b) => { const c = w.replace(/\)$/, "").slice(-1), k = c.charCodeAt(0) - 0xAC00; return k >= 0 && k < 11172 ? (k % 28 ? a : b) : "lmnr136780".includes(c.toLowerCase()) ? a : b; };
  const dayOf = h => { const d = new Date(D.start + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + Math.floor(h / 24)); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일`; };
  const PAN = [0, -.25, .45, -.5, .35, .2, -.2, .5, 0, 0];
  const btn = $("#bp"), now = $("#now"), rows = all(".seat"), least = $("#least"), send = $("#send");

  // ---- 자리마다 누가 앉았는지 ----
  const seats = B.seats.map((s, i) => ({ ...s, el: rows[i], items: D.cats[s.c].items, cat: D.cats[s.c], ins: $(".ins i", rows[i]).textContent }));
  const spans = r => { const out = []; for (const [a, b] of r.h.map(h => [h[0], h[1]]).sort((x, y) => x[0] - y[0])) { const l = out.at(-1); l && a <= l[1] ? l[1] = Math.max(l[1], b) : out.push([a, b]); } return out; };
  let work = false;                                               // 평일 9시~18시에 난 고장만 셀까
  const office = h => !D.off[Math.floor(h / 24)] && h % 24 >= 9 && h % 24 < 18, WORK = Array.from({ length: HOURS }, (_, h) => h).filter(office).length;
  const cells = r => { const on = new Uint8Array(HOURS); spans(r).forEach(([a, b]) => on.fill(1, a, b)); if (work) for (let h = 0; h < HOURS; h++) if (!office(h)) on[h] = 0; return on; };
  const runs = on => { const out = []; for (let h = 0; h < HOURS; h++) if (on[h]) { const l = out.at(-1); l && l[1] === h ? l[1]++ : out.push([h, h + 1]); } return out; };
  const share = s => D.one ? 1 : s.x.n / s.cat.total;
  const sit = s => {
    const x = s.items[s.pick], r = x && D.recs[x.r];
    s.x = x; s.rec = r; s.on = r ? cells(r) : new Uint8Array(HOURS); s.out = runs(s.on); s.sum = new Uint16Array(HOURS + 1);
    for (let h = 0; h < HOURS; h++) s.sum[h + 1] = s.sum[h] + s.on[h];
  };
  const union = () => { let n = 0; for (let h = 0; h < HOURS; h++) n += seats.some(s => s.on[h]); return n; };
  const show = s => {
    const el = s.el, x = s.x, box_ = o => o.map(([a, b]) => `M${a} 0h${Math.max(2, b - a)}v40H${a}z`).join("");
    el.classList.toggle("none", !x); el.classList.toggle("long", !!x && x.name.length > 6);
    $(".who b", el).textContent = x ? x.name : "안 써요";
    const sel = $("select", el); if (sel) sel.value = s.pick;
    $(".ghost .out", el).setAttribute("d", x ? box_(spans(s.rec)) : "");      // 옅은 칸은 모두, 진한 칸은 세는 것만
    all(".real .out, clipPath path", el).forEach(p => p.setAttribute("d", box_(s.out)));
    if (x) el.style.setProperty("--w", (1.8 + 2.4 * share(s)).toFixed(2));
    const u = all(".unk", el), few = x && s.rec.z - s.rec.k < 624;
    u[0].style.width = (x ? s.rec.k / HOURS * 100 : 0) + "%"; u[1].style.width = (x ? (HOURS - s.rec.z) / HOURS * 100 : 0) + "%";
    $(".few", el).textContent = few ? `${Math.round((s.rec.z - s.rec.k) / 24)}일 치만` : "";
    const g = $(".gr", el), h = $(".h", el);
    g.hidden = h.hidden = !x;
    if (!x) return;
    g.href = x.gr; g.textContent = `${Math.round(x.n / s.cat.total * 100)}%`; g.setAttribute("aria-label", `${x.name}, AI 답 ${s.cat.total}개 중 ${x.n}개. GenRank.com에서 보기`);
    h.href = x.page; $("b", h).textContent = s.sum[HOURS];
    $(".part", el).setAttribute("aria-label", `${x.name} 지난 30일 고장 글 ${s.sum[HOURS]}시간`);
  };
  // 지난번에 들었을 때와 무엇이 달라졌나: 이 휴대폰에만 남긴다
  let before = "";
  const seen = () => {
    if (B.fixed || work) return;
    try {
      const was = JSON.parse(localStorage.getItem("gojang-seen") || "null"), me = { d: D.start, n: union(), w: seats.map(s => s.x ? s.x.id : "no").join("+") };
      if (was && was.d < me.d && was.w === me.w && was.n !== me.n) {
        const d = new Date(was.d + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + 30);
        before = ` 지난번(${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일)에 들었을 때보다 ${Math.abs(me.n - was.n)}시간 ${me.n > was.n ? "늘었어요" : "줄었어요"}.`;
      }
      if (!was || was.d !== me.d || was.w !== me.w) addEventListener("pagehide", () => { try { localStorage.setItem("gojang-seen", JSON.stringify({ d: D.start, n: union(), w: seats.map(s => s.x ? s.x.id : "no").join("+") })); } catch { /* 저장이 막힌 브라우저 */ } }, { once: true });
    } catch { /* 저장이 막힌 브라우저 */ }
  };
  const COUNT = ["", "하나", "둘", "셋", "넷", "다섯", "여섯", "일곱", "여덟", "아홉", "열"];
  const rest = () => {                                            // 연주하지 않을 때의 한마디
    const n = union(), top = seats.filter(s => s.x).sort((a, b) => b.sum[HOURS] - a.sum[HOURS])[0], k = seats.filter(s => s.x).length;
    if (!k) return "이름을 눌러 내가 쓰는 것을 앉혀 주세요.";
    const span = work ? `평일 9시~18시 ${WORK}시간 가운데` : "30일 720시간 가운데";
    if (D.one) return top.sum[HOURS] ? `${span} <b>${n}시간</b>은 노래가 망가져요.` : "30일 동안 한 번도 안 망가져요.";
    return n ? `${span} <b>${n}시간</b>은 노래가 망가져요. 가장 오래 망가뜨린 건 ${esc(top.ins)}, <a href="${esc(top.x.page)}">${esc(top.x.name)} ${top.sum[HOURS]}시간</a>.${before}` : `${work ? "평일 낮에는" : "30일 내내"} 한 번도 안 망가져요.`;
  };

  const oops = $("#oops"), note = t => { oops.textContent = t; oops.hidden = !t; };

  // ---- 소리 ----
  let ctx, live = null, turn = 0;
  const got = {};
  const fetchOne = async i => got[i] ??= await fetch(`${B.base}${i}.mp3?${B.v}`).then(r => { if (!r.ok) throw r.status; return r.arrayBuffer(); }).then(b => new Promise((ok, no) => ctx.decodeAudioData(b, ok, no)));
  const make = (sec, f) => { const sr = ctx.sampleRate, n = sr * sec | 0, b = ctx.createBuffer(1, n, sr), x = b.getChannelData(0); f(x, n, sr); return b; };
  const pop = () => make(.09, (x, n, sr) => { for (let i = 0; i < n; i++) { const t = i / sr; x[i] = Math.sin(2 * Math.PI * (70 * t + 90 * (1 - Math.exp(-t * 60)) / 60)) * Math.exp(-t * 45) + (Math.random() * 2 - 1) * .5 * Math.exp(-t * 700); } });      // 선이 뽑히는 소리
  const crackle = () => make(1.5, (x, n, sr) => {                  // 지지직: 붙었다 떨어졌다 하는 선
    let on = 0, hp = 0, last = 0, lp = 0;
    for (let i = 0; i < n; i++) {
      if (i % (sr / 450 | 0) === 0) on = Math.random() < .4 ? .3 + Math.random() * .7 : 0;
      const raw = on * (Math.sign(Math.sin(2 * Math.PI * 100 * i / sr)) * .5 + Math.random() * 2 - 1); hp = .86 * (hp + raw - last); last = raw; lp += .42 * (hp - lp); x[i] = lp * .8;
    }
  });
  // 고장 난 시간에는 노래가 망가진다. 그 악기는 마지막 소리 한 조각만 되풀이하고(렉), 나머지는 먹먹해진다. 반나절이 넘으면 노래가 늘어지다 멈춘다
  const HURT = .14, STOP = .48, GRAIN = .085;                      // 한 시간은 24분의 1초라 귀에 안 걸려서, 짧은 고장도 HURT초는 들리게 한다
  const wide = (l, gap = .03) => { const o = []; for (const [a, b] of l.sort((x, y) => x[0] - y[0])) { const p = o.at(-1); p && a <= p[1] + gap ? p[1] = Math.max(p[1], b) : o.push([a, b]); } return o; };
  const ears = s => s.out.map(([a, b]) => [a / RATE, Math.max(b / RATE, a / RATE + HURT)]);        // 귀에 들리는 고장 [시작 초, 끝 초]
  const env = {};
  const grain = (file, t) => {                                     // [t초 바로 앞에서 가장 또렷한 소리가 난 곳, 되풀이해도 평소만큼만 크게 할 배수]
    const x = got[file].getChannelData(0), w = got[file].sampleRate / 100 | 0, k = GRAIN * 100 | 0;
    const e = env[file] ??= Float32Array.from({ length: x.length / w | 0 }, (_, i) => { let v = 0; for (let j = i * w; j < (i + 1) * w; j += 4) v += x[j] * x[j]; return v; });
    let at = Math.max(0, Math.floor(t * 100) - 70), top = -1;
    for (let i = at; i < t * 100 && i + k < e.length; i++) { let v = 0; for (let j = 0; j < k; j++) v += e[i + j]; if (v > top * 1.05) { top = v; at = i; } }
    return [at / 100, Math.min(1, 1.35 * Math.sqrt(e.reduce((a, b) => a + b, 0) / e.length / (top / k + 1e-9)))];
  };
  // from초부터 to초까지만 들려줄 수도 있다. T는 노래의 0초에 해당하는 때
  const play = (files, from = 0, to = LEN) => {
    const T = ctx.currentTime + .12 - from, cut = l => l.filter(([a, b]) => b > from + .02 && a < to).map(([a, b]) => [Math.max(a, from), Math.min(b, to)]), nodes = [], out = ctx.createGain(), roof = ctx.createDynamicsCompressor();
    out.gain.value = D.one ? .75 : 1.3; roof.threshold.value = -6; roof.knee.value = 6; roof.ratio.value = 12; roof.attack.value = .002; roof.release.value = .1; out.connect(roof); roof.connect(ctx.destination);
    // 멀쩡한 악기들이 모이는 길: 테이프 흔들림 → 먹먹함 → 줄이기
    const bus = ctx.createGain(), tape = ctx.createDelay(.05), sway = ctx.createOscillator(), depth = ctx.createGain(), mud = ctx.createBiquadFilter(), duck = ctx.createGain(), OPEN = Math.min(20000, ctx.sampleRate / 2 - 100);
    tape.delayTime.value = .012; sway.frequency.value = 3.1; depth.gain.value = 0; mud.type = "lowpass"; mud.frequency.value = OPEN; mud.Q.value = .7;
    sway.connect(depth); depth.connect(tape.delayTime); sway.start(T + from); nodes.push(sway); bus.connect(tape); tape.connect(mud); mud.connect(duck); duck.connect(out);
    const size = s => s ? .42 + .62 * share(s) : 1;                // AI 답에 많이 나온 곳일수록 크게
    const hits = new Map(files.map(([, s]) => [s, s ? cut(wide(ears(s))) : []]));
    const hurt = wide([...hits.values()].flat().map(i => [...i]));
    // 소리 한 조각: 언제, 어디서부터, 얼마나, 빠르기(처음 → 끝), 크기(처음 → 끝)
    const bit = (buf, at, from, len, r0, r1, g0, g1, loop, to = out) => {
      const src = ctx.createBufferSource(), g = ctx.createGain(); src.buffer = buf; src.playbackRate.setValueAtTime(r0, at); src.playbackRate.linearRampToValueAtTime(r1, at + len);
      if (loop) { src.loop = true; src.loopStart = from; src.loopEnd = from + loop; }
      g.gain.setValueAtTime(0, at); g.gain.linearRampToValueAtTime(g0, at + .004); g.gain.linearRampToValueAtTime(g1, at + len - .008); g.gain.linearRampToValueAtTime(0, at + len);
      src.connect(g); g.connect(to); src.start(at, from); src.stop(at + len + .01); nodes.push(src);
    };
    files.forEach(([file, s]) => {
      const src = ctx.createBufferSource(), g = ctx.createGain(), vol = ctx.createGain(), low = .16; let pan = null;
      vol.gain.value = size(s); src.buffer = got[file]; src.connect(g); g.connect(vol);
      if (ctx.createStereoPanner && s) { pan = ctx.createStereoPanner(); pan.pan.value = PAN[s.n]; vol.connect(pan); }
      (pan || vol).connect(bus);
      g.gain.setValueAtTime(s && (from * RATE < s.rec.k || from * RATE >= s.rec.z) ? low : 1, 0);
      if (s) {
        if (s.rec.k / RATE > from) { g.gain.setValueAtTime(low, T + s.rec.k / RATE); g.gain.linearRampToValueAtTime(1, T + s.rec.k / RATE + .03); }
        if (s.rec.z < HOURS && s.rec.z / RATE > from) { g.gain.setValueAtTime(1, T + s.rec.z / RATE); g.gain.linearRampToValueAtTime(low, T + s.rec.z / RATE + .03); }
        hits.get(s).forEach(([a, b]) => {
          const at = T + a, back = T + b, len = b - a, [last, fair] = grain(file, a), v = size(s) * fair;
          g.gain.setValueAtTime(1, at); g.gain.linearRampToValueAtTime(0, at + .005); g.gain.setValueAtTime(0, Math.max(at + .006, back - .004)); g.gain.linearRampToValueAtTime(1, back + .006);
          const first = Math.min(len, .42);
          bit(got[file], at, last, first, 1, len > first ? .86 : .95, v, v * .9, GRAIN);                                   // 드드드득
          if (len - first > .06) bit(got[file], at + first, last, len - first, .8, .5, v * .6, v * .1, GRAIN * 1.7);      // 점점 느리고 낮게
          bit(got.crackle ??= crackle(), at, Math.random() * .4, Math.min(len, .3), 1, 1, .15, .06, 0);
          if (len > .4) bit(got.crackle, at + .3, Math.random() * .4, Math.min(len - .3, 1), 1, 1, .045, .015, 0);
          if (len >= .24) bit(got.pop ??= pop(), at, 0, .09, 1, 1, .42, .42, 0);
        });
      }
      hurt.forEach(([a, b]) => {                                    // 노래가 늘어지다 멈추고, 다시 돌기 시작한다
        if (b - a < STOP || s && hits.get(s).some(([x, y]) => x <= a + .02 && a < y)) return;
        const v = size(s) * (s && (a * RATE < s.rec.k || a * RATE > s.rec.z) ? low : 1), up = .2;
        bit(got[file], T + a, a, .42, 1, .12, v * .85, v * .35, 0);
        if (!(s && hits.get(s).some(([x, y]) => x < b - .02 && b - .02 < y))) bit(got[file], T + b - up, b - up * .62, up, .24, 1, v * .3, v, 0);
      });
      src.start(T + from, from); nodes.push(src);
    });
    if (to < LEN) { out.gain.setValueAtTime(out.gain.value, T + to - .3); out.gain.linearRampToValueAtTime(0, T + to); }
    hurt.forEach(([a, b]) => {
      const at = T + a, back = T + b, stop = b - a >= STOP;
      mud.frequency.setValueAtTime(OPEN, at); mud.frequency.exponentialRampToValueAtTime(420, at + .025); mud.frequency.setValueAtTime(420, back - .004); mud.frequency.exponentialRampToValueAtTime(OPEN, back + .1);
      duck.gain.setValueAtTime(1, at); duck.gain.linearRampToValueAtTime(stop ? 0 : .5, at + .012); duck.gain.setValueAtTime(stop ? 0 : .5, back - .006); duck.gain.linearRampToValueAtTime(1, back + .004);
      depth.gain.setValueAtTime(0, at); depth.gain.linearRampToValueAtTime(.0035, at + .03); depth.gain.setValueAtTime(.0035, back - .004); depth.gain.linearRampToValueAtTime(0, back + .05);
    });
    return { T, stop: () => { nodes.forEach(n => { try { n.stop(); } catch { /* 이미 끝남 */ } }); out.disconnect(); } };
  };

  // ---- 그림: t초일 때의 모습 ----
  let told = "", hold = 0, shown = "", hurts = null, part = null;      // part: 한 대목만 다시 들려줄 때 { from, to, tell, say }
  const draw = (t, hush) => {
    const h = Math.min(HOURS - 1, Math.max(0, Math.floor(t * RATE)));
    box.style.setProperty("--p", Math.min(1, Math.max(0, t / LEN)));
    hurts ??= wide(seats.filter(s => s.x).flatMap(s => ears(s)));
    box.classList.toggle("hurt", hurts.some(([a, b]) => a <= t && t < b));      // 하나가 망가지면 나머지 줄도 흐려진다
    let fresh = "";
    for (const s of seats) {
      if (!s.x) continue;
      const off = !!s.on[h];
      if (off !== s.off) { s.off = off; s.el.classList.toggle("off", off); if (!off) $(".ic svg", s.el).style.animationDelay = `-${(t % .5).toFixed(3)}s`; }
      if (!hush) $(".h b", s.el).textContent = s.sum[h + 1];      // 소리 없이 훑을 때는 다 센 숫자를 그대로 둔다
      if (off) { const i = s.rec.h.filter(i => i[0] <= h && h < i[1]).sort((a, b) => b[1] - b[0] - (a[1] - a[0]))[0]; if (i && i[1] - i[0] >= 3 && (!fresh || i[1] - i[0] > fresh.long)) fresh = { long: i[1] - i[0], say: s.x.st > 2 && !D.one ? `AI가 ‘안정적’이라던 ${esc(s.x.name)} ${esc(s.ins)}${jo(s.ins, "이", "가")} 렉 걸렸어요.` : `${esc(s.x.name)} ${esc(s.ins)}${jo(s.ins, "이", "가")} 렉 걸렸어요. ‘${esc(i[2])}’ 고장` }; }
    }
    if (hush) return;
    if (fresh && fresh.say !== told || t >= hold) { if (fresh) { told = fresh.say; hold = t + 1.1; } else told = part ? part.tell : D.one ? (h < seats[0].rec.k || h >= seats[0].rec.z ? "기록을 못 읽은 날이라 작게 연주해요." : "휘파람이 잘 나오고 있어요.") : t < 2.5 ? "소리를 켜고 들어 보세요." : "모두 연주하고 있어요."; }
    const line = `<b class="date">${dayOf(h)}</b> ${told}`;
    if (line !== shown) now.innerHTML = shown = line;
  };
  box.at = t => { box.classList.add("live"); draw(t); };          // 시연 영상을 찍을 때 쓴다

  const end = done => {
    turn++; live?.stop(); live = null;
    what.remove();
    box.classList.remove("live", "peek", "hurt"); box.style.removeProperty("--p"); now.setAttribute("aria-live", "polite");
    seats.forEach(s => { s.off = false; s.el.classList.remove("off"); if (s.x) $(".h b", s.el).textContent = s.sum[HOURS]; });
    btn.textContent = done && !part ? "다시 듣기" : B.label; btn.classList.remove("busy");
    now.innerHTML = part ? part.say : rest(); part = null;
  };
  const start = async piece => {
    if (live || btn.classList.contains("busy")) return end(false);
    part = piece; const from = part ? part.from : 0, to = part ? part.to : LEN;
    const me = ++turn, files = D.one ? [[0, null], [1, seats[0]]] : seats.filter(s => s.x).map(s => [s.n + 1, s]);
    if (!files.length) return;
    what.remove();
    box.classList.remove("live", "peek"); btn.classList.add("busy"); btn.textContent = "악기 부르는 중"; told = shown = ""; hold = 0; now.setAttribute("aria-live", "off");      // 연주하는 동안 화면 읽기 프로그램이 날짜를 줄줄이 읽지 않게
    const slow = setTimeout(() => { if (me === turn) note("연결이 느려서 악기를 아직 부르고 있어요. 다시 누르면 그만둬요."); }, 3500);
    let sound = null;
    note("");
    try {
      if (navigator.audioSession) navigator.audioSession.type = "playback";
      ctx ??= new (window.AudioContext || window.webkitAudioContext)();
      ctx.resume();
      let n = 0;
      if (location.search.includes("state=nosound")) throw 0;
      await Promise.all(files.map(([f]) => fetchOne(f).then(() => { if (me === turn && !live) btn.textContent = `악기 부르는 중 ${++n}/${files.length}`; })));
      if (me === turn) { sound = play(files, from, to); note(ctx.state === "suspended" ? "소리가 안 들리면 화면을 한 번 더 눌러 주세요." : ""); }
    } catch { note("악기 소리를 못 받아서 그림만 보여 드려요. 인터넷을 확인하고 다시 눌러 주세요."); }
    clearTimeout(slow);
    if (me !== turn) return;
    const T0 = performance.now() + 120 - from * 1000, clock = () => sound ? ctx.currentTime - sound.T : (performance.now() - T0) / 1000;
    live = sound || { stop() { } };
    btn.classList.remove("busy"); btn.textContent = "멈추기"; box.classList.add("live");
    const top = box.querySelector(".score").getBoundingClientRect();
    if (top.bottom > innerHeight && innerWidth < 1000) btn.scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" });
    const step = () => {
      if (me !== turn) return;
      const t = clock();
      if (t >= to) return end(true);
      draw(Math.max(from, t));
      requestAnimationFrame(step);
    };
    step();
  };
  btn.onclick = () => start(null);
  // 처음 열면 소리 없이 한 번 훑어서, 무엇이 망가지는지 먼저 보인다
  const peek = () => {
    try { if (sessionStorage.getItem("peek")) return; sessionStorage.setItem("peek", 1); } catch { /* 저장이 막힌 브라우저 */ }
    if (calm || B.fixed || document.hidden) return;
    const me = ++turn, t0 = performance.now(); box.classList.add("live", "peek");
    const step = () => {
      if (me !== turn) return;
      const t = (performance.now() - t0) / 2800 * LEN;
      if (t >= LEN) return end(false);
      draw(t, true); requestAnimationFrame(step);
    };
    step();
  };

  // ---- 빨간 칸 누르기: 무슨 일이었는지 ----
  const what = document.createElement("p"); what.className = "what"; what.setAttribute("role", "status");
  seats.forEach(s => $(".part", s.el).onclick = e => {
    if (live || !s.x) return;
    const r = e.currentTarget.getBoundingClientRect(), h = (e.clientX - r.left) / r.width * HOURS, gap = i => Math.max(i[0] - h, h - i[1], 0);
    const i = [...s.rec.h].sort((a, b) => gap(a) - gap(b) || (b[1] - b[0]) - (a[1] - a[0]))[0];
    what.innerHTML = !i || gap(i) > 14 ? (h < s.rec.k || h > s.rec.z ? `${dayOf(Math.min(HOURS - 1, Math.max(0, h)))}은 기록을 못 읽어서 몰라요.` : `${dayOf(Math.min(HOURS - 1, Math.max(0, h)))}에는 걸려 있던 고장 글이 없어요.`)
      : `<b>${i[1] - i[0]}시간</b> ${esc(i[5])}, ‘${esc(i[2])}’ 고장. ` + (i[4] ? `<a href="${esc(i[4])}" rel="noopener" lang="en">${esc(i[3])}</a>` : esc(i[3]));
    s.el.append(what);
  });

  // ---- 지금도 다 연주하고 있는지: 상태 페이지에 바로 묻는다 ----
  const ask = $("#ask"), still = $("#still"), NUM = ["", "한", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉", "열"], ASK = ask && ask.textContent;
  const edge = $(".axis span:last-child"), today = edge?.textContent;       // 악보의 오른쪽 끝
  let asked = 0;
  const hush = () => { if (!ask) return; asked++; edge.textContent = today; edge.classList.remove("on"); seats.forEach(s => s.el.classList.remove("ok", "bad", "na")); still.hidden = true; ask.disabled = false; ask.textContent = ASK; };
  if (ask) ask.onclick = async () => {
    hush();
    const me = asked, who = seats.filter(s => s.x); let n = 0;
    if (!who.length) return;
    ask.disabled = true; ask.textContent = `상태 페이지 ${who.length}곳에 묻는 중`;
    const got = await Promise.all(who.map(async s => {
      let a = null;
      try { a = await askNow(s.rec); } catch { /* 못 물어본 곳은 직접 열어 보게 한다 */ }
      if (me === asked) { s.el.classList.add(!a ? "na" : a.state === "none" ? "ok" : "bad"); ask.textContent = `상태 페이지 ${who.length}곳에 묻는 중 ${++n}`; }
      return [s, a];
    }));
    if (me !== asked) return;
    const link = s => `<a href="${esc(s.rec.url)}" rel="noopener">${esc(s.x.name)}</a>`, bad = got.filter(([, a]) => a && a.state !== "none"), na = got.filter(([, a]) => !a), ok = who.length - bad.length - na.length, last = l => l.at(-1)[0].x.name;
    if (na.length === who.length) { hush(); still.className = "still"; still.hidden = false; still.textContent = "지금은 한 곳에도 못 물어봤어요. 인터넷을 확인하고 다시 눌러 주세요."; return; }
    edge.textContent = "지금"; edge.classList.add("on");
    still.className = "still " + (bad.length ? "bad" : ok ? "ok" : ""); still.hidden = false;
    still.innerHTML = `${askedAt()}에 물었어요. ` + bad.map(([s, a]) => `<b>${link(s)} 상태 페이지에 ‘${a.word}’${jo(a.word, "이라고", "라고")} 떠 있어요.</b> `).join("")
      + (ok ? ok === who.length ? `${NUM[ok]} 곳 모두 지금은 정상이라고 해요.` : `${bad.length ? "나머지 " : ""}${NUM[ok]} 곳은 지금 정상이라고 해요.` : "") + (na.length ? ` ${na.map(([s]) => link(s)).join(", ")}${jo(last(na), "은", "는")} 직접 열어 봐야 해요.` : "");
    ask.disabled = false; ask.textContent = "다시 물어보기";
  };

  // ---- 자리 바꾸기, 보내기 ----
  const KEY = "gojang-band", first = seats.map(s => s.pick);
  const ids = () => seats.map(s => s.x ? s.x.id : "no").join("+");
  const keep = () => { if (B.fixed) return; const same = seats.every((s, i) => s.pick === first[i]); history.replaceState(null, "", same ? location.pathname + location.search : "#" + ids()); try { same ? localStorage.removeItem(KEY) : localStorage.setItem(KEY, ids()); } catch { /* 저장이 막힌 브라우저 */ } };
  const set = picks => { end(false); hush(); hurts = null; picks.forEach((p, i) => { seats[i].pick = p; sit(seats[i]); show(seats[i]); }); now.innerHTML = rest(); keep(); calmBest(); };
  const sum = picks => { const on = new Uint8Array(HOURS); picks.forEach((p, i) => { const x = seats[i].items[p]; if (x) cells(D.recs[x.r]).forEach((v, h) => { on[h] |= v; }); }); return on.reduce((n, v) => n + v, 0); };
  const best = () => seats.map(s => s.items.map((x, i) => [i, D.recs[x.r]]).filter(([, r]) => r.z - r.k >= 624).map(([i, r]) => [i, cells(r).reduce((n, v) => n + v, 0)]).sort((a, b) => a[1] - b[1] || a[0] - b[0])[0]?.[0] ?? s.pick);
  const ro = w => { const k = w.charCodeAt(w.length - 1) - 0xAC00; return k >= 0 && k < 11172 && ![0, 8].includes(k % 28) ? "으로" : "로"; };
  // 바꾼 뒤에는 가장 심하게 망가지던 닷새를 바로 다시 들려준다. 아직 한 번도 안 들은 사람에게는 말없이 소리를 내지 않는다
  const PIECE = 5.2;
  const worst = on => {
    const w = PIECE * RATE | 0, acc = [0]; on.forEach((v, h) => acc.push(acc[h] + v));
    let at = 0; for (let h = 1; h + w <= HOURS; h++) if (acc[h + w] - acc[h] > acc[at + w] - acc[at]) at = h;
    while (at < HOURS - 1 && !on[at]) at++;
    return Math.max(0, Math.min(LEN - PIECE, at / RATE - .75));
  };
  const again = (from, tell, say) => {
    if (ctx && ctx.state === "running") return start({ from, to: from + PIECE, tell, say });
    now.innerHTML = say; btn.scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" });
  };
  // 한 자리만 바꿔서 가장 많이 줄이는 길
  const one = $("#one");
  const swap = () => {
    if (!one) return;
    const n = union(), picks = seats.map(s => s.pick); let b = null;
    seats.forEach((s, i) => s.x && s.items.forEach((x, p) => { const r = D.recs[x.r]; if (p === s.pick || r.z - r.k < 624) return; const m = sum(picks.map((o, j) => j === i ? p : o)); if (!b || m < b.m) b = { i, p, m }; }));
    one.hidden = !b || n - b.m < 3;
    if (one.hidden) return;
    const s = seats[b.i], to = s.items[b.p];
    one.innerHTML = `${esc(s.x.name)}만 ${esc(to.name)}${ro(to.name)} 바꾸면 <i>${n}→${b.m}시간</i>`;
    one.onclick = () => {
      const from = worst(s.on), was = s.x.name; set(picks.map((o, j) => j === b.i ? b.p : o));
      const say = `${esc(s.ins)} 자리에 ${esc(to.name)}${jo(to.name, "을", "를")} 앉혔어요. ${n}시간에서 <b>${b.m}시간</b>으로 줄었어요.${!s.sum[HOURS] && !work && s.rec.w ? ` ${esc(to.name)}${jo(to.name, "이", "가")} 마지막으로 고장 글을 올린 날은 ${esc(s.rec.w.replace(`${D.start.slice(0, 4)}년 `, ""))}이에요.` : ""}${to.pr ? ` <a href="${esc(to.pr)}" rel="noopener">${esc(to.name)} 요금 보기</a>` : ""}`;
      again(from, `${esc(was)}${jo(was, "이", "가")} 멈추던 날이에요. 이제 ${esc(to.name)}${jo(to.name, "이에요", "예요")}.`, say);
    };
  };
  const calmBest = () => { swap(); if (!least) return; const b = best(), same = seats.every((s, i) => s.pick === b[i]); const n = union(), m = sum(same ? first : b); least.innerHTML = `${same ? "처음대로" : "다 바꾸면"} <i>${n === m ? n : `${n}→${m}`}시간</i>`; least.dataset.to = same ? "first" : "best"; };
  seats.forEach(s => { sit(s); const sel = $("select", s.el); if (sel) sel.onchange = () => set(seats.map(o => o === s ? +sel.value : o.pick)); });
  if (least) least.onclick = () => {
    const was = union(), on = new Uint8Array(HOURS); seats.forEach(s => s.on.forEach((v, h) => { on[h] |= v; }));
    const from = worst(on); set(least.dataset.to === "first" ? first : best());
    const n = union(), say = `${was}시간에서 <b>${n}시간</b>으로 ${n < was ? "줄었어요." : "돌아왔어요."}`;
    n < was ? again(from, "가장 심하게 망가지던 날이에요.", say) : (now.innerHTML = say, btn.scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" }));
  };
  const wb = $("#work");
  if (wb) wb.onclick = () => { work = !work; wb.setAttribute("aria-pressed", work); set(seats.map(s => s.pick)); btn.scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" }); };
  if (send) send.onclick = async () => {
    const url = location.origin + location.pathname + "#" + ids(), text = `내가 쓰는 서비스로 만든 밴드예요. 30일 720시간 가운데 ${union()}시간은 노래가 망가져요.`;
    try { if (navigator.share && innerWidth < 1000) return await navigator.share({ title: "그거, 고장 안 나요?", text, url }); await navigator.clipboard.writeText(`${text} ${url}`); send.textContent = "복사했어요. 붙여 넣어 보내세요"; } catch (x) { if (x?.name !== "AbortError") send.textContent = "주소창의 주소를 복사하세요"; }
  };
  // 지금 앉은 그대로 악보 한 장(1080x1350)을 그린다
  const pic = $("#pic");
  if (pic) pic.onclick = async () => {
    await Promise.all([document.fonts.load("800 60px G"), document.fonts.load("500 30px G")]).catch(() => { });
    const c = document.createElement("canvas"), g = c.getContext("2d"), who = seats.filter(s => s.x), INK = "#14171a", RED = "#d92b1a", SUB = "#525b64";
    c.width = 1080; c.height = 1350;
    const put = (t, x, y, size, color, bold, align = "left") => { g.font = `${bold ? 800 : 500} ${size}px G, sans-serif`; g.fillStyle = color; g.textAlign = align; g.fillText(t, x, y); };
    g.fillStyle = "#fff"; g.fillRect(0, 0, 1080, 1350);
    put(work ? `평일 9시~18시 ${WORK}시간 가운데` : "30일 720시간 가운데", 64, 116, 40, SUB);
    put(`${union()}시간은 노래가 망가져요`, 64, 196, 72, INK, true);
    const top = 262, step = 900 / Math.max(6, who.length), tall = step * .47;
    who.forEach((s, i) => {
      const y = top + i * step + step * .36;
      put(s.x.name, 64, y - 12, 32, INK, true); put(s.ins, 64 + g.measureText(s.x.name).width + 16, y - 12, 26, SUB); put(`${s.sum[HOURS]}시간`, 1016, y - 12, 34, RED, true, "right");
      g.fillStyle = "#f3f5f6"; g.fillRect(64, y, 952, tall);
      g.save(); g.translate(64, y); g.scale(952 / 720, tall / 40);
      g.strokeStyle = INK; g.lineWidth = 1.8 + 2.4 * share(s); g.stroke(new Path2D(document.querySelector("#n" + s.n).getAttribute("d")));
      g.fillStyle = RED; s.out.forEach(([a, b]) => g.fillRect(a, 0, Math.max(2, b - a), 40));
      g.fillStyle = "rgba(255,255,255,.74)"; g.fillRect(0, 0, s.rec.k, 40); g.fillRect(s.rec.z, 0, HOURS - s.rec.z, 40);
      g.restore();
    });
    put(`${dayOf(0)}~${dayOf(HOURS - 1)}. 검은 줄은 노래, 빨간 칸은 고장 나서 노래가 망가진 시간`, 64, 1222, 27, SUB);
    put("그거, 고장 안 나요?", 64, 1280, 38, INK, true); put(location.host + location.pathname.replace(/\/$/, ""), 64, 1318, 25, SUB); put("추천: GenRank.com, 고장: 각 회사 상태 페이지", 1016, 1318, 23, SUB, false, "right");
    const blob = await new Promise(ok => c.toBlob(ok, "image/png")), file = new File([blob], "gojang-band.png", { type: "image/png" });
    try { if (innerWidth < 1000 && navigator.canShare?.({ files: [file] })) return await navigator.share({ files: [file] }); } catch (x) { if (x?.name === "AbortError") return; }
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = file.name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 9000);
    pic.textContent = "저장했어요";
  };
  const read = () => {
    let v = decodeURIComponent(location.hash.slice(1));
    if (!v.includes("+")) try { v = localStorage.getItem(KEY) || ""; } catch { v = ""; }
    const a = v.split("+");
    return a.length === seats.length ? seats.map((s, i) => a[i] === "no" ? -1 : Math.max(0, s.items.findIndex(x => x.id === a[i]))) : null;
  };
  const mine = B.fixed ? null : read();
  if (mine) set(mine); else calmBest();
  seen(); now.innerHTML = rest(); before = "";
  peek();
  if (!B.fixed) addEventListener("hashchange", () => { const m = read(); if (m && location.hash.slice(1) !== ids()) set(m); });
})();
