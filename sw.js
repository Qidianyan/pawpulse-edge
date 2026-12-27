// Only versioned, same-scope, public files are cached. No case data.
const scope = self.registration.scope;
const prefix = "pawpulse:" + new URL(scope).pathname + ":";
const name = prefix + "8faa90ba1b19648bd3e4";
const paths = ["assets/dm-sans-latin-wght-normal-Xz1IZZA0.woff2","assets/fraunces-latin-wght-normal-rT_7SC_4.woff2","assets/index-CsP8r5tk.js","assets/index-ydqM_cs8.css","index.html","kopi.webp","manifest.webmanifest","paw192.png","paw512.png"].map((f) => new URL(f, scope).href);
self.addEventListener("install", (e) =>
  e.waitUntil(
    (async () => {
      const c = await caches.open(name);
      await c.addAll(
        paths.map(
          (url) =>
            new Request(url, {
              cache:
                url.includes("/assets/") ||
                (!self.registration.active && url.endsWith("/kopi.webp"))
                  ? "default"
                  : "reload",
            }),
        ),
      );
    })(),
  ),
);
self.addEventListener("activate", (e) =>
  e.waitUntil(
    (async () => {
      for (const k of await caches.keys())
        if (k.startsWith(prefix) && k !== name) await caches.delete(k);
      await self.clients.claim();
    })(),
  ),
);
self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const u = new URL(req.url);
  if (u.origin !== location.origin) return;
  const url =
    req.mode === "navigate" && u.pathname === new URL(scope).pathname
      ? scope + "index.html"
      : u.href;
  if (paths.includes(url))
    e.respondWith(
      caches
        .open(name)
        .then((c) => c.match(url))
        .then((hit) => hit || fetch(req)),
    );
});
