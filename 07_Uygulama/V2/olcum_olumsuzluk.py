"""Olumsuzluk kontrolunun olcumu (train/val; test.jsonl acilmaz).

Yanlis alarm: referans sade metinlerde verilen uyari orani. Referans da
hatali olabilir; uyarilar ayrica elle okunmalidir.
Yakalama: referans sade metinde tek bir eylemin yonu kuralla cevrilir.
Yapay orneklerdir; gercek model hatalarindaki basariyi gostermez.
"""

import json
import re

from datetime import datetime

import gelistirme_pilotu_v25 as g

from hukuki_kontrol import hukuki_kontrol
from olumsuzluk_kontrolu import olumsuzluk_kontrolu
from sayi_normalizasyonu import tr_lower


def _ek(kelime, a, e):
    unluler = re.findall(r"[aeıioöuü]", tr_lower(kelime))
    return a if unluler and unluler[-1] in "aıou" else e


# (ad, desen, yeni bicim). Kontroldeki desenlerden ayri yazildi.
CEVIRMELER = [
    ("-maz > -ir", r"(\w+[ln])m[ae]z(?=\W|$)",
     lambda m: m[1] + _ek(m[1], "ır", "ir")),
    ("-mayacaktir > -acaktir", r"(\w+)m[ae]y([ae]c[ae]kt[ıi]r)",
     lambda m: m[1] + m[2]),
    ("-mamis > -mis", r"(\w+)m[ae](m[ıi]ş\w*)", lambda m: m[1] + m[2]),
    ("-mamali > -mali", r"(\w+)m[ae](m[ae]l[ıi]\w*)", lambda m: m[1] + m[2]),
    ("-mazsa > -irsa", r"(\w+[ln])m[ae]z(s[ae]\w*)",
     lambda m: m[1] + _ek(m[1], "ır", "ir") + m[2]),
    ("-memesi > -mesi", r"(\w+)m[ae](m[ae]s[ıi]\w*)", lambda m: m[1] + m[2]),
    ("-ilir > -ilmez", r"(\w+[ıiuü](?<!bi)[ln])[ıiuü]r(?=\W|$)",
     lambda m: m[1] + _ek(m[1], "maz", "mez")),
    ("-ilirse > -ilmezse", r"(\w+[ıiuü](?<!bi)[ln])[ıiuü]r(s[ae]\w*)",
     lambda m: m[1] + _ek(m[1], "maz", "mez") + m[2]),
    ("-mali > -mamali", r"(\w+)(m[ae]l[ıi]s[ıi]n[ıi]z|m[ae]l[ıi]d[ıi]r)",
     lambda m: m[1] + _ek(m[1], "ma", "me") + m[2]),
    ("-ilmesi halinde > -ilmemesi", r"(\w+[ıiuü][ln])(m[ae]s[ıi])(?= halinde)",
     lambda m: m[1] + _ek(m[1], "ma", "me") + m[2])
]


def yuksek(u):
    return any(x["onem"] == "yuksek" for x in u)


def olc(bolme):
    kayitlar = g.oku(bolme)
    fa, fa_bilgi, bilgi = [], 0, 0
    tur = {}

    for r in kayitlar:
        u = olumsuzluk_kontrolu(r["orijinal"], r["sade"])["uyarilar"]
        if u:
            fa.append({"id": r["id"], "yuksek": yuksek(u), "uyarilar": u})

        for v in r["kritik"].values():
            for b in v:
                bilgi += 1
                fa_bilgi += yuksek(
                    olumsuzluk_kontrolu(r["orijinal"], b)["uyarilar"])

        eski0 = hukuki_kontrol(r["orijinal"], r["sade"])
        anahtar0 = {u_["tahmin"] for u_ in u}

        for ad, desen, yeni in CEVIRMELER:
            e = re.search(desen, r["sade"])
            if not e:
                continue
            bozuk = r["sade"][:e.start()] + yeni(e) + r["sade"][e.end():]
            s = tur.setdefault(ad, {
                "ornek": 0, "eski_yeni_red_nedeni": 0, "eski_yeni_uyari": 0,
                "yeni_yuksek": 0, "yeni_herhangi": 0})
            s["ornek"] += 1

            # Eski kontrolde yalnizca bozmanin ekledigi bulgular sayilir.
            h = hukuki_kontrol(r["orijinal"], bozuk)
            s["eski_yeni_red_nedeni"] += (
                len(h["celiskiler"]) > len(eski0["celiskiler"])
                or (eski0["taraf_eylem"]["basarili"]
                    and not h["taraf_eylem"]["basarili"]))
            s["eski_yeni_uyari"] += (
                h["eksik"] != eski0["eksik"] or h["yeni"] != eski0["yeni"])

            b = [x for x in olumsuzluk_kontrolu(
                r["orijinal"], bozuk)["uyarilar"]
                if x["tahmin"] not in anahtar0]
            s["yeni_yuksek"] += yuksek(b)
            s["yeni_herhangi"] += bool(b)

    toplam = {k: sum(s[k] for s in tur.values())
              for k in next(iter(tur.values()))}

    return {
        "kayit": len(kayitlar),
        "referans_yuksek_uyari": sum(x["yuksek"] for x in fa),
        "referans_herhangi_uyari": len(fa),
        "kritik_bilgi": bilgi, "kritik_bilgi_yuksek_uyari": fa_bilgi,
        "yapay_toplam": toplam, "yapay_turler": tur, "uyarilar": fa
    }


if __name__ == "__main__":
    import sys
    r = {b: olc(b) for b in (sys.argv[1:] or ["train", "val"])}
    for b, o in r.items():
        print(b, json.dumps({k: v for k, v in o.items() if k != "uyarilar"},
                            ensure_ascii=False, indent=1))
        for x in o["uyarilar"]:
            print(x["id"], [(u["onem"], u["kaynak"], "->", u["tahmin"])
                            for u in x["uyarilar"]])
    g.yaz(g.CIKTI / f"olumsuzluk_olcumu_{datetime.now():%H%M%S}.json", r)
