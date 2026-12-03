"""Embed the whole corpus with bge-m3 (local Ollama, Vulkan iGPU) and save a reusable index to data/index/bge-m3/:
vectors.npy (float32, L2-normalised, 1024-d), meta.jsonl (row -> doc / unit / text sha1), manifest.json.
Same chunk list and request shape as G/g5_local_embed.py. Self-check: cosine vs the earlier G/emb_bge-m3.npy."""
import os, sys, json, time, hashlib, urllib.request
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vendor")); sys.path.insert(0, HERE)
import h_core as H

OUT = r"C:\LegalRAG\data\index\bge-m3"; os.makedirs(OUT, exist_ok=True)

def oll(texts):
    body = json.dumps({"model": "bge-m3", "input": texts, "truncate": True, "options": {"num_ctx": 8192}}).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/embed", body, {"Content-Type": "application/json"}), timeout=1200))
    return np.array(r["embeddings"], dtype=np.float32)

H.CFG.update({"EMB": "06b"}); W = H.HWorld(); texts = W.texts
t0 = time.perf_counter(); M = np.vstack([oll(texts[i:i + 16]) for i in range(0, len(texts), 16)]); secs = time.perf_counter() - t0
M /= np.linalg.norm(M, axis=1, keepdims=True)
assert M.shape == (len(texts), 1024)

old = np.load(r"C:\LegalRAG\experiments\G\emb_bge-m3.npy"); old = old / np.linalg.norm(old, axis=1, keepdims=True)
cos = np.sum(M * old, 1); assert cos.min() > 0.99, f"differs from G5 embeddings: min cos {cos.min():.4f}"

np.save(os.path.join(OUT, "vectors.npy"), M)
with open(os.path.join(OUT, "meta.jsonl"), "w", encoding="utf-8") as f:
    for i, t in enumerate(texts):
        m = W.idx.meta[i]; k = W.chunk_doc[i]
        f.write(json.dumps({"row": i, "doc": k, "so_hieu": W.dk[k]["so_hieu"], "unit": str(H.X.unit(m)),
                            "chars": len(t), "sha1": hashlib.sha1(t.encode("utf-8")).hexdigest()}, ensure_ascii=False) + "\n")
json.dump({"model": "bge-m3 (Ollama, Workers AI equivalent @cf/baai/bge-m3)", "dims": 1024, "normalised": True, "rows": len(texts),
           "docs": len(set(W.chunk_doc)), "built": time.strftime("%Y-%m-%d %H:%M"), "embed_seconds": round(secs, 1),
           "cos_vs_G5": {"mean": round(float(cos.mean()), 5), "min": round(float(cos.min()), 5)},
           "chunking": "experiments/H/h_core.py HWorld().texts (Điều-level, window <=1500 chars, same as G5)"},
          open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", OUT, M.shape, f"{secs:.0f}s", f"cos vs G5 mean {cos.mean():.5f} min {cos.min():.5f}")
