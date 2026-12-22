import ortak as o
from collections import Counter
import kritik_kural_olcum as kk
from kritik_v29 import kural_cikar, birlestir, madde_sorunlari
from hibrit_v26.kritik_cikar import kritik_cikar
sys_path = o.sys.path.insert(0, str(o.VERI))
import metrikler as m

def ozet(t, g):
    s = m.etiket_skorlari(t, g)
    return {k: round(s[k], 3) for k in ("baslik_P", "baslik_R", "baslik_F1", "madde_chrF")}
S = {}
for ad in ("train", "val"):
    R = o.oku(ad); g = [r["kritik"] for r in R]
    S[ad + "_kural_v27"] = ozet([kritik_cikar(r["orijinal"])["kritik_bilgiler"] for r in R], g)
    S[ad + "_kural_v29"] = ozet([kural_cikar(r["orijinal"]) for r in R], g)
    n = c = 0; ned = Counter()
    for r in R:
        for k, L in r["kritik"].items():
            for x in L:
                n += 1; q = madde_sorunlari(r["orijinal"], k, x); c += bool(q); ned.update(q)
    S[ad + "_referans_yanlis_atma"] = [c, n, dict(ned)]
D = {r["id"]: r for r in o.oku("val")}
for a, p in o.pilot().items():
    ids = sorted(i for i in p if i in D); g = [D[i]["kritik"] for i in ids]
    h = [m.cikti_ayristir(p[i]["ham"])[1] for i in ids]
    b = [birlestir(D[i]["orijinal"], x) for i, x in zip(ids, h)]
    S["val16_" + a] = {"once": ozet(h, g), "v29": ozet([x["kritik_bilgiler"] for x in b], g),
        "yalniz_onarma": ozet([{k: [y["madde"] for y in x["kaynaklar"] if y["baslik"] == k and y["koken"] == "model"] for k in g[0].keys() | set(m.KATEGORILER)} for x in b], g),
        "atilan": sum(len(x["atilan"]) for x in b), "model_madde": sum(len(v) for x in h if x for v in x.values() if isinstance(v, list)),
        "neden": dict(Counter(n for x in b for y in x["atilan"] for n in y["neden"]))}
o.yaz("kritik_olcum.json", S)
for k, v in S.items(): print(k, v)
for x in (birlestir(D[i]["orijinal"], m.cikti_ayristir(o.pilot()["e3"][i]["ham"])[1]) for i in sorted(o.pilot()["e3"])):
    for y in x["atilan"]: print("ATILAN", y)
