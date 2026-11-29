import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import workerContract from "./service-worker.js";

const manifest = JSON.parse(fs.readFileSync("ci/fixtures/web/manifest.webmanifest", "utf8"));
assert.equal(manifest.display, "standalone");
assert.ok(manifest.start_url.startsWith("/"));

// Exercise the imported production-of-fixture handlers, without browser globals.
const { CACHE_NAME, precacheFixture, respondFromCache } = workerContract;
let cachedPaths, openedName, pending;
const hit = { body: "cached" };
const miss = { body: "network" };
const cacheStorage = {
  async open(name) {
    openedName = name;
    return { async addAll(paths) { cachedPaths = paths; } };
  },
  async match(request) { return request === "/" ? hit : undefined; },
};
let networkCalls = 0;
const network = async () => { networkCalls++; return miss; };
await precacheFixture({ waitUntil(value) { pending = value; } }, cacheStorage);
await pending;
assert.equal(openedName, "zeibael-fixture-v1");
assert.equal(openedName, CACHE_NAME);
assert.deepEqual(cachedPaths, ["/", "/offline.html"]);
for (const [request, expected] of [["/", hit], ["/missing", miss]]) {
  respondFromCache({ request, respondWith(value) { pending = value; } }, cacheStorage, network);
  assert.equal(await pending, expected);
}
assert.equal(networkCalls, 1);

// The exact served source must still execute as a classic worker, with no module object.
const handlers = new Map();
vm.runInNewContext(fs.readFileSync(new URL("./service-worker.js", import.meta.url), "utf8"), {
  self: { addEventListener(name, handler) { handlers.set(name, handler); } },
  caches: cacheStorage, fetch: network,
});
assert.deepEqual([...handlers.keys()], ["install", "fetch"]);
handlers.get("install")({ waitUntil(value) { pending = value; } });
await pending;
assert.deepEqual(Array.from(cachedPaths), ["/", "/offline.html"]);
handlers.get("fetch")({ request: "/", respondWith(value) { pending = value; } });
assert.equal(await pending, hit);
console.log("PWA_STATIC_CONTRACT_SMOKE_OK");
