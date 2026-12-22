"""Veri v2 (yalnizca duzeltme) ONERISI. v1 dosyalari salt okunur; test okunmaz."""
import copy, csv, json
from ortak import *

ONCE = v1_sha()
OZEL = {  # 2026-12-18 hitap kip denetimi (hitap_kip_denetimi.json), onerilen secenekler
    ("train", 56): ("Kambiyo Gider Vergisi sizin tarafınızdan ödenmelidir.", "Kambiyo Gider Vergisini sizin ödemeniz gerekir.", "hitap_kip_56_secenek_A"),
    ("train", 31): ("Hesabı vadeden önce kapatırsanız", "Hesap vadeden önce kapatılırsa", "hitap_taraf_31"),
}
oneri = list(csv.DictReader(open(V2K / "olcum_v25" / "veri_v2_oneriler_v2.csv", encoding="utf-8-sig"), delimiter=";"))
d5 = json.load(open(CIKTI / "araclar" / "d5_yeniden_yazim.json", encoding="utf-8"))
kayit, sonuc = [], {}
for b in ("train", "val"):
    v1 = g.oku(b); v2 = copy.deepcopy(v1); by = {r["id"]: r for r in v2}
    def log(r, alan, eski, yeni, kural, kaynak):
        kayit.append({"bolme": b, "id": r["id"], "alan": alan, "kural": kural, "kaynak": kaynak,
                      "eski": eski if isinstance(eski, str) else json.dumps(eski, ensure_ascii=False),
                      "yeni": yeni if isinstance(yeni, str) else json.dumps(yeni, ensure_ascii=False), "onay": ""})
    # 1) D1/D2/D4/hitap onerileri (birlesik metin varsa o)
    satir = {}
    for x in oneri:
        if x["bolme"] != b or not (x["birlesik_referans"] or x["onerilen_referans"]):
            continue
        satir.setdefault((int(x["id"]), x["alan"]), []).append(x)
    for (i, alan), xs in satir.items():
        r = by[i]
        x = next((y for y in xs if y["birlesik_referans"]), xs[0])
        yeni = x["birlesik_referans"] or x["onerilen_referans"]
        if alan == "sade":
            assert x["mevcut_referans"] == r["sade"] or x["birlesik_referans"], (b, i, "mevcut referans farkli")
            ozel = OZEL.get((b, i))
            if ozel:
                assert yeni.count(ozel[0]) == 1, (b, i); yeni = yeni.replace(*ozel[:2])
            log(r, "sade", r["sade"], yeni, "+".join(sorted({y["kalem"] + ":" + y["tur"] for y in xs})) + (("+" + ozel[2]) if ozel else ""), "veri_v2_oneriler_v2.csv#" + ",".join(y["oneri_no"] for y in xs))
            r["sade"] = yeni
        else:
            yk = json.loads(yeni); log(r, "kritik", r["kritik"], yk, x["kalem"] + ":" + x["tur"], "veri_v2_oneriler_v2.csv#" + x["oneri_no"]); r["kritik"] = yk
    # 2) D5 yeniden sadelestirme
    for k, d in d5.items():
        bb, i = k.split(":")
        if bb != b: continue
        r = by[int(i)]
        log(r, "sade", r["sade"], d["sade"], "D5:yeniden_sadelestirme", "d5_yeniden_yazim.json"); r["sade"] = d["sade"]
        if "kritik" in d:
            log(r, "kritik", r["kritik"], d["kritik"], "D5:kritik_duzeltme", "d5_yeniden_yazim.json"); r["kritik"] = d["kritik"]
        for bas, sil in d.get("kritik_sil", {}).items():
            yk = copy.deepcopy(r["kritik"]); yk[bas] = [x for x in yk[bas] if x not in sil]; yk = {a: l for a, l in yk.items() if l}
            assert yk != r["kritik"], (k, "silinecek bulunamadi")
            log(r, "kritik", r["kritik"], yk, "D5:kritik_ters_kosul", "d5_yeniden_yazim.json"); r["kritik"] = yk
    # 2b) Kritik bilgide ters yazilmis istisna (elle)
    for k, d in json.load(open(CIKTI / "araclar" / "kritik_duzeltme.json", encoding="utf-8")).items():
        bb, i = k.split(":")
        if bb != b: continue
        r = by[int(i)]; log(r, "kritik", r["kritik"], d["kritik"], "D4:kritik_ters_istisna", "kritik_duzeltme.json"); r["kritik"] = d["kritik"]
    # 3) D3 guvenli tekrar temizligi
    d3 = 0
    for r in v2:
        yk, sil = d3_tekrar_temizle(r["kritik"])
        if sil:
            log(r, "kritik", r["kritik"], yk, "D3:kapsanan_tekrar_silme", f"{len(sil)} bilgi"); r["kritik"] = yk; d3 += len(sil)
    for r in v2: assert list(r) == ALANLAR, (b, r["id"])
    yaz_jsonl(CIKTI / "v2_duzeltme_oneri" / f"{b}.jsonl", v2)
    t1, n1 = tekrar_say(v1); t2, n2 = tekrar_say(v2)
    sonuc[b] = {"kayit": len(v2), "degisen_kayit": len({k["id"] for k in kayit if k["bolme"] == b}),
                "d3_silinen_bilgi": d3, "kritik_tekrar_v1": f"{t1}/{n1}", "kritik_tekrar_v2": f"{t2}/{n2}",
                "benzerlik_080_ustu_v1": sum(vd.benzer(r["orijinal"], r["sade"]) >= .8 for r in v1),
                "benzerlik_080_ustu_v2": sum(vd.benzer(r["orijinal"], r["sade"]) >= .8 for r in v2)}
with open(CIKTI / "v2_duzeltme_oneri" / "degisiklik_kaydi.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(kayit[0]), delimiter=";"); w.writeheader(); w.writerows(kayit)
assert v1_sha() == ONCE, "v1 dosyalari degisti!"
sonuc["v1_sha256"] = ONCE; sonuc["degisiklik_satiri"] = len(kayit)
from collections import Counter
sonuc["kurala_gore"] = dict(Counter(k["kural"].split("+")[0].split(":")[0] for k in kayit))
json.dump(sonuc, open(CIKTI / "v2_duzeltme_oneri" / "ozet.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(sonuc, ensure_ascii=False, indent=1))
