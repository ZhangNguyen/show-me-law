// Trần chi tiêu OpenRouter theo ngày (UTC). Kiểm trước mỗi câu hỏi, cộng sau khi biết chi phí thật.
import type { Env } from "./types.ts";

const today = () => new Date().toISOString().slice(0, 10);

export async function overBudget(env: Env): Promise<boolean> {
  const { results } = await env.DB.prepare("SELECT usd FROM spend_daily WHERE day = ?").bind(today()).all<{ usd: number }>();
  return (results[0]?.usd ?? 0) >= Number(env.DAILY_USD_CAP ?? "0.3");
}

export async function addSpend(env: Env, usd: number): Promise<void> {
  if (usd > 0) await env.DB.prepare("INSERT INTO spend_daily(day, usd) VALUES(?, ?) ON CONFLICT(day) DO UPDATE SET usd = usd + excluded.usd").bind(today(), usd).all();
}
