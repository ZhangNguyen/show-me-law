import json, hashlib, os
F = json.load(open("FROZEN_d6.json"))["files"]; bad = []
for k, v in F.items():
    p = os.path.basename(k.replace("\\", "/")) if k.startswith("experiments\D6\final") else "C:/LegalRAG/" + k.replace("\\", "/")
    if hashlib.sha256(open(p, "rb").read()).hexdigest() != v: bad.append(k)
print("files", len(F), "mismatch", bad)
