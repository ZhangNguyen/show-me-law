// Chống lạm dụng: Turnstile (người thật) và số câu mỗi IP mỗi ngày. Trần chi tiêu nằm ở budget.ts.
import type { Env } from "./types.ts";

export const turnstileOn = (env: Env) => Boolean(env.TURNSTILE_SECRET && env.TURNSTILE_SITEKEY);

export async function humanOk(env: Env, token: unknown, ip: string): Promise<boolean> {
  if (!turnstileOn(env)) return true; // chưa đặt khóa thì bỏ qua
  if (typeof token !== "string" || !token || token.length > 2048) return false;
  const res = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ secret: env.TURNSTILE_SECRET, response: token, remoteip: ip }),
  });
  return res.ok && ((await res.json()) as { success?: boolean }).success === true;
}

// Đếm rồi mới cho hỏi. IP được băm kèm ngày, không lưu IP thật.
export async function takeTurn(env: Env, ip: string): Promise<boolean> {
  const day = new Date().toISOString().slice(0, 10);
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(`${day}|${ip}`));
  const key = [...new Uint8Array(h)].slice(0, 12).map((b) => b.toString(16).padStart(2, "0")).join("");
  const { results } = await env.DB.prepare("INSERT INTO ip_daily(day, ip, n) VALUES(?, ?, 1) ON CONFLICT(day, ip) DO UPDATE SET n = n + 1 RETURNING n")
    .bind(day, key).all<{ n: number }>();
  return results[0].n <= Number(env.DAILY_IP_LIMIT ?? "30");
}
