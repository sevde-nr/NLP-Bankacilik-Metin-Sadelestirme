"""E3 yeni kayitlarini olusturur ve mevcut kontrollerle denetler. Kontrol mantigi degistirilmez; yalnizca
07_Uygulama/V2 modulleri cagrilir. E2_FINAL salt okunur. Test kumesi okunmaz.
Kullanim: python e3_uret_kontrol.py <son_grup_no>   (1..4; o gruba kadarki tum taslaklar islenir)"""
import csv, hashlib, json, re, sys, statistics as st, shutil
from collections import Counter
from pathlib import Path
B = Path(__file__).resolve().parents[2]; E3 = B / "E3_ONERI"
sys.path.insert(0, str(B / "araclar"))
from ortak import tr_lower, oku_jsonl, yaz_jsonl, ONCELIK, ALANLAR, vd, vb
from metrikler import atesman
from sayi_normalizasyonu import sayisal_kontrol
from hukuki_kontrol import hukuki_kontrol
from olumsuzluk_kontrolu import olumsuzluk_kontrolu
from kategori_kontrolu import kategori_uyumu
csv.field_size_limit(10**8)
SON = int(sys.argv[1])
SAYI = re.compile(r"\d+(?:[.,]\d+)*")
def sayilar(t): return {s.replace(".", "").replace(",", ".") for s in SAYI.findall(t)}
def ng(t): w = tr_lower(t).split(); return {tuple(w[i:i+3]) for i in range(len(w)-2)}
def jac(a, b): return len(a & b) / max(1, len(a | b))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
E2 = B / "E2_FINAL"
E2_SHA = {l.split()[1]: l.split()[0] for l in (E2 / "SHA256SUMS.txt").read_text().splitlines() if l.strip()}
for f, h in E2_SHA.items(): assert sha(E2 / f) == h, f"E2_FINAL degismis: {f}"
T, V = oku_jsonl(E2 / "train.jsonl"), oku_jsonl(E2 / "val.jsonl")
havuz = {x["genel_aday_id"]: x for x in csv.DictReader(open(E3 / "aday_havuzu_e3.csv", encoding="utf-8-sig"), delimiter=";")}
atama = json.load(open(E3 / "gruplar" / "grup_atama.json", encoding="utf-8"))   # gid -> [grup_no, E3 hedef grubu]
taslak = {}
for n in range(1, SON + 1):
    d = json.load(open(E3 / "gruplar" / f"grup{n}_taslak.json", encoding="utf-8"))
    assert not set(d) & set(taslak); taslak.update(d)
    assert all(atama[g][0] == n for g in d), n
    for v in d.values(): v.pop("_", None)
eski_id, eski_grup = {r["id"] for r in T + V}, {r["grup"] for r in T + V}
yeni = []
for gid, d in taslak.items():
    x = havuz[gid]
    r = {"id": 10000 + int(gid), "banka": x["banka"], "kategori": x["kategori"], "grup": f"y{gid}",
         "orijinal": x["metin"], "sade": d["sade"], "kritik": d["kritik"]}
    if d.get("kaynak_on_ek_sil"):  # yalnizca sayfa ust bilgisi (adres/MERSIS) kaldirilir; hukum metni degismez
        assert x["metin"].startswith(d["kaynak_on_ek_sil"]), gid
        r["orijinal"] = x["metin"][len(d["kaynak_on_ek_sil"]):].strip()
    assert list(r) == ALANLAR and set(r["kritik"]) <= set(ONCELIK) and all(r["kritik"].values())
    assert r["id"] not in eski_id and r["grup"] not in eski_grup
    yeni.append(r)
