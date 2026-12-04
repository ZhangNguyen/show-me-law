// Chạy src/index.ts trên máy với D1/Vectorize giả, để thử test/remote.mjs trước khi deploy. Không cần cho người dùng.
//   node --experimental-sqlite --experimental-strip-types worker/test/serve.ts
import http from "node:http";
import worker from "../src/index.ts";
import { env, read } from "./fake.ts";

const qvec: Record<string, number[]> = JSON.parse(read("experiments/M3/out/qvec.json"));
env.DEBUG = "1";
env.AI = { run: async (_m, i) => ({ data: i.text.map((t) => qvec[t]) }) };
http.createServer(async (req, res) => {
  const chunks: Buffer[] = [];
  for await (const c of req) chunks.push(c as Buffer);
  const r = await worker.fetch(new Request(`http://local${req.url}`, { method: req.method, body: req.method === "POST" ? Buffer.concat(chunks) : undefined }), env);
  res.writeHead(r.status, { "content-type": "application/json" });
  res.end(await r.text());
}).listen(8787);
