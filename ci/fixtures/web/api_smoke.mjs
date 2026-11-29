import assert from "node:assert/strict";
import http from "node:http";
import { listenLoopback, closeLoopback } from "./fixture_http.mjs";

const server = http.createServer((req, res) => {
  if (req.method === "GET" && req.url === "/api/health") {
    res.writeHead(200, {"content-type": "application/json"});
    return res.end(JSON.stringify({ok: true}));
  }
  res.writeHead(404); res.end("Not Found");
});
const origin = await listenLoopback(server);
try {
  const url = origin;
  const res = await fetch(url + "/api/health");
  assert.equal(res.status, 200);
  assert.deepEqual(await res.json(), {ok: true});
  assert.equal((await fetch(url + "/no-match")).status, 404);
  console.log("API_HTTP_SMOKE_OK");
} finally {
  await closeLoopback(server);
}
