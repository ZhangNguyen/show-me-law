// Đếm số câu SQL, số lượt gọi D1 và số dòng D1 đọc (meta.rows_read) cho một request. Hạn Free: 5 triệu dòng đọc/ngày.
import type { Env, Stmt } from "./types.ts";

export function meter(env: Env) {
  const stats = { queries: 0, trips: 0, rows_read: 0 };
  const count = (r: any) => { stats.queries++; stats.rows_read += r?.meta?.rows_read ?? 0; return r; };
  const wrap = (s: Stmt): Stmt & { raw: Stmt } => ({
    raw: s,
    bind: (...v) => wrap(s.bind(...v)),
    all: async () => { stats.trips++; return count(await s.all()) as any; },
  });
  const metered: Env = {
    ...env,
    VEC: env.VEC, AI: env.AI,
    DB: {
      prepare: (sql) => wrap(env.DB.prepare(sql)),
      batch: async (list) => { stats.trips++; return (await env.DB.batch(list.map((s) => (s as any).raw))).map(count); },
    },
  };
  return { env: metered, stats };
}
