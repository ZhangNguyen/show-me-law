r"""H: LLM via `codex exec -m gpt-6-luna` (0 USD), prompt on stdin, cached by sha1(prompt) in D6/final/llm_cache.json (seed = read-only copy of D5/B cache).
Latency of luna is NOT representative of prod (OpenRouter flash-lite); it is logged only to report it as such.
Codex runs in an empty scratch dir with a read-only sandbox so it cannot browse the repo.
"""
import os, json, hashlib, subprocess, time, threading, re, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_P = os.path.join(HERE, "llm_cache.json")
WD = os.path.join(tempfile.gettempdir(), "legalrag_d6final_codexwd"); os.makedirs(WD, exist_ok=True)
CODEX = shutil.which("codex.cmd") or shutil.which("codex") or "codex"
_lock = threading.Lock()
def _load(p):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except Exception: return None
# D5/B: a machine crash at 13:50 left the cache as NUL bytes -> fsync on write, fall back to the periodic .bak copy
_cache = _load(CACHE_P) or _load(CACHE_P + ".bak") or {}

def _save():
    # merge with what other processes wrote meanwhile (several runs may share the cache file)
    try:
        with open(CACHE_P, encoding="utf-8") as f: disk = json.load(f)  # closed handle: Windows os.replace fails on open files
        _cache.update({k: v for k, v in disk.items() if k not in _cache})
    except Exception: pass
    tmp = CACHE_P + f".{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(_cache, f, ensure_ascii=False); f.flush(); os.fsync(f.fileno())
    if len(_cache) % 25 == 0: shutil.copyfile(tmp, CACHE_P + ".bak")
    for a in range(5):  # another process may hold the file for a moment
        try: os.replace(tmp, CACHE_P); return
        except PermissionError: time.sleep(0.5 * (a + 1))

def call(prompt, timeout=240, retries=2, effort="low", model="gpt-6-luna"):
    """-> (text, seconds, cached). Raises after retries."""
    if model == "gpt-6-luna" and os.environ.get("GEN_MODEL"):  # D7: swap generation model; judge passes its own model
        model, effort = os.environ["GEN_MODEL"], os.environ.get("GEN_EFFORT", effort)
    tag = "" if model == "gpt-6-luna" else model + "|"  # luna keys unchanged; other models get their own cache keys
    k = hashlib.sha1((tag + effort + "\n" + prompt).encode("utf-8")).hexdigest()
    with _lock:
        if k in _cache: return _cache[k]["text"], _cache[k]["sec"], True
    last = None
    for a in range(retries + 1):
        out = os.path.join(WD, f"out_{k}_{a}.txt")
        t0 = time.perf_counter()
        try:
            p = subprocess.run([CODEX, "exec", "-m", model, "--skip-git-repo-check", "-s", "read-only",
                                "-c", f"model_reasoning_effort={effort}", "-o", out, "-"],
                               input=prompt.encode("utf-8"), cwd=WD, capture_output=True, timeout=timeout)
            sec = time.perf_counter() - t0
            txt = open(out, encoding="utf-8").read() if os.path.exists(out) else p.stdout.decode("utf-8", "replace")
            if txt.strip():
                with _lock:
                    _cache[k] = {"text": txt, "sec": round(sec, 2)}; _save()
                return txt, sec, False
            last = p.stderr.decode("utf-8", "replace")[-300:]
        except subprocess.TimeoutExpired as e:
            last = f"timeout {timeout}s"
        time.sleep(3 * (a + 1))
    raise RuntimeError(f"codex failed: {last}")

def parse_json(txt, robust=False):
    try: return json.loads(txt[txt.index("{"): txt.rindex("}") + 1])
    except Exception:
        if not robust: return None
    try: return json.JSONDecoder().raw_decode(txt[txt.index("{"):])[0]  # round 2: ignore trailing garbage after the object
    except Exception: return None

if __name__ == "__main__":
    t, s, c = call('Trả về DUY NHẤT JSON {"ok": true, "x": <2+3>}. Không dùng công cụ.')
    js = parse_json(t); assert js and js["x"] == 5, t
    print("ok", round(s, 1), c)
