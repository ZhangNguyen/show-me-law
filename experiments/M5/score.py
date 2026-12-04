"""Precision của quan hệ M5 theo nhãn của 2 agent (chỉ tính mẫu hai bên thống nhất). python experiments/M5/score.py
sample.json là mẫu đã đóng băng (lấy trước khi bỏ số hiệu bị cắt kiểu 66.7/2025): đừng chạy lại sample.py rồi so với nhãn cũ."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
load = lambda n: json.load(open(os.path.join(H, n), encoding="utf-8"))
x, A, B = load("sample.json"), {l["i"]: l for l in load("labels_a.json")}, {l["i"]: l for l in load("labels_b.json")}
ok = lambda l: l["rel"] and l["type_ok"] and l["scope_ok"]
agree = [i for i in range(len(x)) if ok(A[i]) == ok(B[i])]
print("thống nhất", len(agree), "/", len(x))
for name, types in (("bãi bỏ/thay thế", ("repeals", "replaces")), ("chú thích VBHN", ("amended_by", "repealed_by"))):
    s = [i for i in agree if x[i]["quan_he"] in types]
    print(name, sum(ok(A[i]) for i in s), "/", len(s), "| sai:", [i for i in s if not ok(A[i])])
