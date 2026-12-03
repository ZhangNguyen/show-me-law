# Đăng ký trước (2026-12-01, trước khi chạy holdout4)
- Code chạy: diag.py, adaptive.py, ctx_ad.py (sha256 bên dưới). Không sửa code/tham số sau khi thấy holdout4.
- So sánh: base = M2-A-final (bge-m3, tham số FROZEN_d4) vs M2-AD (base + need/lượt 2). 2 mẫu mỗi bên (NONCE 0/1), sinh luna, chấm sol.
- Chấp nhận M2-AD nếu: ΔTotal > 0 và ΔPerf ≥ −2SE (R1). Ngược lại giữ base.
- Báo thêm: theo nhóm (multi_hop, multi_doc, paraphrase), độ đủ ngữ cảnh, tỉ lệ lượt 2, AUC tín hiệu trên holdout4.
198f7a0bdcf587ff827247001cfece6da4aa888cc4e1cbffdb1059f419b7fd93 *diag.py
7bb4c1370e86173646545108dbe27c76dd086d5438f3d8dd6e9c7dbf361cb1b2 *adaptive.py
481419e1c5f9b4e261ce4ebfc209bdf12d04c66bfe775ebbb7cccc21ff46a809 *ctx_ad.py
42f65e85da0531d2779d25184f1d1e7c6c587772c6f5e1f10513d5f23bdf428b *analyze.py