yeni.sort(key=lambda r: r["id"])
# --- kayit bazli kontroller ---
TVng = [(r["id"], ng(r["orijinal"])) for r in T + V]
satirlar, uyari = [], []
for r in yeni:
    o, s = r["orijinal"], r["sade"]; i = r["id"]
    def u(tur, ayrinti): uyari.append({"id": i, "grup_no": atama[str(i - 10000)][0], "tur": tur, "ayrinti": ayrinti})
    for w in sayisal_kontrol(o, s)["uyarilar"]:
        if w["onem"] == "yuksek": u("sayisal", json.dumps({k: v for k, v in w.items() if k != "onem"}, ensure_ascii=False))
    h = hukuki_kontrol(o, s)
    if not h["basarili"]:
        ay = {k: h.get(k) for k in ("eksik", "yeni", "celiskiler", "kisi_uyumsuzluklari") if h.get(k)}
        if ay: u("hukuki", json.dumps(ay, ensure_ascii=False))
        if not h["taraf_eylem"]["basarili"]: u("taraf_eylem", json.dumps(h["taraf_eylem"]["uyumsuzluklar"], ensure_ascii=False)[:600])
        if not h["mantiksal_baglac"]["basarili"]: u("mantiksal_baglac", json.dumps({k: v for k, v in h["mantiksal_baglac"].items() if k not in ("kaynak_kayitlar", "tahmin_kayitlar")}, ensure_ascii=False)[:600])
    for w in olumsuzluk_kontrolu(o, s)["uyarilar"]:
        if w["onem"] == "yuksek": u("olumsuzluk", json.dumps(w, ensure_ascii=False)[:400])
    for b, l in r["kritik"].items():
        for x in l:
            ku = kategori_uyumu(b, x)
            if ku["uyumlu"] is False: u("kritik_kategori", f"{b}: {x} -> {ku}")
    eksik_sayi = sayilar(" ".join(x for l in r["kritik"].values() for x in l)) - sayilar(s)
    if eksik_sayi: u("kritik_sayisi_sadede_yok", str(sorted(eksik_sayi)))
    vs = vb.satir(r)
    if vs["kaynak_siz"] != vs["sade_siz"]: u("hitap", f"kaynak_siz={vs['kaynak_siz']} sade_siz={vs['sade_siz']}")
    if vs["kanun_no_kaybi"]: u("kanun_no_kaybi", "")
    bz = vd.benzer(o, s)
    if bz >= 0.80: u("kaynaga_cok_yakin", f"{bz:.2f}")
    a = ng(o); jm = max(((jac(a, m), j) for j, m in TVng), default=(0, None))
    if jm[0] >= 0.30: u("e2_ile_yakin", f"{jm[1]}: {jm[0]:.3f}")
    satirlar.append({"id": i, "benzerlik": round(bz, 3), "atesman_artis": round(atesman(s) - atesman(o), 2),
                     "e2_max_jaccard": round(jm[0], 3), "e2_en_yakin_id": jm[1], "kritik_bilgi": vs["bilgi"], "kritik_tekrar": vs["tekrar_bilgi"]})
ic = []
for x in range(len(yeni)):
    for y in range(x + 1, len(yeni)):
        j = jac(ng(yeni[x]["orijinal"]), ng(yeni[y]["orijinal"]))
        if j >= 0.30: ic.append((yeni[x]["id"], yeni[y]["id"], round(j, 3)))
for a, b_, j in ic: uyari.append({"id": a, "grup_no": atama[str(a - 10000)][0], "tur": "yeni_kayitlar_arasi_yakin", "ayrinti": f"{b_}: {j}"})
# --- ciktilar ---
yaz_jsonl(E3 / "yeni_kayitlar.jsonl", yeni)
yaz_jsonl(E3 / "train.jsonl", T + yeni)
shutil.copyfile(E2 / "val.jsonl", E3 / "val.jsonl")
with open(E3 / "kaynak_izlenebilirlik.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["id", "grup", "grup_no", "e3_hedef_grubu", "genel_aday_id", "banka", "kategori", "belge_adi", "dosya_adi", "sayfa", "kaynak_url", "aday_gruplari", "kaynak_sha256", "onay"])
    for r in yeni:
        g = str(r["id"] - 10000); x = havuz[g]
        w.writerow([r["id"], r["grup"], atama[g][0], atama[g][1], g, x["banka"], x["kategori"], x["belge_adi"], x["dosya_adi"],
                    "kaynakta yok", x["kaynak_url"], x["gruplar"], hashlib.sha256(x["metin"].encode()).hexdigest(), ""])
with open(E3 / "otomatik_uyarilar.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["id", "grup_no", "tur", "ayrinti"], delimiter=";"); w.writeheader(); w.writerows(uyari)
tt, tn = sum(s_["kritik_tekrar"] for s_ in satirlar), sum(s_["kritik_bilgi"] for s_ in satirlar)
rapor = {"e2_final_sha_dogrulandi": True, "son_grup": SON, "yeni_n": len(yeni), "train_n": len(T) + len(yeni), "val_n": len(V),
         "uyari_sayisi": dict(Counter(x["tur"] for x in uyari)), "uyari_alan_kayit": len({x["id"] for x in uyari}),
         "benzerlik": {"min": min(s_["benzerlik"] for s_ in satirlar), "max": max(s_["benzerlik"] for s_ in satirlar), "ort": round(st.mean(s_["benzerlik"] for s_ in satirlar), 3)},
         "atesman_artis_ort": round(st.mean(s_["atesman_artis"] for s_ in satirlar), 2),
         "kritik_tekrar": f"{tt}/{tn} ({tt/max(1,tn):.0%})", "e2_max_jaccard": max(s_["e2_max_jaccard"] for s_ in satirlar),
         "yeni_ic_030_ustu": ic, "id_grup_cakismasi": 0,
         "banka": dict(Counter(r["banka"] for r in yeni)), "kategori": dict(Counter(r["kategori"] for r in yeni)),
         "e3_hedef_grubu": dict(Counter(atama[str(r["id"] - 10000)][1] for r in yeni)),
         "kayitlar": satirlar}
json.dump(rapor, open(E3 / f"kalite_raporu_grup{SON}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in rapor.items() if k != "kayitlar"}, ensure_ascii=False))
