"""v2 duzeltme + yeni kayitlar (yalnizca train). Kaynak metin CSV'den aynen alinir."""
import csv, json, sys
from ortak import *
csv.field_size_limit(10**8)
taslak = json.load(open(CIKTI / "araclar" / "yeni_kayit_taslak.json", encoding="utf-8"))       # 1. tur: 32 kayit
taslak2 = json.load(open(CIKTI / "araclar" / "yeni_kayit_taslak_2.json", encoding="utf-8"))    # 2. tur: 68 kayit
assert not set(taslak) & set(taslak2)
tur = {**{g: 1 for g in taslak}, **{g: 2 for g in taslak2}}
taslak = {**taslak, **taslak2}
liste = {}
for f in ("aday_kisa_liste.csv", "aday_kisa_liste_2.csv", "aday_uzun_liste_3.csv"):
    for x in csv.DictReader(open(CIKTI / "yeni_kayit_oneri" / f, encoding="utf-8-sig"), delimiter=";"):
        liste.setdefault(x["genel_aday_id"], x)
yeni, iz = [], []
for gid, d in taslak.items():
    x = liste[gid]
    r = {"id": 10000 + int(gid), "banka": x["banka"], "kategori": x["kategori"], "grup": f"y{gid}",
         "orijinal": x["metin"], "sade": d["sade"], "kritik": d["kritik"]}
    assert list(r) == ALANLAR and set(d["kritik"]) <= set(ONCELIK)
    yeni.append(r)
    iz.append({"id": r["id"], "genel_aday_id": gid, "banka": x["banka"], "kategori": x["kategori"], "belge_adi": x["belge_adi"],
               "kaynak_url": x["kaynak_url"], "oncelik": x.get("oncelik") or x["tum_oncelikler"].split(",")[0], "tur": tur[gid], "tum_oncelikler": x["tum_oncelikler"],
               "etiketli_max_jaccard": x["etiketli_max_jaccard"], "kaynak_sha256": hashlib.sha256(x["metin"].encode()).hexdigest(), "onay": ""})
yeni.sort(key=lambda r: r["id"])
Y = CIKTI / "yeni_kayit_oneri"
yaz_jsonl(Y / "yeni_kayitlar.jsonl", yeni)
with open(Y / "kaynak_izlenebilirlik.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(iz[0]), delimiter=";"); w.writeheader(); w.writerows(sorted(iz, key=lambda z: z["id"]))
v2t = oku_jsonl(CIKTI / "v2_duzeltme_oneri" / "train.jsonl"); v2v = oku_jsonl(CIKTI / "v2_duzeltme_oneri" / "val.jsonl")
assert not {r["id"] for r in yeni} & {r["id"] for r in v2t + v2v}
yaz_jsonl(CIKTI / "v2_genis_oneri" / "train.jsonl", v2t + yeni)
yaz_jsonl(CIKTI / "v2_genis_oneri" / "val.jsonl", v2v)
print("yeni:", len(yeni), "| genis train:", len(v2t) + len(yeni), "| val:", len(v2v))
