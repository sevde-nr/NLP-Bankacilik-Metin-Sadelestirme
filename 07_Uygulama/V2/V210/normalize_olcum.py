import json, sys
from collections import Counter
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent.parent / "V29/deneyler")); import ortak as o
from taraf_normalize_v210 import normalize
kume = {"train": o.satirlar(o.KOK / "10_Veri_Surumleri/E3_FINAL/train.jsonl"), "val": o.oku("val")}
S = {}
for ad, R in kume.items():
    N = [(r, normalize(r["orijinal"])) for r in R]
    S[ad] = {"n": len(R), "durum": Counter(n["durum"] for _, n in N), "neden": Counter(n["neden"] for _, n in N if n["neden"] not in (None, "biz_anlatimi_yok"))}
    if len(sys.argv) > 1 and sys.argv[1] == ad:
        for r, n in N:
            if n["durum"] == "GERI_DONDU": print("GERI", r["id"], n["neden"], n["degisiklikler"][:6])
        import re, difflib
        for r, n in [x for x in N if x[1]["durum"] == "UYGULANDI"][int(sys.argv[2]):int(sys.argv[3])]:
            a, b = r["orijinal"].replace("’", "'").split(), n["metin"].split(); print("#", r["id"])
            for t, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
                if t != "equal": print("   ", " ".join(b[max(0, k - 5):k]), "[", " ".join(a[i:j]), "=>", " ".join(b[k:l]), "]", " ".join(b[l:l + 4]))
print(json.dumps(S, ensure_ascii=False))
