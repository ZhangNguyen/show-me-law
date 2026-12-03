r"""H: LLM via `codex exec -m gpt-6-luna` (0 USD), prompt on stdin, cached by sha1(prompt) in H/llm_cache.json.
Latency of luna is NOT representative of prod (OpenRouter flash-lite); it is logged only to report it as such.
Codex runs in an empty scratch dir with a read-only sandbox so it cannot browse the repo.
"""
import os, json, hashlib, subprocess, time, threading, re, tempfile, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_P = os.path.join(HERE, "llm_cache.json")  # D5/C own cache; H and H2 caches are only READ (seed) so cached runs reproduce exactly
SEED = [os.path.join(HERE, "seed_H.json"), os.path.join(HERE, "seed_H2.json")]  # frozen snapshots: H cache (3308 entries, 12:46 state, via D5/A copy) + H2 cache; live H cache got corrupted 13:50
WD = os.path.join(tempfile.gettempdir(), "legalrag_d5c_codexwd"); os.makedirs(WD, exist_ok=True)
CODEX = shutil.which("codex.cmd") or shutil.which("codex") or "codex"
_lock = threading.Lock()
_seed = {}
for _p in SEED:
    with open(_p, encoding="utf-8") as _f: _seed.update(json.load(_f))
_cache = json.load(open(CACHE_P, encoding="utf-8")) if os.path.exists(CACHE_P) else {}
# audit mode (C round 2): LLM_PRIMARY = another side's cache file read FIRST (to replay its exact samples); LLM_CACHE_ONLY=1 forbids new calls
_primary = {}
if os.environ.get("LLM_PRIMARY"):
    with open(os.environ["LLM_PRIMARY"], encoding="utf-8") as _f: _primary = json.load(_f)

def _save():
    # merge with what other processes wrote meanwhile (several runs may share the cache file)
    try:
        with open(CACHE_P, encoding="utf-8") as f: disk = json.load(f)  # closed handle: Windows os.replace fails on open files
        _cache.update({k: v for k, v in disk.items() if k not in _cache})
    except Exception: pass
    tmp = CACHE_P + f".{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(_cache, f, ensure_ascii=False)
    for a in range(5):  # another process may hold the file for a moment
        try: os.replace(tmp, CACHE_P); return
        except PermissionError: time.sleep(0.5 * (a + 1))

def call(prompt, timeout=240, retries=2, effort="low", model="gpt-6-luna"):
    """-> (text, seconds, cached). Raises after retries."""
    tag = "" if model == "gpt-6-luna" else model + "|"  # luna keys unchanged; other models get their own cache keys
    k = hashlib.sha1((tag + effort + "\n" + prompt).encode("utf-8")).hexdigest()
    with _lock:
        if k in _primary: return _primary[k]["text"], _primary[k]["sec"], True
        if k in _cache: return _cache[k]["text"], _cache[k]["sec"], True
        if k in _seed: return _seed[k]["text"], _seed[k]["sec"], True
    if os.environ.get("LLM_CACHE_ONLY"): raise RuntimeError("cache miss in LLM_CACHE_ONLY mode")
    import glob
    for f in sorted(glob.glob(os.path.join(WD, f"out_{k}_*.txt"))):  # output of an earlier, interrupted run of the same prompt
        if os.path.getsize(f) and parse_json(open(f, encoding="utf-8").read(), True) is not None:
            txt = open(f, encoding="utf-8").read()
            with _lock: _cache[k] = {"text": txt, "sec": -1.0}; _save()
            return txt, -1.0, False
    last = None
    for a in range(retries + 1):
        out = os.path.join(WD, f"out_{k}_{a}.txt")
        t0 = time.perf_counter()
        # D5/C: codex sometimes writes its -o file and then does not exit for minutes; poll the file and kill the tree once written
        p = subprocess.Popen([CODEX, "exec", "-m", model, "--skip-git-repo-check", "-s", "read-only",
                              "-c", f"model_reasoning_effort={effort}", "-o", out, "-"],
                             stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=WD)
        p.stdin.write(prompt.encode("utf-8")); p.stdin.close()
        txt = ""
        while time.perf_counter() - t0 < timeout:
            if os.path.exists(out) and os.path.getsize(out):
                time.sleep(0.5); txt = open(out, encoding="utf-8").read(); break
            if p.poll() is not None:
                txt = open(out, encoding="utf-8").read() if os.path.exists(out) else ""; break
            time.sleep(0.5)
        sec = time.perf_counter() - t0
        if p.poll() is None: subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        if txt.strip():
            with _lock:
                _cache[k] = {"text": txt, "sec": round(sec, 2)}; _save()
            return txt, sec, False
        last = f"no output after {sec:.0f}s"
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
