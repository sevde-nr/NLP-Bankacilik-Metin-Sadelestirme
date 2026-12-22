"""Egitim verisinin salt okunur denetimi.

Test kumesinde yalnizca butunluk ve sizinti kontrol edilir; icerik bulgusu
uretilmez. Hicbir veri degistirilmez.
"""
import csv
import difflib
import itertools
import json
import re
import statistics as st
import unicodedata

from collections import Counter

import gelistirme_pilotu_v25 as g

from hukuki_kontrol import hukuki_kontrol
from kategori_kontrolu import KATEGORILER, kategori_kontrolu
from olumsuzluk_kontrolu import olumsuzluk_kontrolu
from sayi_normalizasyonu import sayisal_kontrol, tr_lower

ALANLAR = ["id", "banka", "kategori", "grup", "orijinal", "sade", "kritik"]


def ham_oku(ad):
    with open(g.VERI / f"{ad}.jsonl", encoding="utf-8") as f:
        return [json.loads(s) for s in f if s.strip()]


def uclu(m):
    k = re.findall(r"\w+", tr_lower(m))
    return {tuple(k[i:i + 3]) for i in range(len(k) - 2)}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


def benzer(a, b):
    return difflib.SequenceMatcher(
        None, tr_lower(a).split(), tr_lower(b).split()).ratio()


def butunluk(kayitlar):
    h = []
    for r in kayitlar:
        if list(r) != ALANLAR:
            h.append((r.get("id"), "sema"))
            continue
        if not r["orijinal"].strip() or not r["sade"].strip():
            h.append((r["id"], "bos_metin"))
        if set(r["kritik"]) - set(KATEGORILER):
            h.append((r["id"], "bilinmeyen_baslik"))
        if not any(r["kritik"].values()):
            h.append((r["id"], "kritik_bos"))
        for v in r["kritik"].values():
            if not isinstance(v, list) or any(
                    not isinstance(x, str) or not x.strip() for x in v):
                h.append((r["id"], "kritik_tip"))
        tum = json.dumps(r, ensure_ascii=False)
        if "\ufffd" in tum or re.search(r"Ã|Ä±|ÅŸ", tum):
            h.append((r["id"], "kodlama"))
        if unicodedata.normalize("NFC", tum) != tum:
            h.append((r["id"], "nfc_degil"))
    for i, n in Counter(r["id"] for r in kayitlar).items():
        if n > 1:
            h.append((i, "yinelenen_id"))
    return h


def icerik(r):
    """Supheli isaretler; hicbiri tek basina hata kaniti degildir."""
    o, s = r["orijinal"], r["sade"]
    ol, sl = tr_lower(o), tr_lower(s)
    f = {}
    f["kopya"] = benzer(o, s) >= 0.95
    f["kaynak_yarim"] = not re.search(r"[.!?:;)\"”]\s*$", o)
    f["kaynak_soru_basligi"] = bool(re.search(r"\?\s*$", o))
    f["sade_yarim"] = not re.search(r"[.!?)\"”]\s*$", s)
    f["sade_cok_kisa"] = len(s) < 0.5 * len(o)
    f["sayisal"] = any(
        u["onem"] == "yuksek" for u in sayisal_kontrol(o, s)["uyarilar"])
    h = hukuki_kontrol(o, s)
    f["hukuki_celiski"] = bool(h["celiskiler"])
    f["taraf_eylem"] = not h["taraf_eylem"]["basarili"]
    f["mantiksal_baglac"] = not h["mantiksal_baglac"]["basarili"]
    f["olumsuzluk"] = any(u["onem"] == "yuksek" for u in
                          olumsuzluk_kontrolu(o, s)["uyarilar"])
    f["istisna_kaybi"] = bool(
        re.search(r"\w+m[ae]d[ıi]kç[ae]|saklı kalmak|hariç|dışında|aksi ", ol)
        and not re.search(
            r"\w+m[ae]d[ıi]kç[ae]|saklı|hariç|dışında|aksi|\w+m[ae]zs[ae]|"
            r"başka|sürece|ayrı|\w+m[ae]m[ıi]şs[ae]|yoksa|değilse", sl))
    f["kesin_yetkiye"] = bool(
        re.search(r"[ae]c[ae]kt[ıi]r", ol)
        and not re.search(r"[ae]bil", ol) and re.search(r"[ae]bil[ıi]r", sl))
    k = kategori_kontrolu(o, {"sadelestirilmis_metin": s,
                              "kritik_bilgiler": r["kritik"]})
    f["kritik_hatali"] = k["karar"] == "HATALI"
    f["kritik_kaynakta_olmayan_sayi"] = bool(k["sayisal_supheler"])
    t = [tr_lower(b).strip(" .") for v in r["kritik"].values() for b in v]
    f["kritik_birebir_tekrar"] = len(t) != len(set(t))
    return {a for a, b in f.items() if b}


