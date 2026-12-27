// Only versioned, same-scope, public files are cached. No case data.
const scope = self.registration.scope;
const prefix = "pawpulse:" + new URL(scope).pathname + ":";
const name = prefix + "__REVISION__";
const paths = __FILES__.map((f) => new URL(f, scope).href);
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
