// Smoke-test fixture; not a production offline service worker.
const CACHE_NAME = "zeibael-fixture-v1";

function precacheFixture(event, cacheStorage = caches) {
  event.waitUntil(cacheStorage.open(CACHE_NAME).then((cache) => cache.addAll(["/", "/offline.html"])));
}

function respondFromCache(event, cacheStorage = caches, fetchRequest = fetch) {
  event.respondWith(cacheStorage.match(event.request).then((hit) => hit || fetchRequest(event.request)));
}

// Keep classic service worker registration; Node smoke tests import the same handlers.
if (typeof self !== "undefined" && typeof self.addEventListener === "function") {
  self.addEventListener("install", precacheFixture);
  self.addEventListener("fetch", respondFromCache);
}
if (typeof module !== "undefined" && module.exports) {
  module.exports = { CACHE_NAME, precacheFixture, respondFromCache };
}
