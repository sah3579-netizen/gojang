// 한 번 열어 본 쪽은 인터넷이 끊겨도 열린다. 늘 새것을 먼저 받고, 못 받을 때만 담아 둔 것을 준다. build.py가 빈칸을 채워 맨 위 주소(/sw.js)에 놓는다
const BASE = "__BASE__", KEEP = __KEEP__, BOX = "sale-__VER__";
self.addEventListener("install", e => e.waitUntil(caches.open(BOX).then(c => c.addAll(KEEP)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(l => Promise.all(l.filter(k => k !== BOX && k !== "shared").map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  // 챗GPT 앱이나 캡처의 '공유'에서 이 앱을 고르면 글이나 그림이 여기로 온다. 밖으로 내보내지 않고 이 기기에 잠깐 두었다가 첫 화면이 꺼내 쓴다
  if (e.request.method === "POST" && u.origin === location.origin && u.pathname === BASE) return e.respondWith((async () => {
    const f = await e.request.formData(), p = f.get("shot"); await (await caches.open("shared")).put(BASE + "shared", p?.size ? new Response(p, { headers: { "content-type": p.type } }) : new Response([f.get("title"), f.get("text")].filter(Boolean).join("\n")));
    return Response.redirect(BASE + "#shared", 303);
  })());
  if (e.request.method !== "GET" || u.origin !== location.origin || !u.pathname.startsWith(BASE)) return;
  e.respondWith(fetch(e.request).then(r => {
    if (r.status === 200) { const c = r.clone(); e.waitUntil(caches.open(BOX).then(b => b.put(e.request, c))); }
    return r;
  }).catch(async () => await caches.match(e.request, { ignoreSearch: true }) || (e.request.mode === "navigate" ? await caches.match(BASE) : null) || Response.error()));
});
