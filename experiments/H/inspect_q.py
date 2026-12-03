r"""H: debug one dev question: rebuild the M1/M2 prompt, show cached LLM output (cache hit only, never calls codex)."""
import sys, os, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h_core as H, llm

def main(method, ids, cfg="{}"):
    H.CFG.update(json.loads(cfg)); H.GP.P.update({"S1_HARD": H.CFG["S1_HARD"], "S1_LOW": H.CFG["S1_LOW"]})
    qs = {x["id"]: x for x in H.load_set("dev")}; W = H.HWorld(); Q, _ = H.qembed([qs[i]["question"] for i in ids])
    for i in ids:
        x = qs[i]; c = H.contexts(W, method, x["question"], Q[x["question"]]); p = H.gen_prompt(x["question"], c["blocks"])
        k = hashlib.sha1((H.CFG["GEN_EFFORT"] + "\n" + p).encode("utf-8")).hexdigest()
        print("=" * 30, i, x["question"][:200]); print("GT:", x["ground_truth"][:300])
        print("blocks:", [(r["doc_number"], r["article"], r.get("path", ""), len(t)) for r, t in c["blocks"]])
        print("LLM:", llm._cache.get(k, {}).get("text", "<no cache>")[:1500])

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2].split(","), sys.argv[3] if len(sys.argv) > 3 else "{}")
