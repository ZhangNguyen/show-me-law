// Đưa bản mới lên Cloudflare. Chạy trong thư mục worker:  node release.mjs
// Tạo các bảng Worker cần ghi (nếu chưa có) rồi deploy.
import { spawnSync } from "node:child_process";

process.chdir(new URL(".", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const sql = [
  "CREATE TABLE IF NOT EXISTS spend_daily(day TEXT PRIMARY KEY, usd REAL)",
  "CREATE TABLE IF NOT EXISTS ip_daily(day TEXT, ip TEXT, n INTEGER, PRIMARY KEY(day, ip))",
];
for (const cmd of [`npx wrangler d1 execute legalrag --remote --yes --command "${sql.join("; ")}"`, "npx wrangler deploy"]) {
  console.log(`\n> ${cmd}`);
  if (spawnSync(cmd, { shell: true, stdio: "inherit" }).status !== 0) { console.error("\nDỪNG: lệnh trên bị lỗi."); process.exit(1); }
}
