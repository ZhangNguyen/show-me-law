// M5: cảnh báo hiệu lực trên D1 giả. Chạy sau `python ingest/relations.py`.
//   node --experimental-sqlite --experimental-strip-types worker/test/m5.ts
import assert from "node:assert/strict";
import { env } from "./fake.ts";
import { notices, repealsOf } from "../src/validity.ts";

const ok = (name: string) => console.log("ĐẠT", name);
let n = await notices(env, "Quyết định 20/2011/QĐ-UBND của Quảng Trị còn áp dụng không?", []);
assert.ok(n.some((x) => x.kind === "repealed" && x.by === "789/QĐ-UBND" && x.source.includes("20/2011/QĐ-UBND"))); ok("văn bản cũ trong câu hỏi: có cảnh báo kèm dòng nguồn");
assert.equal((await notices(env, "Nghị định 76/2026/NĐ-CP quy định gì?", [])).length, 0); ok("76/2026 không bị lẫn với 76/2007");
n = await notices(env, "Nghị định 76/2007/NĐ-CP còn hiệu lực?", []);
assert.ok(n.some((x) => x.by === "11/VBHN-BXD")); ok("76/2007 được nhận ra, có phân biệt năm");
const one = (await env.DB.prepare("SELECT d.so_hieu, r.node FROM relations r JOIN documents d ON d.doc_id = r.subj WHERE r.rule = 'R5' AND r.node <> '' LIMIT 1").all<{ so_hieu: string; node: string }>()).results[0];
n = await notices(env, "câu hỏi không có số hiệu", [{ doc_number: one.so_hieu, article: one.node }]);
assert.ok(n.length && n.every((x) => x.kind === "amended" && x.article === one.node)); ok("Điều của văn bản hợp nhất được trích: có chú thích sửa đổi");
assert.ok((await repealsOf(env, "789/QD-UBND")).length); ok("trang văn bản có danh sách");
const broken = { ...env, DB: { prepare: () => { throw new Error("no such table: relations"); }, batch: env.DB.batch } };
const log = console.error; console.error = () => {};
assert.deepEqual(await notices(broken, "20/2011/QĐ-UBND", []), []); console.error = log; ok("thiếu bảng thì bỏ qua, không làm hỏng câu trả lời");
