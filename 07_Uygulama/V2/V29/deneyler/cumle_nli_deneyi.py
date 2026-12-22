"""Paragraf NLI ile cumle NLI ayirt ediciligi. Esik train'de secilir, val'de olculur.
Kesilirse kaldigi yerden surer (onbellek: NLI_ONBELLEK)."""
import json, os, pickle, random, sys, time
import ortak as o
from bozma import bozmalar
import anlamsal_kontrol as ak
from cumle_nli_v29 import cumle_nli

YOL = os.environ.get("NLI_ONBELLEK", str(o.V29 / "sonuclar/nli_onbellek.pkl"))
C = pickle.load(open(YOL, "rb")) if os.path.exists(YOL) else {}
SINIR = time.time() + float(os.environ.get("SURE", "1e9"))

def kaydet():
    pickle.dump(C, open(YOL + ".t", "wb")); os.replace(YOL + ".t", YOL)

def nli(a, b):
    if (a, b) not in C:
        if time.time() > SINIR:
            kaydet(); print("DEVAM", len(C)); sys.exit(3)
        C[(a, b)] = ak.nli_tahmin(a, b)
    return C[(a, b)]

def skor(k, t):
    i, g = nli(k, t)["skorlar"], nli(t, k)["skorlar"]
    c = cumle_nli(k, t, nli)
    return {"p_destek": i and i["entailment"], "p_kapsama": g and g["entailment"],
            "c_destek": c["destek"], "c_kapsama": c["kapsama"],
            "c_celiski": None if c["celiski"] is None else -c["celiski"]}

def auc(iyi, kotu):
    c = [(a, b) for a in iyi for b in kotu]
    return round(sum((a > b) + .5 * (a == b) for a, b in c) / len(c), 3) if c else None

def ozet(iyi, kotu, esik=None):
    s = {}
    for m in ("p_destek", "p_kapsama", "c_destek", "c_kapsama", "c_celiski"):
        a = [x[m] for x in iyi if x[m] is not None]; b = [x[m] for x in kotu if x[m] is not None]
        s[m] = {"auc": auc(a, b), "olculen": [len(a), len(b)]}
        if esik:
            e = esik[m]; s[m].update(esik=round(e, 4), yanlis_alarm=round(sum(x < e for x in a) / len(a), 3), yakalama=round(sum(x < e for x in b) / len(b), 3))
        else:
            a.sort(); s[m]["esik"] = a[int(.05 * len(a))]
    return s

R = random.Random(0)
def kume(ad, n=None):
    r = o.oku(ad)
    r = R.sample(r, n) if n else r
    iyi, kotu = [], []
    for x in r:
        iyi.append(skor(x["orijinal"], x["sade"]))
        b = bozmalar(x["sade"])
        for t in R.sample(sorted(b), min(2, len(b))):
            kotu.append({**skor(x["orijinal"], b[t]), "tur": t})
    return iyi, kotu

sonuc = {}
a, b = kume("train", 70); sonuc["train"] = ozet(a, b); E = {m: v["esik"] for m, v in sonuc["train"].items()}
a, b = kume("val"); sonuc["val_yapay"] = ozet(a, b, E)
D = {r["id"]: r["orijinal"] for r in o.oku("val")}; K = o.kararlar(); g = {"K": [], "H": []}
for m, p in o.pilot().items():
    for i, r in p.items():
        k = K.get(str(i), {}).get(m)
        if k in g:
            try: t = json.loads(r["ham"])["sadelestirilmis_metin"]
            except Exception: continue
            g[k].append(skor(D[i], t))
sonuc["val_pilot_insan"] = ozet(g["K"], g["H"], E)
kaydet(); o.yaz("cumle_nli_deneyi.json", sonuc)
for k, v in sonuc.items():
    print(k); [print("  ", m, x) for m, x in v.items()]