def main():
    V = {b: ham_oku(b) for b in ("train", "val", "test")}
    rapor = {"butunluk": {b: butunluk(v) for b, v in V.items()}}

    with open(g.VERI / "split_listesi.csv", encoding="utf-8-sig") as f:
        s = list(csv.DictReader(f))
    rapor["split_listesi"] = {"sutunlar": list(s[0]), "satir": len(s)}

    gr = {b: {r["grup"] for r in v} for b, v in V.items()}
    rapor["ortak_grup"] = {f"{a}-{b}": sorted(gr[a] & gr[b])
                           for a, b in itertools.combinations(gr, 2)}

    tum = [(b, r["id"], uclu(r["orijinal"])) for b, v in V.items() for r in v]
    cift = [(a[0], a[1], b[0], b[1], round(j, 2))
            for a, b in itertools.combinations(tum, 2)
            if (j := jaccard(a[2], b[2])) >= 0.5]
    rapor["yakin_benzer"] = {
        "olcut": "uc kelimelik dizi Jaccard >= 0.50",
        "bolmeler_arasi": [c for c in cift if c[0] != c[2]],
        "bolme_ici": [c for c in cift if c[0] == c[2]]}

    rapor["dagilim"] = {}
    for b in ("train", "val"):
        v = V[b]
        rapor["dagilim"][b] = {
            "n": len(v), "banka": Counter(r["banka"] for r in v),
            "kategori": Counter(r["kategori"] for r in v),
            "baslik_dolu": Counter(
                k for r in v for k, x in r["kritik"].items() if x),
            "grup": len({r["grup"] for r in v}),
            "uzunluk_medyan_maks": [
                st.median(len(r["orijinal"]) for r in v),
                max(len(r["orijinal"]) for r in v)],
            "benzerlik_ort": round(st.mean(
                benzer(r["orijinal"], r["sade"]) for r in v), 3)}

    rapor["supheler"] = {}
    for b in ("train", "val"):
        x = {r["id"]: sorted(icerik(r)) for r in V[b]}
        rapor["supheler"][b] = {
            "sayilar": Counter(i for a in x.values() for i in a),
            "supheli_kayit": sum(bool(a) for a in x.values()),
            "kayitlar": {i: a for i, a in x.items() if a}}
    return rapor


if __name__ == "__main__":
    r = main()
    for k in ("butunluk", "split_listesi", "ortak_grup", "yakin_benzer",
              "dagilim"):
        print(k, json.dumps(r[k], ensure_ascii=False))
    for b, x in r["supheler"].items():
        print(b, x["supheli_kayit"], json.dumps(x["sayilar"], ensure_ascii=False))
        ters = {}
        for i, a in x["kayitlar"].items():
            for y in a:
                ters.setdefault(y, []).append(i)
        for y, i in ters.items():
            print("  ", y, i[:45])
    g.yaz(g.CIKTI / "veri_denetimi.json", r)
