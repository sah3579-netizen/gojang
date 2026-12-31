// AI가 준 답을 붙여 넣으면 물건 이름을 찾아 다음 세일 날짜를 붙인다. 글은 이 화면에서만 읽고 어디에도 보내지 않는다
const Paste = {
  // 갤럭시 버즈와 Galaxy Buds를 같은 말로
  same: Object.entries({ samsung: "삼성", galaxy: "갤럭시", buds: "버즈", watch: "워치", tab: "탭", fold: "폴드", flip: "플립", apple: "애플", iphone: "아이폰", ipad: "아이패드", macbook: "맥북", airpods: "에어팟", sony: "소니", oled: "올레드", hisense: "하이센스", xiaomi: "샤오미", google: "구글", pixel: "픽셀", bespoke: "비스포크", roborock: "로보락", dyson: "다이슨", detect: "디텍트", nike: "나이키", adidas: "아디다스", asics: "아식스", spao: "스파오", ultra: "울트라", plus: "플러스", max: "맥스", mini: "미니", lite: "라이트", pro: "프로", air: "에어", jet: "제트", samba: "삼바", lg: "엘지" }),
  // 낱말째로만 바꿀 것. "gen"을 아무 데서나 바꾸면 다른 낱말이 깨진다
  also: new Map(Object.entries({ the: "더", frame: "프레임", bose: "보스", quietcomfort: "콰이어트컴포트", qc: "콰이어트컴포트", headphones: "헤드폰", sennheiser: "젠하이저", momentum: "모멘텀", anker: "앤커", soundcore: "사운드코어", nebula: "네뷸라", bravia: "브라비아", garmin: "가민", lenovo: "레노버", asus: "에이수스", 아수스: "에이수스", victus: "빅터스", gaming: "게이밍", series: "시리즈", electronics: "전자", monitor: "모니터", band: "밴드", smart: "스마트", active: "액티브", fit: "핏", freestyle: "프리스타일", supersonic: "슈퍼소닉", neural: "뉴럴", airwrap: "에어랩", panasonic: "파나소닉", braun: "브라운", philips: "필립스",
    sidiz: "시디즈", ikea: "이케아", zinus: "지누스", stanley: "스탠리", locknlock: "락앤락", zojirushi: "조지루시", thermos: "써모스", aestura: "에스트라", atobarrier: "아토베리어", cream: "크림", cetaphil: "세타필", nivea: "니베아", vaseline: "바세린", cerave: "세라비", neutrogena: "뉴트로지나", moisturizing: "모이스처라이징", laneige: "라네즈", thorne: "쏜리서치", orijen: "오리젠", acana: "아카나", royal: "로얄", canin: "캐닌", purina: "퓨리나", indoor: "인도어", patagonia: "파타고니아", decathlon: "데카트론", golf: "골프", hoka: "호카", clifton: "클리프톤", novablast: "노바블라스트", adizero: "아디제로", stokke: "스토케", yoyo: "요요", inglesina: "잉글레시나", joolz: "줄즈", bugaboo: "부가부", nuna: "뉴나", cybex: "싸이벡스", 사이벡스: "싸이벡스", helinox: "헬리녹스", coleman: "콜맨" })),
  // 여러 낱말이 한 이름인 것
  pair: [[/(?:갤럭시|galaxy)\s*(?=탭|북|버즈|워치|핏|링|tab|book|buds|watch|fit|ring)/g, "갤럭시 "], [/canada\s*goose|캐나다\s*구스/g, "캐나다구스"], [/national\s*geographic(?:\s*apparel(?:\s*brand)?)?|내셔널\s*지오그래픽/g, "내셔널지오그래픽"], [/arc'?\s*teryx|아크\s*테릭스/g, "아크테릭스"], [/beauty\s*of\s*joseon/g, "조선미녀"], [/new\s*balance/g, "뉴발란스"], [/(?:the\s*)?north\s*face|더\s*노스페이스/g, "노스페이스"], [/hill'?s/g, "힐스"], [/로열\s*캐닌|로얄\s*캐닌/g, "로얄 캐닌"], [/(\d)\s*(?:nd|rd|th)\s*gen\b/g, "$1세대"], [/\bgen\s*(\d)/g, "$1세대"], [/(삼성|samsung|lg|엘지)\s?(?:전자|electronics)/g, "$1"]],
  flat(s) { s = s.toLowerCase(); for (const [a, b] of Paste.pair) s = s.replace(a, b); s = s.replace(/[a-z]+|아수스|사이벡스/g, w => Paste.also.get(w) || w); for (const [a, b] of Paste.same) s = s.split(b).join(a); return s.replace(/[^0-9a-z가-힣]/g, "") },
  // 프로와 그냥 것, 14형과 16형은 다른 물건이다
  kind: w => /^(?:pro|max|plus|ultra|mini|lite|air|fe|se|fold|flip)$|^[a-z]{0,4}\d+[a-z]*$/.test(w),
  // 물건이 아니라 앱이나 기능인 것
  app: new Set(["smartthings", "스마트싱스", "thinq", "엘지thinq", "씽큐", "googlehome", "구글홈"]),
  // 상표 이름이기도 하고 흔한 말이기도 한 것. 글이 그 물건 이야기일 때만 이름으로 본다
  vague: new Set(["캐리어", "다이소", "무인양품", "디스커버리"]),
  // 영어로만 적힌 상표 이름은 한글로 부른다: Cetaphil → 세타필
  call: n => n.w.length === 1 && !/[가-힣]/.test(n.name) && /^[가-힣]+$/.test(n.f) ? n.f : n.name.replace(/\s*\((?:[^)]*브랜드|텀블러|에어컨)\)/, ""),
  // EP2330 같은 제품 번호. 답에는 흔히 빠지고 GenRank.com 이름에만 붙어 있다
  code: w => /^(?=.*\d)(?=.*[a-z])[a-z0-9]{5,}$/.test(w || ""),
  words(s) { s = s.toLowerCase(); for (const [a, b] of Paste.pair) s = s.replace(a, b); return s.split(/[\s·&+/]+/).map(Paste.flat).filter(Boolean) },
  // 물건 이름이 있을 만한 토막: 굵은 글씨, 표의 칸, 줄 앞머리. 뒤에 붙은 설명은 뗀다
  bits(line) {
    const bold = [...line.matchAll(/\*\*(.+?)\*\*/g)].map(m => m[1]), bare = line.replace(/\[([^\]]+)\]\([^)]*\)/g, "$1").replace(/\*\*|__|`/g, "");
    const head = s => s.replace(/^[\s>#*•·▪◦‣|\-–—]+/, "").replace(/^[^0-9a-z가-힣(①-⑳]+/i, "").replace(/^(?:\(?\d{1,2}[.)]|[①-⑳]|\d\s?(?:위|순위|번)\s?[.:)]?)\s*/, "").replace(/^[^0-9a-z가-힣]+/i, "").split(/[:：(\[]|\s[-–—→]\s/)[0];
    // "나이키 / 아디다스", "리바이스, 유니클로"처럼 나란히 적은 이름은 하나씩
    // "갤럭시 사용자: 갤럭시 버즈4 프로", "가성비 추천: QCY T13"은 쌍점 뒤가 이름이다
    // "[1+1] 달바 선크림"의 꺾쇠, "예산을 더 쓸 수 있다면 아이패드"의 앞말도 이름이 아니다
    const each = s => head(s.replace(/^[\s"“'‘]*\[[^\]]*\]\s*/, "").replace(/^[^:：]*(?:사용자|유저|추천|가성비|최고|입문|고급|라면|용|형|대)\s*[:：]\s*(?=\S)/, "")).replace(/^[^\[\]]{1,14}\]\s*/, "").replace(/\].*$/, "").replace(/^.*(?:다면|라면|으면|하면|이면|에서는|로는|용은|편은|선택은)["”]?\s+(?:[➔→👉▶]\s*)?(?=\S)/u, "").split(/,\s|\s[\/|]\s|\s&\s|·|\s및\s|(?<=[가-힣0-9a-z]{2})(?:와|과)\s+|(?<=[0-9a-z])나\s+/i).map(x => x.trim().replace(/[.!?,'"’”]+$/, "").replace(/^([^(]*)\)$/, "$1").replace(/\s(?:등|중(?:에서?|에는)?)(?:\s.*)?$/, "").replace(/(?:의)?\s+(?:주요\s*|핵심\s*)?(?:특징|장점|단점|스펙|사양|요약|총평|비교|추천\s*이유|가격|후기)$/, ""));
    return [[...new Set((/^\s*\|/.test(line) ? bare.split("|") : Paste.talk(line, bare) ? bold : [...bold, bare]).flatMap(each).filter(Boolean))], bare];
  },
  // 목록이나 제목이 아니라 말로 이어진 줄인가. 그런 줄은 앞머리를 이름으로 보지 않고 나온 이름을 차례대로 찾는다
  // "조선미녀 맑은쌀 선크림: 끈적임이 적어요."처럼 이름 뒤에 쌍점을 찍고 설명한 줄은 목록이다
  talk: (line, bare) => /(?:다|요|죠)[.!?~)\]\d]*\s*$/.test(bare) && !/^[^:：.!?]{2,34}[:：]\s/.test(bare) && !/^\s*(?:[-*•·#|]|\(?\d{1,2}[.)]|[①-⑳])/.test(line.replace(/^\s*\*\*/, "")),
  // 이름처럼 짧고, 말로 이어지거나 끝나지 않는 토막인가
  name: s => s.length > 1 && !/^\S+\s(?:휴대폰|스마트폰|기기|생태계)$/.test(s) && !/^(?:여러|대부분|많은|일부|다른|모든)\s|(?:\S+\s+){3,}제품$/.test(s) && s.length < 36 && !/사용자|유저|쓰는|쓰시|쓴다|라면|호환|연동/.test(s) && (/(?:냉장고|냉동고|레고|믹서|블렌더|라면|냉면|비빔면|컵면|소다|판다)$/.test(s) || !/(?:다|요|죠|까|고|며|면|서|지만|는데|니다|거나|인지)[.!?~]*$/.test(s)) && !/(?:디자인|설계|지원|선호|브랜드형|동급|경우|패널|제어|냉각|포함|사용)$|\d\s?(?:만\s?)?원(?:\s|$|으로)|삼성페이|닷컴|공식몰/.test(s) && s.split(/\s+/).filter(w => /[가-힣]{2,}(?:은|는|이|을|를|도|에서|으로|보다)$/.test(w)).length < 2 && s.split(/\s+/).length < 8,
  // 이름 천여 개를 한 번만 잘라 두고, 낱말로 바로 찾게 묶는다
  ready(D) {
    if (Paste.book?.D === D) return Paste.book;
    // "니베아 (NIVEA)", "브람스 (안마의자 브랜드)"는 괄호를 뺀 이름으로도, 괄호 안의 다른 이름으로도 찾는다
    const forms = s => { const m = /^(.*?)\s*\(([^)]+)\)\s*(.*)$/.exec(s); if (!m) return [s]; const a = `${m[1]} ${m[3]}`.trim(), code = /\d/.test(m[2]); return [s, ...(a.length > 1 && (!code || a.split(/\s+/).length > 2) ? [a] : []), ...(!code && !m[3] && !/\s/.test(m[1]) && /^[a-z'’ .-]{4,}$/i.test(m[2]) ? [m[2]] : [])] };
    const thing = new Set(Object.values(D.items).flat().filter(x => !D.brands.some(([, w]) => new RegExp(w, "i").test(x))).map(Paste.flat));      // "아기침대"라고만 적힌 것은 물건을 부른 말이지 제품 이름이 아니다. "애플워치"는 이름이다
    const N = D.names.flatMap(([name, slug, item, no, tie, ai]) => forms(name).map((x, k) => { const w = Paste.words(x), f = w.join(""), t = w.slice(1).join(""); return { name, slug, item, no, tie, sale: D.go?.[tie] || tie, ai, w, f, k, t: w.length > 1 && t.length > 5 ? t : "" } })).filter(n => n.f.length > 1 && !Paste.app.has(n.f) && !thing.has(n.f));
    const by = new Map(), put = (k, n) => by.has(k) ? by.get(k).push(n) : by.set(k, [n]);
    for (const n of N) { for (const x of new Set(n.w)) put(x, n); put("=" + n.f, n); if (n.f.length > 6) put("~" + n.f.slice(-7), n) }
    const items = Object.entries(D.items).map(([k, v]) => [k, v.map(Paste.flat)]);
    const wide = new Map(), kin = k => (D.kin || {})[k] || k; for (const n of N) wide.has(n.f) ? wide.get(n.f).add(kin(n.item)) : wide.set(n.f, new Set([kin(n.item)]));
    return Paste.book = { D, wide, kin, N: N.sort((a, b) => b.f.length - a.f.length || a.no - b.no), by, items, B: D.brands.map(([s, w]) => [s, new RegExp(w, "i")]) };
  },
  find(text, D) {
    text = text.replace(/<\/?[a-z][^<>]{0,80}>/gi, " ");      // 웹에서 긁어 온 글에 남은 꼬리표
    text = text.replace(/https?:\/\/\S+|\(?\b[\w-]+(?:\.[\w-]+)*\.(?:com|co\.kr|kr|net|org|io)\b[^\s)]*\)?/gi, " ");      // 주소에 든 회사 이름은 추천이 아니다
    const { N, by, items, B, kin, wide } = Paste.ready(D), all = Paste.flat(text), out = [], inn_ = (v, f) => v.some(x => x && f.includes(x)), near = new Set(items.filter(([, v]) => inn_(v, all)).map(x => x[0]));
    // 무엇을 물은 답인가: 이름이 가장 많이 나오는 물건. 같은 이름이 여러 물건에 있으면 이쪽으로 보고, 하나를 고를 때도 이쪽에서 고른다
    // "가성비 좋은 SPA 브랜드"처럼 물건 말이 안 나오는 답은, 나온 상표들이 어느 물건의 추천에 함께 드는지로 안다
    const vote = {}; for (const n of N) if (n.w.length === 1 && !n.k && all.includes(n.f)) (vote[n.item] ||= new Map()).set(n.f, 1 / wide.get(n.f).size);      // 삼성전자처럼 여러 물건에 드는 이름은 그만큼 가볍게
    for (const k in vote) if (vote[k].size > 2) near.add(k);
    const sum = {}, about = () => { for (const k in vote) if (vote[k].size > 1) sum[kin(k)] = Math.max(sum[kin(k)] || 0, [...vote[k].values()].reduce((a, b) => a + b) * 2); const W = {}; for (const [k, v] of items) { const [n0, ...n1] = v.map(x => x.length > 1 ? all.split(x).length - 1 : 0), n = n0 + Math.max(0, ...n1) / 2; if (n) W[kin(k)] = Math.max(W[kin(k)] || 0, n + v[0].length / 100) } for (const k in W) sum[k] = (sum[k] || 0) + W[k]; return Object.keys(sum).sort((a, b) => sum[b] - sum[a])[0] }, main = about();
    // 글 전체가 그 물건 이야기인가. 물건 이름이 두 줄 넘게 나오거나, 추천 이름이 아닌 줄(머리말, 설명)에 나온다. "LG 휘센 에어컨" 한 줄이 있다고 그 위의 "LG 그램"까지 에어컨으로 보지 않는다
    const lines = text.split("\n").filter(l => l.trim()).map(l => [Paste.flat(l), Paste.bits(l)[0].some(Paste.name) && !/추천|순위|비교|고르|베스트|top|best/i.test(l)]);
    const topic = new Set(items.filter(([k, v]) => { if (!near.has(k)) return false; const L = lines.filter(([f]) => inn_(v, f)); return L.length > 1 || L.some(x => !x[1]) }).map(x => x[0])), words = new Map(items);
    // 정말 그 물건 이야기인지 확실할 때만 top을 단다. 물건을 하나씩 적은 장보기 목록은 아니다
    const sure = [...topic].some(k => kin(k) === main) || Object.keys(vote).some(k => kin(k) === main && vote[k].size > 2);
    // 젠랭크에 있는 이름과 견준다. 낱말이 모두 들어 있으면 같은 것. 이름이 여러 물건에 있으면(유니클로: 패딩, 내의) 글에 나온 물건을 먼저
    const match = bit => {
      const w = Paste.words(bit), f = w.join(""), C = new Set([...w, "=" + f, "~" + f.slice(-7)].flatMap(k => by.get(k) || [])); let top = null, best = 0;
      for (const n of C) {
        if ((n.w.length === 1 || n.k) && main && !near.has(n.item)) continue;      // 유니클로, 파나소닉처럼 여러 물건에 나오는 이름은 글이 그 물건 이야기일 때만(무엇을 물었는지 모르면 그대로)
        const one = n.w.length === 1, here = inn_(words.get(n.item) || [], f);
        if (one && w.length > 1 && !here && !topic.has(n.item)) continue;
        const inn = n.w.every(x => w.includes(x)) && (one || !w.some(x => !n.w.includes(x) && Paste.kind(x))), out_ = w.length > 1 && (w.length > 2 || w.includes(n.w[0])) && w.every(x => n.w.includes(x)) && !n.w.some((x, i) => !w.includes(x) && Paste.kind(x) && !(w.some(y => /\d/.test(y)) && (Paste.code(x) || Paste.code(n.w[i - 1]))));
        if (out_ && !inn && !near.has(n.item) && w.length < n.w.length * .6 && !/\d/.test(f)) continue;      // "삼성 비스포크 AI"만 보고 식기세척기로 읽지 않는다
        const p = f === n.f ? 4 : inn ? 2 + n.w.length / w.length : out_ ? 2 + w.length / n.w.length : f.length > 6 && n.f.endsWith(f) ? 1 + f.length / n.f.length : 0;
        const q = p && p + (near.has(n.item) ? .5 : 0) + (here ? .3 : 0) + (kin(n.item) === main ? .2 : 0) + (w.some(x => Paste.code(x) && n.w.includes(x)) ? 1 : 0) + (100 - n.no) / 1e4; if (q > best) best = q, top = n;
      }
      return top;
    };
    // 줄글에서 찾을 때: 이 글에 나오는 이름만 추려 긴 것부터. 같은 이름이면 글에 나온 물건의 것을 먼저
    const low = text.toLowerCase(), alone = k => k.length > 5 || !/^[0-9a-z&]+$/.test(k) || new RegExp(`(?:^|[^a-z])${k}(?![a-z])`).test(low);
    const seen = N.filter(n => (all.includes(n.f) && alone(n.f)) || (n.t && all.includes(n.t))).sort((a, b) => b.f.length - a.f.length || (kin(b.item) === main) - (kin(a.item) === main) || near.has(b.item) - near.has(a.item) || a.no - b.no);
    const store = s => (D.stores || []).includes(s);      // "오늘의집에서 3만 원대"의 오늘의집은 사는 곳이지 추천한 물건이 아니다
    const add = (say, sale, hit, li) => { const f = Paste.flat(say); if (f && out.length < 12 && !out.some(o => { const g = Paste.flat(o.say); return g === f || (hit && o.hit === hit) || (!hit && D.shop[o.sale] && D.shop[o.sale] === D.shop[sale] && g.includes(f)) })) out.push({ say, sale, hit, li }) };
    for (const line of text.replace(/([다요][.!])\s+/g, "$1\n").split("\n")) {
      const [L0, bare] = Paste.bits(line); let got = 0;
      // "삼성 비스포크 AI 콤보나 LG 오브제컬렉션"처럼 한 토막에 다른 회사가 또 나오면 거기서 가른다
      const L = L0.flatMap(x => { for (const [s, w] of B) { const i = x.search(w); if (i > 3 && x[i - 1] === " " && !store(s) && B.some(([r, v]) => r !== s && D.shop[r] && D.shop[r] !== D.shop[s] && x.slice(0, i).search(v) === 0)) return [x.slice(0, i).replace(/(?:이?나|와|과|이?랑|하고|및)?\s*$/, ""), x.slice(i)] } return [x] });
      for (const bit of L) if (Paste.name(bit)) {
        let hit = match(bit); const at = B.findIndex(([s, w]) => w.test(bit) && (!store(s) || bit.length < 8)), b = B[at], one = hit && hit.w.length === 1;
        // "쿠쿠는 압도적인 A/S와 안정적인 보온력"은 이름이 아니라 말이다. 그런 줄은 아래에서 회사 이름만 줍는다
        const m = b && b[1].exec(bit); const tail = m && bit.slice(m.index + m[0].length); if (m && (/^\s?(?:제품|브랜드)?(?:은|는|이|가)\s/.test(tail) || /^의\s/.test(tail) && bit.split(/\s+/).length > 3)) continue;
        // 회사 이름으로만 이어졌는데 더 좁은 상표(LG 그램)가 따로 있으면 그 상표로
        if (one && b && b[0] !== hit.tie && D.shop[b[0]] && D.shop[b[0]] === D.shop[hit.tie] && at < B.findIndex(x => x[0] === hit.tie)) hit = null;
        if (hit || b) got++, add(hit && hit.w.length * 2 <= Paste.words(bit).length && !(one && Paste.flat(bit).length < 16) ? Paste.call(hit) : bit, hit ? hit.tie || (b ? b[0] : "") : b[0], hit, 1) }
      if (got) continue;
      // 줄글이면 나온 이름을 차례대로 모두
      let rest = Paste.flat(bare); const M = [];
      for (const n of seen) for (const k of [n.f, n.t]) { const i = (k.length > 2 && !Paste.vague.has(k) && (n.w.length > 1 || !main || near.has(n.item))) || (k.length > 1 && near.has(n.item)) ? rest.indexOf(k) : -1; if (i >= 0 && !(/[0-9a-z]$/.test(k) && /[0-9a-z]/.test(rest[i + k.length] || ""))) { M.push([i, Paste.call(n), n.tie, n]); rest = rest.slice(0, i) + " ".repeat(k.length) + rest.slice(i + k.length); break } }
      for (const [s, w] of B) { const m = !store(s) && w.exec(bare); const tail = m ? bare.slice(m.index + m[0].length) : ""; if (m && !/^\s?(?:스마트폰|폰|기기)?(?:을|를|이랑|과|와|·|\/)?\s?(?:사용|유저|쓰|연동|생태계|호환|아이폰|스마트폰|폰|기기|라면|이라면)/.test(tail) && rest.includes(Paste.flat(m[0])) && ![...M.map(l => l[2]), ...out.map(o => o.sale)].some(x => x === s || (D.shop[x] && D.shop[x] === D.shop[s]))) M.push([Paste.flat(bare.slice(0, m.index)).length, (m[0].trim() + /^(?:[0-9a-z]*\b|)(?:\s?(?:프로|울트라|플러스|에어|맥스|미니|pro|air|max|ultra|plus|fe|[a-z]?\d+(?:인치|형)?)(?![a-z가-힣]))*/i.exec(tail)[0]).replace(/^[^0-9a-z가-힣]+/i, ""), s, null]) }
      for (const l of M.sort((a, b) => a[0] - b[0])) add(l[1], l[2], l[3]);
    }
    const bare = o => !Paste.flat(o.say.replace((B.find(b => b[0] === o.sale) || [])[1] || "\0", "")).replace(/^전자$/, "");
    // 여기까지는 상표로 견주고, 내보낼 때 그 상표가 나오는 세일 가운데 가장 가까운 것으로 바꾼다(로보락 → G마켓 설 빅세일)
    return out.filter(o => !(o.sale && bare(o) && !(o.li && o.hit && o.hit.w.length > 1) && out.some(x => x !== o && D.shop[x.sale] === D.shop[o.sale] && !bare(x)))).map(({ li, ...o }) => ({ ...o, tie: o.sale, sale: D.go?.[o.sale] || o.sale, ...(sure && o.hit && kin(o.hit.item) === main ? { top: 1 } : {}) }));
  },
};
if (typeof module !== "undefined") module.exports = Paste;
