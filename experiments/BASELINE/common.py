"""Tiện ích dùng chung: client OpenRouter (urllib), cache theo sha1, sổ chi phí, trần ngân sách. Chỉ stdlib + numpy."""
import hashlib, json, os, sys, time, urllib.request, urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = HERE / "cache"
LEDGER = HERE / "cost_ledger.jsonl"
BASE_URL = "https://openrouter.ai/api/v1"
CAP = 3.0
SUBCAP = {"embed": 0.3, "gen": 0.5, "judge": 1.5}
GEN_MODEL = "openai/gpt-6-luna"
EMB_MODEL = "baai/bge-m3"


class BudgetExceeded(Exception):
    pass


def need_key():
    k = os.environ.get("OPENROUTER_API_KEY")
    if not k:
        print("DỪNG: thiếu OPENROUTER_API_KEY")
        sys.exit(1)
    return k


def read_jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def sha1_file(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def spent(kind=None):
    if not LEDGER.exists():
        return 0.0
    s = 0.0
    with open(LEDGER, encoding="utf-8") as f:
        for l in f:
            if l.strip():
                r = json.loads(l)
                if kind is None or r.get("kind") == kind:
                    s += r.get("cost") or 0.0
    return s


def _ledger(rec):
    with open(LEDGER, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _ckey(path, body):
    return hashlib.sha1((path + json.dumps(body, sort_keys=True, ensure_ascii=False)).encode("utf-8")).hexdigest()


def post(path, body, kind, est=0.0, use_cache=True):
    """POST JSON. Trả (resp_json, info) với info = {cost,in_tok,out_tok,ms,cached}. Cache hit: cost 0, ms là ms gốc."""
    CACHE.mkdir(exist_ok=True)
    ck = CACHE / (_ckey(path, body) + ".json")
    if use_cache and ck.exists():
        c = json.loads(ck.read_text(encoding="utf-8"))
        info = dict(c["info"]); info["cached"] = True; info["cost_orig"] = info["cost"]; info["cost"] = 0.0
        return c["resp"], info
    if spent() + est > CAP:
        raise BudgetExceeded(f"tổng đã chi {spent():.4f} + ước {est:.4f} > trần {CAP}")
    if spent(kind) + est > SUBCAP[kind]:
        raise BudgetExceeded(f"{kind}: đã chi {spent(kind):.4f} + ước {est:.4f} > trần con {SUBCAP[kind]}")
    key = need_key()
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    last = None
    for attempt in range(4):
        t0 = time.time()
        req = urllib.request.Request(BASE_URL + path, data=data, method="POST", headers={
            "Authorization": "Bearer " + key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                resp = json.loads(r.read().decode("utf-8"))
            ms = int((time.time() - t0) * 1000)
            break
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code == 429 or e.code >= 500:
                time.sleep(2 ** attempt * 2)
                continue
            raise RuntimeError(f"{path} lỗi {e.code}: {e.read().decode('utf-8', 'replace')[:300]}")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = str(e)
            time.sleep(2 ** attempt * 2)
    else:
        raise RuntimeError(f"{path} thất bại sau 4 lần thử: {last}")
    u = resp.get("usage") or {}
    info = {"cost": u.get("cost") or 0.0, "in_tok": u.get("prompt_tokens") or u.get("input_tokens") or 0,
            "out_tok": u.get("completion_tokens") or u.get("output_tokens") or 0, "ms": ms, "cached": False}
    _ledger({"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind, "model": body.get("model"), **{k: info[k] for k in ("cost", "in_tok", "out_tok", "ms")}})
    if use_cache:
        ck.write_text(json.dumps({"resp": resp, "info": info}, ensure_ascii=False), encoding="utf-8")
    return resp, info


def get(path):
    key = need_key()
    req = urllib.request.Request(BASE_URL + path, headers={"Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


# ---- ước lượng (ƯT) ----
CHARS_PER_TOK = 2.5          # tiếng Việt có dấu, tokenizer OpenAI: ước thận trọng
LUNA_IN_USD, LUNA_OUT_USD = 0.30e-6, 1.0e-6   # trần trên; hồi quy m4.json cho ~0.125e-6 / 0.43e-6 mỗi token (ĐO, 46 lệnh gọi)


def parse_json(text):
    """Bóc rào ```; json.loads; nếu hỏng thì lấy {...} lớn nhất bằng regex. Trả dict hoặc None."""
    import re
    if not isinstance(text, str):
        return None
    t = text.strip()
    t = re.sub(r"^```[a-zA-Z]*\s*", "", t)
    t = re.sub(r"\s*```$", "", t).strip()
    try:
        v = json.loads(t)
        return v if isinstance(v, dict) else None
    except Exception:
        pass
    m = re.search(r"\{.*\}", t, re.S)
    if m:
        try:
            v = json.loads(m.group(0))
            return v if isinstance(v, dict) else None
        except Exception:
            return None
    return None


def update_config(**kw):
    p = HERE / "config.json"
    c = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    c.update(kw)
    p.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
    return c


def load_config():
    p = HERE / "config.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
