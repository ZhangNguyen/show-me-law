"""Embed the corpus (same texts as G5 / emb_qwen3-embedding_0.6b.npy) with qwen3-embedding:8b via local Ollama (Vulkan iGPU).
Resumable: partial progress in emb_qwen3-8b-local.part.npy. 0 USD, no OpenRouter."""
import os, sys, json, time, urllib.request
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "vendor")); sys.path.insert(0, HERE)
import h_core as H

OUT = os.path.join(HERE, "emb_qwen3-8b-local.npy"); PART = OUT.replace(".npy", ".part.npy")

def oll(texts):  # same request shape as G/g5_local_embed.py
    body = json.dumps({"model": "qwen3-embedding:8b", "input": texts, "truncate": True, "options": {"num_ctx": 8192}}).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/embed", body, {"Content-Type": "application/json"}), timeout=1200))
    return np.array(r["embeddings"], dtype=np.float32)

H.CFG.update({"EMB": "06b"}); texts = H.HWorld().texts
done = list(np.load(PART)) if os.path.exists(PART) else []
t0 = time.perf_counter()
for i in range(len(done), len(texts), 16):
    done += list(oll(texts[i:i + 16])); np.save(PART, np.array(done))
    print(f"{len(done)}/{len(texts)} {time.perf_counter() - t0:.0f}s", flush=True)
M = np.array(done); assert M.shape[0] == len(texts)
np.save(OUT, M); os.remove(PART); print("saved", OUT, M.shape, f"{time.perf_counter() - t0:.0f}s")
