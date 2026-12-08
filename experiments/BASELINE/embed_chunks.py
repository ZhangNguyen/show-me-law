"""Nhúng chunks.jsonl bằng baai/bge-m3 (OpenRouter), lô 64, chuẩn hóa L2 -> chunk_vecs.npy + chunk_vecs.json (có sha1 của chunks.jsonl).
Tiếp tục được nếu bị ngắt (mỗi lô lưu cache/emb_<sha>_<i>.npy). Chạy: python experiments/BASELINE/embed_chunks.py [--dry-run]"""
import argparse, json, sys
import numpy as np
import common as C

BATCH = 64


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args()
    chunks = C.read_jsonl(C.HERE / "chunks.jsonl")
    sha = C.sha1_file(C.HERE / "chunks.jsonl")
    nb = (len(chunks) + BATCH - 1) // BATCH
    chars = sum(len(c["text"]) for c in chunks)
    toks = chars / C.CHARS_PER_TOK
    if a.dry_run:
        print(f"[dry-run] {len(chunks)} chunk, {nb} lô x {BATCH}, {chars} ký tự ~ {toks:,.0f} token [ƯT, {C.CHARS_PER_TOK} ký tự/token]")
        for p in (0.01, 0.02, 0.1):
            print(f"  nếu giá {p} USD/1M token: ~{toks * p / 1e6:.3f} USD (trần embed {C.SUBCAP['embed']})")
        return
    C.need_key()
    C.CACHE.mkdir(exist_ok=True)
    vecs = []
    for i in range(nb):
        f = C.CACHE / f"emb_{sha}_{i}.npy"
        if f.exists():
            vecs.append(np.load(f)); continue
        texts = [c["text"] for c in chunks[i * BATCH:(i + 1) * BATCH]]
        resp, info = C.post("/embeddings", {"model": C.EMB_MODEL, "input": texts}, "embed", est=0.01, use_cache=False)
        data = sorted(resp["data"], key=lambda d: d["index"])
        v = np.array([d["embedding"] for d in data], dtype=np.float32)
        if len(v) != len(texts):
            sys.exit(f"DỪNG: lô {i} trả {len(v)} vector cho {len(texts)} đoạn")
        v /= np.linalg.norm(v, axis=1, keepdims=True) + 1e-12
        np.save(f, v); vecs.append(v)
        print(f"lô {i + 1}/{nb} ok, chi tiêu embed {C.spent('embed'):.4f} USD", flush=True)
    V = np.vstack(vecs)
    np.save(C.HERE / "chunk_vecs.npy", V)
    (C.HERE / "chunk_vecs.json").write_text(json.dumps({"chunks_sha1": sha, "n": int(V.shape[0]), "dim": int(V.shape[1]), "model": C.EMB_MODEL}), encoding="utf-8")
    print(f"xong: {V.shape} -> chunk_vecs.npy; embed đã chi {C.spent('embed'):.4f} USD")


if __name__ == "__main__":
    main()
