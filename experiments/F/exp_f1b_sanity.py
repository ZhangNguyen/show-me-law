r"""F-E1b: structural sanity of tree.py on ALL 108 docs (most are not in any eval set -> a held-out check of the parser).
Flags: 'PHỤ LỤC' heading present but no appendix node; Điều numbers going backwards inside one (sub)document;
huge Điều nodes (>20k chars, likely swallowed an attachment). No API. Run: python C:\AI\LegalRAG\experiments\F\exp_f1b_sanity.py
"""
import os, sys, glob, json, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tree as T
from common import load

eval_files = set()
for s in ("v2", "cx"):
    for q in load(s):
        sf = q.get("source_file") or {}
        eval_files |= set(sf.values()) if isinstance(sf, dict) else {sf}
flags, n_heldout = [], 0
for f in sorted(glob.glob(r"C:\AI\LegalRAG\data\raw\*.docx")):
    b = os.path.basename(f); d = T.parse(f); held = b not in eval_files; n_heldout += held
    lines = [l for l, _ in T.read_docx(f)]
    if any(re.match(r"^PHỤ LỤC", T.lab(l)) for l in lines) and not any(n["kind"] == "appendix" for n in d["nodes"]):
        flags.append((b, held, "phu_luc_not_split"))
    seq = {}
    for n in d["nodes"]:
        if n["kind"] == "dieu":
            k = int(re.match(r"\d+", n["article"][5:]).group()); p = seq.get(n["sub"], 0)
            if k <= p: flags.append((b, held, f"dieu_backwards {n['sub']} {p}->{k}"))
            seq[n["sub"]] = k
        if n["kind"] == "dieu" and len(n["text"]) > 20000 and not n["rows"]:
            flags.append((b, held, f"huge_dieu {n['article']} {len(n['text'])}"))
print(json.dumps({"docs": 108, "not_in_eval": n_heldout, "flags": len(flags),
                  "flag_docs_not_in_eval": len({b for b, h, _ in flags if h}), "flag_list": flags}, ensure_ascii=False, indent=1))
json.dump(flags, open(os.path.join(HERE, "f1b_sanity.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
