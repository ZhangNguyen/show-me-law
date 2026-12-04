"""Lấy mẫu quan hệ để 2 agent gán nhãn độc lập (spec GĐ4). Chạy từ thư mục gốc: python experiments/M5/sample.py"""
import glob, json, os, random, sys
sys.path.insert(0, "ingest")
import chunking as C, tree as T, relations as R
items, trees = [], {}
for f in sorted(glob.glob("data/raw/*.docx")):
    t = T.parse(f); trees[C.norm_num(t["so_hieu"])] = t
edges = [e for t in trees.values() for e in R.extract(t)]
rng = random.Random(5)
for group, n in ((("repeals", "replaces"), 60), (("amended_by", "repealed_by"), 20)):
    pool = [e for e in edges if e["type"] in group]; rng.shuffle(pool)
    for e in pool[:n]:
        t = trees[e["subj"]]
        arts = [x for x in t["nodes"] if x["kind"] in ("dieu", "footnote") and x["article"] == e["node"] and any(e["src"][:80] in l for l in x["lines"])]
        arts = arts or [x for x in t["nodes"] if any(e["src"][:80] in l for l in x["lines"])]
        items.append({"i": len(items), "van_ban": t["so_hieu"], "dau_van_ban": "\n".join(t["nodes"][0]["lines"][:15])[:1200],
                      "quan_he": e["type"], "pham_vi": e["scope"], "doi_tuong": e["obj_label"], "dieu": e["node"], "dong_nguon": e["src"],
                      "ngu_canh": (arts[0]["text"] if arts else e["src"])[:5000]})
os.makedirs("experiments/M5", exist_ok=True)
json.dump(items, open("experiments/M5/sample.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(items), "mẫu /", len(edges), "cạnh")
