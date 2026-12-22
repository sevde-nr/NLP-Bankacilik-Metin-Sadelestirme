import sys
from collections import Counter, defaultdict
import ortak as o
from bozma import bozmalar
from taraf_kip_v29 import taraf_kip_kontrolu
from taraf_eylem_kontrolu import taraf_eylem_kontrolu

def olc(ad, goster=0):
    s = {"n": 0, "durum": Counter(), "v28_red": 0, "bozma": defaultdict(lambda: [0, 0, 0, 0])}
    for r in o.oku(ad):
        s["n"] += 1
        a = taraf_kip_kontrolu(r["orijinal"], r["sade"])
        s["durum"][a["durum"]] += 1
        s["v28_red"] += not taraf_eylem_kontrolu(r["orijinal"], r["sade"])["basarili"]
        if goster and a["durum"] == "UYUMSUZ":
            goster -= 1
            print(r["id"], [(u["tur"], u["kaynak"], u["tahmin"]) for u in a["uyarilar"] if u["onem"] == "yuksek"])
        eski = {str(u) for u in a["uyarilar"]}
        for t, m in bozmalar(r["sade"]).items():
            y = taraf_kip_kontrolu(r["orijinal"], m)
            v = s["bozma"][t]
            v[0] += 1
            v[1] += any(str(u) not in eski and u["onem"] == "yuksek" for u in y["uyarilar"])
            v[2] += any(str(u) not in eski for u in y["uyarilar"])
            v[3] += not taraf_eylem_kontrolu(r["orijinal"], m)["basarili"]
    return {"n": s["n"], "referans_durum": dict(s["durum"]), "v28_referans_red": s["v28_red"],
            "bozma [n, v29_yuksek, v29_herhangi, v28]": {k: v for k, v in sorted(s["bozma"].items())}}

if __name__ == "__main__":
    ad = sys.argv[1]
    print(olc(ad, int(sys.argv[2]) if len(sys.argv) > 2 else 0))
    K, D = o.kararlar(), {r["id"]: r["orijinal"] for r in o.oku("val")}
    if ad == "val":
        import json
        c = Counter()
        for m, g in o.pilot().items():
            for i, r in g.items():
                if str(i) in K:
                    try: t = json.loads(r["ham"])["sadelestirilmis_metin"]
                    except Exception: continue
                    a = taraf_kip_kontrolu(D[i], t)
                    c[(K[str(i)][m], a["durum"])] += 1
                    if m in ("e2", "e3"): print(m, i, K[str(i)][m], a["durum"], [(u["tur"], u["onem"][0], u["kaynak"].get("kelime", u["kaynak"]), u["tahmin"].get("kelime", u["tahmin"])) for u in a["uyarilar"]])
        print("pilot (insan, V2.9):", dict(c))
