r"""H2: chars/token of real M2 generation prompts, counted with a local Gemma tokenizer (Ollama gemma4, prompt_eval_count).
Proxy only: Gemma 3 shares Gemini 2.0's tokenizer (arXiv 2503.19786); flash-lite's exact tokenizer is not public. 0 LLM API calls.
Run: ..\C\.venv\Scripts\python.exe tokcount.py [n]
"""
import sys, os, json, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h_core as H

def ntok(txt):
    body = json.dumps({"model": "gemma4:latest", "prompt": txt, "raw": True, "stream": False, "options": {"num_predict": 1}}).encode()
    r = json.load(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:11434/api/generate", body, {"Content-Type": "application/json"}), timeout=600))
    return r["prompt_eval_count"]

def main(n=12, cut=4000):
    H.CFG.update({"EMB": "06b", "S1_HARD": 0.40, "S1_LOW": 0.57, "VERIFY": "v2", "PARSE": "v2", "QUOTE": "v2", "UNITS": "dense"})
    qs = H.load_set("dev")[:: max(1, 99 // n)][:n]; W = H.HWorld(); Q, _ = H.qembed([x["question"] for x in qs])
    base = ntok("a")  # BOS etc.
    rows = []
    for x in qs:
        p = H.gen_prompt(x["question"], H.contexts(W, "M2", x["question"], Q[x["question"]])["blocks"])[:cut]
        t = ntok(p) - base + 1; rows.append((x["id"], len(p), t, round(len(p) / t, 2)))
        print(rows[-1], flush=True)
    c = sum(r[1] for r in rows); t = sum(r[2] for r in rows)
    print(json.dumps({"n": len(rows), "chars": c, "tokens": t, "chars_per_token": round(c / t, 3)}))

if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 12)
