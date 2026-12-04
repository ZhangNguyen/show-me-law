// D1 giả bằng node:sqlite, Vectorize giả bằng cosine trên chính file vector sẽ tải lên.
import fs from "node:fs";
import { DatabaseSync } from "node:sqlite";
import type { Env, Stmt } from "../src/types.ts";

export const root = new URL("../../", import.meta.url);
export const read = (p: string) => fs.readFileSync(new URL(p, root), "utf8");
export const count = { queries: 0, trips: 0 };
// FAKE_DB: bản sao ghi được (để thử đường /ask); mặc định mở DB đã nạp ở chế độ chỉ đọc
const db = process.env.FAKE_DB ? new DatabaseSync(process.env.FAKE_DB) : new DatabaseSync(new URL("ingest/out/legalrag.sqlite", root).pathname, { readOnly: true });
const vectors = read("ingest/out/batch-0001.vectors.ndjson").trim().split("\n").map((l) => JSON.parse(l));

const run = (sql: string, args: unknown[]) => { count.queries++; return { results: db.prepare(sql).all(...(args as any[])) as any[] }; };
const stmt = (sql: string, args: unknown[] = []): Stmt & { exec(): any } => ({
  bind: (...v) => stmt(sql, v), all: async () => { count.trips++; return run(sql, args) as any; }, exec: () => run(sql, args),
});
export const env: Env = {
  DB: { prepare: (s) => stmt(s), batch: async (list) => { count.trips++; return list.map((s: any) => s.exec()); } },
  VEC: {
    async query(v, o) {
      const only = (o.filter as any)?.doc.$in as string[] | undefined;
      const norm = Math.hypot(...v);
      const matches = vectors.filter((x) => !only || only.includes(x.metadata.doc)).map((x) => {
        let d = 0;
        for (let i = 0; i < v.length; i++) d += v[i] * x.values[i];
        return { id: x.id as string, score: d / norm };
      });
      matches.sort((a, b) => b.score - a.score || Number(a.id) - Number(b.id));
      return { matches: matches.slice(0, o.topK) };
    },
  },
  AI: { run: async () => { throw new Error("test local không gọi AI"); } },
};
