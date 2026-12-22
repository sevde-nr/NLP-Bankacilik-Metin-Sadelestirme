"""D2 (ayrinti kaybi) ve D4 (kural uyarisi) icin aday kayitlari bulur.

Salt okunur. Yalnizca train ve val okunur. Bulgular oneri degil, incelenecek
isaretlerdir; duzeltme metni insan tarafindan yazilir ve onaylanir.
"""
import json
import re

import gelistirme_pilotu_v25 as g
import veri_denetimi as v
import veri_denetimi_bicim as vb

from sayi_normalizasyonu import sayisal_kontrol, tr_lower

ISTISNA = re.compile(
    r"\w+m[ae]d[ıi]kç[ae]|saklı kal\w*|hariç|dışında|aksi\s+(?:takdirde|halde|hüküm)|"
    r"istisna\w*|olmaksızın|\w+m[ae]ks[ıi]z[ıi]n")
KESIN = re.compile(r"\w+[ae]c[ae]kt[ıi]r\b|\w+[ıiuü]r\b")
YETKI = re.compile(r"\w+[ae]bil(?:ir|ecek)\w*")
ATIF = re.compile(r"\d{3,4}\s+sayılı|\bmadde\s*\d+|\d+\.\s*madde|\b[A-Z]\s*bölüm", re.I)


def isaretler(r):
    o, s = r["orijinal"], r["sade"]
    ol, sl = tr_lower(o), tr_lower(s)
    f = []
    for u in sayisal_kontrol(o, s)["uyarilar"]:
        if u["onem"] == "yuksek":
            f.append("sayi:" + u["tur"])
    if len(ATIF.findall(o)) > len(ATIF.findall(s)):
        f.append("atif_kaybi")
    if len(ISTISNA.findall(ol)) > len(ISTISNA.findall(sl)):
        f.append("istisna_azaldi")
    if vb.SIZ.search(ol) and not vb.SIZ.search(sl):
        f.append("siz_hitabi_kayboldu")
    if (len(YETKI.findall(sl)) > len(YETKI.findall(ol))
            and re.search(r"[ae]c[ae]kt[ıi]r", ol)):
        f.append("kesinlik_yetkiye_donmus_olabilir")
    return f


def main():
    d = json.loads((g.CIKTI / "veri_denetimi.json").read_text("utf-8"))
    sonuc = {}
    for b in ("train", "val"):
        d4 = {int(i) for i in d["supheler"][b]["kayitlar"]}
        for r in g.oku(b):
            f = isaretler(r) if r["id"] <= 100 else []
            if f or r["id"] in d4:
                sonuc[f"{b}:{r['id']}"] = {
                    "D2": f,
                    "D4": d["supheler"][b]["kayitlar"].get(str(r["id"]), [])}
    return sonuc


if __name__ == "__main__":
    s = main()
    print(len(s), sum(bool(x["D2"]) for x in s.values()),
          sum(bool(x["D4"]) for x in s.values()))
    for k, x in s.items():
        print(k, x)
    g.yaz(g.CIKTI / "veri_v2_tarama.json", s)
