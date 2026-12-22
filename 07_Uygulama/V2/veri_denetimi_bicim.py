"""Train/val referanslarinda bicim tutarliligi ve kritik bilgi tekrari."""
import itertools
import re
import statistics as st

import gelistirme_pilotu_v25 as g
import veri_denetimi as v

from kategori_kontrolu import icerik_kokleri, kelime_listesi
from metrikler import atesman
from sayi_normalizasyonu import tr_lower

SIZ = re.compile(r"\bsiz\w*|\w+[ıiuü]n[ıiuü]z\b|\w+[ae]bilirsiniz|\w+m[ae]l[ıi]s[ıi]n[ıi]z|tarafını")
KANUN = re.compile(r"\b\d{4}\s+sayılı", re.I)


def kok(b):
    return frozenset(icerik_kokleri(kelime_listesi(tr_lower(b))))


def satir(r):
    b = [(k, kok(x)) for k, l in r["kritik"].items() for x in l]
    tekrar = {i for (i, (a, x)), (j, (c, y)) in
              itertools.combinations(enumerate(b), 2)
              if a != c and x and y
              and len(x & y) / min(len(x), len(y)) >= 0.8 for i in (i, j)}
    ks = sum(len(x) for l in r["kritik"].values() for x in l)
    o, s = tr_lower(r["orijinal"]), tr_lower(r["sade"])
    return {
        "id": r["id"], "benzerlik": v.benzer(r["orijinal"], r["sade"]),
        "atesman_artis": atesman(r["sade"]) - atesman(r["orijinal"]),
        "kaynak_siz": bool(SIZ.search(o)), "sade_siz": bool(SIZ.search(s)),
        "kanun_no_kaybi": len(KANUN.findall(o)) > len(KANUN.findall(s)),
        "kanun_no_var": bool(KANUN.search(o)),
        "bilgi": len(b), "tekrar_bilgi": len(tekrar),
        "kritik_sade_orani": ks / len(r["sade"])
    }


def ozet(x):
    m = lambda a: round(st.mean(y[a] for y in x), 2)
    siz = [y for y in x if y["kaynak_siz"]]
    kn = [y for y in x if y["kanun_no_var"]]
    return {
        "n": len(x), "benzerlik": m("benzerlik"),
        "atesman_artis": m("atesman_artis"),
        "benzerlik_0.80_ustu": sum(y["benzerlik"] >= .8 for y in x),
        "kaynak_siz": len(siz),
        "bunlardan_sade_siz": sum(y["sade_siz"] for y in siz),
        "kanun_no_var": len(kn),
        "kanun_no_kaybi": sum(y["kanun_no_kaybi"] for y in kn),
        "bilgi": sum(y["bilgi"] for y in x),
        "baska_baslikta_tekrar": sum(y["tekrar_bilgi"] for y in x),
        "kritik_sade_uzunluk_orani": m("kritik_sade_orani")
    }


if __name__ == "__main__":
    r = {}
    for b in ("train", "val"):
        x = [satir(k) for k in g.oku(b)]
        r[b] = {"tum": ozet(x)}
        for a in range(0, 350, 50):
            d = [y for y in x if a < y["id"] <= a + 50]
            if d:
                r[b][f"id {a + 1}-{a + 50}"] = ozet(d)
        for k, o in r[b].items():
            print(b, k, o)
    g.yaz(g.CIKTI / "veri_denetimi_bicim.json", r)
