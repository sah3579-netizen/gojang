// 소리: 악기 열 개가 하나씩 맡아 연주하는 30초 노래. 고장 난 시간에는 그 악기가 렉 걸리고 노래가 망가진다.
// 자리(seat)는 { n: 악기 번호, out: 고장 [시작 칸, 끝 칸], k와 z: 기록을 아는 첫 칸과 끝 칸, loud: AI 답에 나온 비율 }. rate는 1초에 지나가는 칸 수.
window.Song = ({ base, v, rate: RATE, one }) => {
  const LEN = 30, PAN = [0, -.25, .45, -.5, .35, .2, -.2, .5, 0, 0];
  let ctx;
  const got = {};
  const fetchOne = async i => got[i] ??= await fetch(`${base}${i}.mp3?${v}`).then(r => { if (!r.ok) throw r.status; return r.arrayBuffer(); }).then(b => new Promise((ok, no) => ctx.decodeAudioData(b, ok, no)));
  const make = (sec, f) => { const sr = ctx.sampleRate, n = sr * sec | 0, b = ctx.createBuffer(1, n, sr), x = b.getChannelData(0); f(x, n, sr); return b; };
  const pop = () => make(.09, (x, n, sr) => { for (let i = 0; i < n; i++) { const t = i / sr; x[i] = Math.sin(2 * Math.PI * (70 * t + 90 * (1 - Math.exp(-t * 60)) / 60)) * Math.exp(-t * 45) + (Math.random() * 2 - 1) * .5 * Math.exp(-t * 700); } });      // 선이 뽑히는 소리
  const tick = () => make(.03, (x, n, sr) => { for (let i = 0; i < n; i++) { const t = i / sr; x[i] = Math.sin(2 * Math.PI * 2100 * t) * Math.exp(-t * 330); } });      // 기다리는 시계
  const plug = () => make(.16, (x, n, sr) => {                     // 딸깍: 새 악기의 선을 꽂는 소리
    for (let i = 0; i < n; i++) for (const [at, v] of [[0, .55], [.058, 1]]) { const t = i / sr - at; if (t >= 0) x[i] += v * ((Math.random() * 2 - 1) * Math.exp(-t * 620) * .7 + Math.sin(2 * Math.PI * 1900 * t) * Math.exp(-t * 230) * .3 + Math.sin(2 * Math.PI * 230 * t) * Math.exp(-t * 75) * .4); }
  });
  const crackle = () => make(1.5, (x, n, sr) => {                  // 지지직: 붙었다 떨어졌다 하는 선
    let on = 0, hp = 0, last = 0, lp = 0;
    for (let i = 0; i < n; i++) {
      if (i % (sr / 450 | 0) === 0) on = Math.random() < .4 ? .3 + Math.random() * .7 : 0;
      const raw = on * (Math.sign(Math.sin(2 * Math.PI * 100 * i / sr)) * .5 + Math.random() * 2 - 1); hp = .86 * (hp + raw - last); last = raw; lp += .42 * (hp - lp); x[i] = lp * .8;
    }
  });
  // 고장 난 시간에는 노래가 망가진다. 그 악기는 마지막 소리 한 조각만 되풀이하고(렉), 나머지는 먹먹해진다. 반나절이 넘으면 노래가 늘어지다 멈춘다
  const HURT = .14, STOP = .48, GRAIN = .085;                      // 한 시간은 몇십 분의 1초라 귀에 안 걸려서, 짧은 고장도 HURT초는 들리게 한다
  const wide = (l, gap = .03) => { const o = []; for (const [a, b] of l.sort((x, y) => x[0] - y[0])) { const p = o.at(-1); p && a <= p[1] + gap ? p[1] = Math.max(p[1], b) : o.push([a, b]); } return o; };
  const ears = s => s.out.map(([a, b]) => [a / RATE, Math.max(b / RATE, a / RATE + HURT)]);        // 귀에 들리는 고장 [시작 초, 끝 초]
  const env = {};
  const grain = (file, t) => {                                     // [t초 바로 앞에서 가장 또렷한 소리가 난 곳, 되풀이해도 평소만큼만 크게 할 배수]
    const x = got[file].getChannelData(0), w = got[file].sampleRate / 100 | 0, k = GRAIN * 100 | 0;
    const e = env[file] ??= Float32Array.from({ length: x.length / w | 0 }, (_, i) => { let v = 0; for (let j = i * w; j < (i + 1) * w; j += 4) v += x[j] * x[j]; return v; });
    let at = Math.max(0, Math.floor(t * 100) - 70), top = -1;      // 첫머리부터 고장이면 앞 소리가 없어서 첫 음을 쓴다
    for (let i = at, end = Math.max(t * 100, at + 70); i < end && i + k < e.length; i++) { let v = 0; for (let j = 0; j < k; j++) v += e[i + j]; if (v > top * 1.05) { top = v; at = i; } }
    return [at / 100, Math.min(1, 1.35 * Math.sqrt(e.reduce((a, b) => a + b, 0) / e.length / (top / k + 1e-9)))];
  };
  // from초부터 to초까지만 들려줄 수도 있다. T는 노래의 0초에 해당하는 때
  // halt: { s, at } 그 줄의 고장에서 노래가 완전히 멈추고 끝난다
  const play = (files, from = 0, to = LEN, lead = .12, halt = null) => {
    const T = ctx.currentTime + lead - from, cut = l => l.filter(([a, b]) => b > from + .02 && a < to).map(([a, b]) => [Math.max(a, from), Math.min(b, to)]), nodes = [], out = ctx.createGain(), roof = ctx.createDynamicsCompressor();
    out.gain.value = one ? .75 : 1.3; roof.threshold.value = -6; roof.knee.value = 6; roof.ratio.value = 12; roof.attack.value = .002; roof.release.value = .1; out.connect(roof); roof.connect(ctx.destination);
    // 멀쩡한 악기들이 모이는 길: 테이프 흔들림 → 먹먹함 → 줄이기
    const bus = ctx.createGain(), tape = ctx.createDelay(.05), sway = ctx.createOscillator(), depth = ctx.createGain(), mud = ctx.createBiquadFilter(), duck = ctx.createGain(), OPEN = Math.min(20000, ctx.sampleRate / 2 - 100);
    tape.delayTime.value = .012; sway.frequency.value = 3.1; depth.gain.value = 0; mud.type = "lowpass"; mud.frequency.value = OPEN; mud.Q.value = .7;
    sway.connect(depth); depth.connect(tape.delayTime); sway.start(T + from); nodes.push(sway); bus.connect(tape); tape.connect(mud); mud.connect(duck); duck.connect(out);
    const size = s => s ? .42 + .62 * s.loud : 1;                  // AI 답에 많이 나온 곳일수록 크게
    const gone = s => halt && s === halt.s ? ears(s).filter(([a]) => a < halt.at - .01).concat([[halt.at, halt.at + STOP + .03]]) : ears(s);
    const hits = new Map(files.map(([, s]) => [s, s ? cut(wide(gone(s))) : []]));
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
      g.gain.setValueAtTime(s && (from * RATE < s.k || from * RATE >= s.z) ? low : 1, 0);
      if (s) {
        if (s.k / RATE > from) { g.gain.setValueAtTime(low, T + s.k / RATE); g.gain.linearRampToValueAtTime(1, T + s.k / RATE + .03); }
        if (s.z < RATE * LEN && s.z / RATE > from) { g.gain.setValueAtTime(1, T + s.z / RATE); g.gain.linearRampToValueAtTime(low, T + s.z / RATE + .03); }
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
        const v = size(s) * (s && (a * RATE < s.k || a * RATE > s.z) ? low : 1), up = .2;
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
    return { T, stop: () => {
      const n0 = ctx.currentTime; out.gain.cancelScheduledValues(n0); out.gain.setValueAtTime(out.gain.value, n0); out.gain.linearRampToValueAtTime(0, n0 + .012);
      nodes.forEach(n => { try { n.stop(n0 + .02); } catch { /* 이미 끝남 */ } }); setTimeout(() => out.disconnect(), 60);
    } };
  };

  return {
    LEN, STOP, wide, ears,
    get state() { return ctx && ctx.state; },
    // 누른 바로 그때 불러야 브라우저가 소리를 허락한다
    wake() { if (navigator.audioSession) navigator.audioSession.type = "playback"; ctx ??= new (window.AudioContext || window.webkitAudioContext)(); ctx.resume(); return ctx; },
    now: () => ctx.currentTime,
    load: (files, tell) => { let n = 0; return Promise.all(files.map(([f]) => fetchOne(f).then(() => tell?.(++n)))); },
    play,
    // 짧은 소리 하나: 시계(tick), 선 꽂기(plug)
    click(name, loud, at = 0) { if (!ctx) return; const src = ctx.createBufferSource(), g = ctx.createGain(); src.buffer = got[name] ??= { tick, plug }[name](); g.gain.value = loud; src.connect(g); g.connect(ctx.destination); src.start(ctx.currentTime + at); }
  };
};
