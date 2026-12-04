"""Sinh worker/public/samples.json: tối đa 3 câu hỏi mẫu cho mỗi văn bản, lấy từ bộ câu hỏi dev (chỉ câu dùng một văn bản).
Ưu tiên câu Luna đã trả lời được khi đo M4. Chạy từ thư mục gốc: python ingest/samples.py
"""
import json,glob,sqlite3,collections,sys
sys.path.insert(0,"ingest")
import chunking as C
d=sqlite3.connect("ingest/out/legalrag.sqlite")
ids={r[0]:r[1] for r in d.execute("select doc_id,so_hieu from documents")}
m4={}
try:
    for r in json.load(open("worker/test/m4.json"))["rows"]:
        if r["tag"]=="luna" and r.get("final"): m4[r["id"]]=not r["final"]["abstain"]
except FileNotFoundError: pass
got=collections.defaultdict(list)
for f in ["legal_benchmark_v2","holdout_blind","holdout2_blind","holdout3_blind","holdout4_blind","holdout5_blind","holdout6_blind","holdout7_blind","legal_benchmark_25"]:
    for l in open(f"data/eval/{f}.jsonl",encoding="utf-8"):
        if not l.strip(): continue
        g=json.loads(l); refs=g.get("expected_context_refs") or []
        ks={C.norm_num(r["doc_number"]) for r in refs}
        if len(ks)!=1: continue
        k=ks.pop()
        if k in ids: got[ids[k]].append((0 if m4.get(g["id"]) else 1, abs(len(g["question"])-130), g["question"]))
out={}
for so,v in got.items():
    seen=[]
    for _,_,q in sorted(v):
        if q not in seen: seen.append(q)
        if len(seen)==3: break
    out[so]=seen
json.dump(out,open("worker/public/samples.json","w",encoding="utf-8"),ensure_ascii=False,separators=(",",":"))
print(len(out),"văn bản có câu mẫu /",len(ids),sum(map(len,out.values())),"câu")
