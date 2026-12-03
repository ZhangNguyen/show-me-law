r"""Zero-cost citation-format normaliser for LLM output: "Khoản 1, Điểm b" -> clause "Khoản 1", point "b";
"Khoản 1, 2" -> two refs. Applied to exp3_pred_denseR_llm_fill.jsonl -> exp3_pred_denseR_llm_norm.jsonl.
Run: python C:\AI\LegalRAG\experiments\C\exp3c_citenorm.py
"""
import json, re, os
HERE = os.path.dirname(os.path.abspath(__file__))

def split_clause(s):
    s = s or ""
    head = re.split(r"(?i)[,;]?\s*điểm\b", s)[0]           # drop Điểm part
    pt = re.search(r"(?i)điểm\s+([a-zđ])", s)
    m = re.match(r"^(\d+)([a-zđ])$", s.strip())             # "1b" -> Khoản 1 điểm b
    if m: return [("Khoản " + m.group(1), m.group(2))]
    nums = re.findall(r"\d+", head)
    if not nums: return [(s, "")]
    return [("Khoản " + n, pt.group(1) if pt else "") for n in nums]

assert split_clause("Khoản 1, Điểm b") == [("Khoản 1", "b")]
assert split_clause("Khoản 1, 2") == [("Khoản 1", ""), ("Khoản 2", "")]
assert split_clause("1b") == [("Khoản 1", "b")] and split_clause("") == [("", "")]
src = os.path.join(HERE, "exp3_pred_denseR_llm_fill.jsonl")
with open(os.path.join(HERE, "exp3_pred_denseR_llm_norm.jsonl"), "w", encoding="utf-8") as f:
    for l in open(src, encoding="utf-8"):
        p = json.loads(l); refs = []
        for c in p["cited_refs"]:
            for cl, pt in split_clause(c.get("clause", "")):
                refs.append({**c, "clause": cl, "point": pt})
        p["cited_refs"] = refs; f.write(json.dumps(p, ensure_ascii=False) + "\n")
