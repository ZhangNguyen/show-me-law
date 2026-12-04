// API đọc cho giao diện: cấu hình, danh sách văn bản, nội dung một văn bản.
import type { Env } from "./types.ts";
import { normNum } from "./text.ts";
import { repealsOf } from "./validity.ts";

const json = (data: unknown, status = 200, cache = "public, max-age=300") => Response.json(data, { status, headers: { "cache-control": cache } });

export async function api(env: Env, url: URL, turnstile: boolean): Promise<Response> {
  if (url.pathname === "/api/config") return json({ turnstile_sitekey: turnstile ? env.TURNSTILE_SITEKEY : "" }, 200, "no-store");
  if (url.pathname === "/api/docs") {
    const { results } = await env.DB.prepare("SELECT so_hieu, substr(head, 1, 300) AS head FROM documents ORDER BY so_hieu").all();
    return json(results);
  }
  if (url.pathname === "/api/doc") {
    const id = normNum(String(url.searchParams.get("so_hieu") ?? "").slice(0, 80));
    const doc = (await env.DB.prepare("SELECT so_hieu, head, file FROM documents WHERE doc_id = ?").bind(id).all<{ so_hieu: string; head: string; file: string }>()).results[0];
    if (!doc) return json({ error: "Không có văn bản này." }, 404);
    return json({ ...doc, repeals: await repealsOf(env, id) }); // nội dung hiển thị là file tĩnh /vanban/<tên>.htm
  }
  return json({ error: "không tìm thấy" }, 404);
}
