// Smoke-test fixture; not a production offline service worker.
const CACHE_NAME = "zeibael-fixture-v1";

function precacheFixture(event) {
  event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.addAll(["/", "/offline.html"])));
}

function respondFromCache(event) {
  event.respondWith(caches.match(event.request).then((hit) => hit || fetch(event.request)));
}

self.addEventListener("install", precacheFixture);
self.addEventListener("fetch", respondFromCache);
