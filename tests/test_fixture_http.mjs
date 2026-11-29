import assert from "node:assert/strict";
import http from "node:http";
import test from "node:test";
import { listenLoopback, closeLoopback } from "../ci/fixtures/web/fixture_http.mjs";

test("fixture listens only on IPv4 loopback and an ephemeral port", async () => {
  const server = http.createServer((req, res) => res.end("local fixture"));
  const origin = await listenLoopback(server);
  try {
    assert.equal(server.address().address, "127.0.0.1");
    assert.ok(server.address().port > 0);
    assert.equal(origin, "http://127.0.0.1:" + server.address().port);
    assert.equal(await (await fetch(origin)).text(), "local fixture");
    assert.equal(server.listenerCount("error"), 0);
    await assert.rejects(listenLoopback(server), { code: "ERR_SERVER_ALREADY_LISTEN" });
    assert.equal(server.listenerCount("error"), 0);
  } finally {
    await closeLoopback(server);
  }
  assert.equal(server.listening, false);
  await assert.rejects(closeLoopback(server), { code: "ERR_SERVER_NOT_RUNNING" });
});
