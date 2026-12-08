"""So sánh hệ thống vs baseline. (a) tính lại số của hệ thống và ASSERT khớp 0.934/0.970/0.952; (b) cùng hàm cho baseline; (c) Recall@k tầng văn bản.
prf / pooled sao chép từ experiments/EVAL/metrics.py (file đó chạy mã ở mức module nên không import được). Chạy: python experiments/BASELINE/metrics_compare.py [--pred pred_baseline.jsonl] [--check-only]"""
import argparse, json, sys
import common as C
sys.path.insert(0, str(C.ROOT / "scripts" / "eval"))
from score import _key, _match, _targets, score_item
from questions import load_65


def prf(gold_refs, cited, lvl):  # nguyên văn từ experiments/EVAL/metrics.py
    gk = _targets([_key(r) for r in gold_refs], lvl)
    ck = _targets([_key(r) for r in cited], lvl)
    rec = sum(any(_match(g, c, lvl) for c in ck) for g in gk) / len(gk)
    pre = sum(any(_match(g, c, lvl) for g in gk) for c in ck) / len(ck) if ck else 0.0
    f1 = 2 * pre * rec / (pre + rec) if pre + rec else 0.0
    return pre, rec, f1


def pooled(items):
    """items = [(gold_refs, final)]; chỉ câu có gold và final không abstain (như metrics.py). Trả {mức: (P,R,F1,n)}."""
    out = {}
    for lvl, tag in ((1, "doc"), (2, "doc_art")):
        v = [prf(g, f["cited_refs"], lvl) for g, f in items if g and f and not f.get("abstain")]
        P = sum(x[0] for x in v) / len(v); R = sum(x[1] for x in v) / len(v)
        # F1 = F1 của (P,R trung bình) như dòng GỘP 65 câu; F1_per_q = trung bình F1 từng câu như dòng theo bộ trong metrics.py
        out[tag] = {"P": P, "R": R, "F1": 2 * P * R / (P + R) if P + R else 0.0, "F1_per_q": sum(x[2] for x in v) / len(v), "n": len(v)}
    return out


def split(items, finals):
    dev = [(i["gold_refs"], finals[(i["set"], i["id"])]) for i in items if i["set"] != "legal_benchmark_25"]
    b25 = [(i["gold_refs"], finals[(i["set"], i["id"])]) for i in items if i["set"] == "legal_benchmark_25"]
    return {"dev40": dev, "b25": b25, "pooled": dev + b25}


def recall_at(items, finals, ks):
    rs = []
    for i in items:
        if not i["gold_refs"]:
            continue
        f = finals[(i["set"], i["id"])]
        rs.append(score_item(i["gold_refs"], [], f.get("retrieved_refs", []), ks))
    return {m: sum(r[m] for r in rs) / len(rs) for m in rs[0] if m.startswith("recall@")}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pred", default="pred_baseline.jsonl"); ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--out", default="metrics.json"); a = ap.parse_args()
    items = load_65()
    res = {}
    # (a) hệ thống
    sysf = {(i["set"], i["id"]): i["system_final"] for i in items}
    res["system"] = {k: pooled(v) for k, v in split(items, sysf).items()}
    p = res["system"]["pooled"]["doc_art"]
    got = (round(p["P"], 3), round(p["R"], 3), round(p["F1"], 3))
    assert got == (0.934, 0.970, 0.952), f"KHÔNG khớp mục tiêu 0.934/0.970/0.952: {got} -> sửa bộ nạp, không sửa mục tiêu"
    print(f"(a) OK: hệ thống pooled doc+Điều P/R/F1 = {got} (n={p['n']}) khớp 0.934/0.970/0.952")
    for k, v in res["system"].items():
        print(f"    {k:7s} doc P/R/F1 {v['doc']['P']:.3f}/{v['doc']['R']:.3f}/{v['doc']['F1']:.3f}  doc+Điều {v['doc_art']['P']:.3f}/{v['doc_art']['R']:.3f}/{v['doc_art']['F1']:.3f} [F1 từng câu {v['doc_art']['F1_per_q']:.3f}] (n={v['doc']['n']})")
    sf = {(i["set"], i["id"]): i["system_final"] for i in items}
    res["system_retrieval"] = recall_at(items, sf, (1, 3, 12))
    res["system_abstain"] = {"oos_refused": sum(1 for i in items if not i["gold_refs"] and sf[(i["set"], i["id"])].get("abstain")),
                             "oos_total": sum(1 for i in items if not i["gold_refs"]),
                             "false_refusals": sum(1 for i in items if i["gold_refs"] and sf[(i["set"], i["id"])].get("abstain"))}
    if a.check_only:
        return
    # (b) baseline
    rows = C.read_jsonl(C.HERE / a.pred)
    bf = {(r["set"], r["id"]): r["final"] for r in rows}
    missing = [i["id"] for i in items if (i["set"], i["id"]) not in bf]
    if missing:
        sys.exit(f"DỪNG: baseline thiếu {len(missing)} câu: {missing[:5]}...")
    res["baseline"] = {k: pooled(v) for k, v in split(items, bf).items()}
    for k, v in res["baseline"].items():
        print(f"(b) baseline {k:7s} doc P/R/F1 {v['doc']['P']:.3f}/{v['doc']['R']:.3f}/{v['doc']['F1']:.3f}  doc+Điều {v['doc_art']['P']:.3f}/{v['doc_art']['R']:.3f}/{v['doc_art']['F1']:.3f} [F1 từng câu {v['doc_art']['F1_per_q']:.3f}] (n={v['doc']['n']})")
    res["baseline_parse_fail"] = [r["id"] for r in rows if not r.get("parse_ok")]
    res["baseline_no_citation"] = [r["id"] for r in rows if not r["final"]["cited_refs"]]
    res["baseline_oos_answered_with_cites"] = sum(1 for i in items if not i["gold_refs"] and bf[(i["set"], i["id"])]["cited_refs"])
    res["baseline_oos_refused"] = 0  # không có cổng từ chối, abstain=false luôn
    # so sánh từng cặp theo F1 doc+Điều
    cmp = {"baseline_better": 0, "system_better": 0, "tie": 0}
    for i in items:
        if not i["gold_refs"]:
            continue
        s = prf(i["gold_refs"], sf[(i["set"], i["id"])]["cited_refs"], 2)[2]; b = prf(i["gold_refs"], bf[(i["set"], i["id"])]["cited_refs"], 2)[2]
        cmp["baseline_better" if b > s + 1e-9 else "system_better" if s > b + 1e-9 else "tie"] += 1
    res["pairwise_f1_doc_art"] = cmp
    # (c) truy xuất
    res["baseline_retrieval"] = recall_at(items, bf, (1, 3, 12))
    print("(c) Recall truy xuất baseline (mức chunk xếp hạng):", {k: round(v, 3) for k, v in res["baseline_retrieval"].items()})
    print("    Recall truy xuất hệ thống:", {k: round(v, 3) for k, v in res["system_retrieval"].items()})
    print("    parse lỗi:", res["baseline_parse_fail"], "| không trích dẫn:", len(res["baseline_no_citation"]), "| so cặp:", cmp)
    (C.HERE / a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print("-> " + a.out)


if __name__ == "__main__":
    main()
