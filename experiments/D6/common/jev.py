"""Shared Jev (OpenRouter Decisions API) client: disk cache + per-caller USD cap + global credit floor.
Usage: from jev import Jev; j = Jev(cache="C:/.../D6/A/jev_cache.json", ledger="C:/.../D6/A/jev_ledger.jsonl", cap_usd=0.015)
       out = j.decide(state, questions)  # returns dict with 'answers', 'usage', '_latency_s', '_cached'
"""
import hashlib, json, os, threading, time, urllib.request

URL = "https://openrouter.ai/api/alpha/decisions"
CREDITS = "https://openrouter.ai/api/v1/credits"
MODEL = "typesafe/jev-1.14"   # pinned; thresholds are version-specific
GLOBAL_FLOOR_USD = 0.030      # reserve for the final blind run on holdout6; agents stop when account balance < this

class BudgetExceeded(RuntimeError): pass

class Jev:
    def __init__(self, cache, ledger, cap_usd, model=MODEL):
        self.cache_path, self.ledger, self.cap, self.model = cache, ledger, cap_usd, model
        self.lock = threading.Lock()
        self.cache = json.load(open(cache, encoding="utf-8")) if os.path.exists(cache) else {}
        self.spent = 0.0
        if os.path.exists(ledger):
            for l in open(ledger, encoding="utf-8"):
                if l.strip(): self.spent += json.loads(l)["cost"]
        self.ncalls = 0

    def _remaining_account(self):
        r = urllib.request.Request(CREDITS, headers={"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"]})
        d = json.load(urllib.request.urlopen(r, timeout=30))["data"]
        return d["total_credits"] - d["total_usage"]

    def decide(self, state, questions):
        body = {"model": self.model, "state": state, "questions": questions}
        key = hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        with self.lock:
            if key in self.cache:
                return {**self.cache[key], "_cached": True}
            if self.spent >= self.cap:
                raise BudgetExceeded(f"cap {self.cap} reached (spent {self.spent:.5f})")
            if self.ncalls % 20 == 0 and self._remaining_account() < GLOBAL_FLOOR_USD:
                raise BudgetExceeded("account balance below global floor")
            self.ncalls += 1
        req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={
            "Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"], "Content-Type": "application/json"})
        for attempt in range(3):
            try:
                t = time.time(); out = json.load(urllib.request.urlopen(req, timeout=60)); lat = time.time() - t
                break
            except Exception:
                if attempt == 2: raise
                time.sleep(2 * (attempt + 1))
        out["_latency_s"] = round(lat, 3)
        cost = out.get("usage", {}).get("cost", 0.0)
        with self.lock:
            self.spent += cost
            self.cache[key] = out
            with open(self.ledger, "a", encoding="utf-8") as f:
                f.write(json.dumps({"t": time.time(), "cost": cost, "in_tok": out.get("usage", {}).get("input_tokens"), "lat": out["_latency_s"]}) + "\n")
            tmp = self.cache_path + ".tmp"
            json.dump(self.cache, open(tmp, "w", encoding="utf-8"), ensure_ascii=False)
            for i in range(5):  # Windows: WinError 5 when another reader holds the file briefly
                try: os.replace(tmp, self.cache_path); break
                except PermissionError:
                    if i == 4: raise
                    time.sleep(0.2 * (i + 1))
        return {**out, "_cached": False}

if __name__ == "__main__":  # self-check: cache hit returns identical answer without spending
    import tempfile
    d = tempfile.mkdtemp()
    j = Jev(os.path.join(d, "c.json"), os.path.join(d, "l.jsonl"), cap_usd=0.0005)
    q = {"ok": {"type": "noul", "instructions": "Is the sky described as blue?"}}
    a = j.decide("The sky is blue.", q); b = j.decide("The sky is blue.", q)
    assert b["_cached"] and a["answers"] == b["answers"], (a, b)
    print("ok", a["answers"], a["_latency_s"], "s", j.spent)
