// 한 번 열어 본 쪽은 인터넷이 끊겨도 열린다. 늘 새것을 먼저 받고, 못 받을 때만 담아 둔 것을 준다. build.py가 빈칸을 채워 맨 위 주소(/sw.js)에 놓는다
const BASE = "__BASE__", KEEP = __KEEP__, BOX = "only-__VER__";
self.addEventListener("install", e => e.waitUntil(caches.open(BOX).then(c => c.addAll(KEEP)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(l => Promise.all(l.filter(k => k !== BOX).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  // 남의 상태 페이지에 묻는 것과, 인터넷이 되는지 보려고 묻는 것(?here)은 건드리지 않는다
  if (e.request.method !== "GET" || u.origin !== location.origin || !u.pathname.startsWith(BASE) || u.searchParams.has("here")) return;
  e.respondWith(fetch(e.request).then(r => {
    if (r.status === 200 && !u.pathname.endsWith(".mp3")) { const c = r.clone(); e.waitUntil(caches.open(BOX).then(b => b.put(e.request, c))); }
    return r;
  }).catch(async () => await caches.match(e.request, { ignoreSearch: true }) || (e.request.mode === "navigate" ? await caches.match(BASE) : null) || Response.error()));
});
