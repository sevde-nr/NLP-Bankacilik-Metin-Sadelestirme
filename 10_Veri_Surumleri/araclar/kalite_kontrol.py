"""v1, v2 duzeltme ve v2 genis surumlerinin kalite kontrolu. Test okunmaz."""
import json, re, statistics as st
from collections import Counter
from ortak import *
from metrikler import atesman
from sayi_normalizasyonu import sayisal_kontrol
SAYI = re.compile(r"\d+(?:[.,]\d+)*")
def sayilar(t): return {s.replace(".", "").replace(",", ".") for s in SAYI.findall(t)}
def ng(t): w = tr_lower(t).split(); return {tuple(w[i:i+3]) for i in range(len(w)-2)}
def jac(a, b): return len(a & b) / max(1, len(a | b))
S = {"v1": {b: g.oku(b) for b in ("train", "val")},
     "v2_duzeltme": {b: oku_jsonl(CIKTI / "v2_duzeltme_oneri" / f"{b}.jsonl") for b in ("train", "val")},
     "v2_genis": {b: oku_jsonl(CIKTI / "v2_genis_oneri" / f"{b}.jsonl") for b in ("train", "val")}}
yeni = oku_jsonl(CIKTI / "yeni_kayit_oneri" / "yeni_kayitlar.jsonl"); yid = {r["id"] for r in yeni}
rapor = {}
for ad, s in S.items():
    rr = {}
    for b, k in s.items():
        sema = [r["id"] for r in k if list(r) != ALANLAR or not r["sade"].strip() or not r["kritik"] or set(r["kritik"]) - set(ONCELIK)]
        kritik_sade = [r["id"] for r in k if sayilar(" ".join(x for l in r["kritik"].values() for x in l)) - sayilar(r["sade"])]
        t, n = tekrar_say(k)
        rr[b] = {"n": len(k), "sema_hatasi": sema, "kritik_sayisi_sadede_yok": kritik_sade,
                 "kritik_tekrar": f"{t}/{n} ({t/n:.0%})", "benzerlik_ort": round(st.mean(vd.benzer(r["orijinal"], r["sade"]) for r in k), 3),
                 "benzerlik_080_ustu": sum(vd.benzer(r["orijinal"], r["sade"]) >= .8 for r in k),
                 "atesman_artis_ort": round(st.mean(atesman(r["sade"]) - atesman(r["orijinal"]) for r in k), 2),
                 "banka": dict(Counter(r["banka"] for r in k)), "kategori": dict(Counter(r["kategori"] for r in k)),
                 "grup_sayisi": len({r["grup"] for r in k})}
    rr["train_val_ortak_grup"] = sorted({r["grup"] for r in s["train"]} & {r["grup"] for r in s["val"]})
    rapor[ad] = rr
# yeni kayitlar: otomatik kontroller ve yakin kopya
u = {r["id"]: uyari(r["orijinal"], r["sade"]) for r in yeni}
ng_y = {r["id"]: ng(r["orijinal"]) for r in yeni}
mevcut = S["v2_duzeltme"]["train"] + S["v2_duzeltme"]["val"]
yakin_mevcut = {r["id"]: round(max(jac(ng_y[r["id"]], ng(m["orijinal"])) for m in mevcut), 3) for r in yeni}
yakin_ic = sorted((a["id"], b["id"], round(jac(ng_y[a["id"]], ng_y[b["id"]]), 3)) for i, a in enumerate(yeni) for b in yeni[i+1:] if jac(ng_y[a["id"]], ng_y[b["id"]]) >= 0.3)
rapor["yeni_kayitlar"] = {
  "n": len(yeni), "uyari_alan": {i: v for i, v in u.items() if v["sayisal_yuksek"] or v["hukuki_sorun"] or v["olumsuzluk_yuksek"]},
  "v2_train_val_ile_max_jaccard": max(yakin_mevcut.values()), "v2_ile_030_ustu": [i for i, v in yakin_mevcut.items() if v >= .3],
  "kendi_icinde_030_ustu": yakin_ic, "val_ile_ortak_grup": sorted({r["grup"] for r in yeni} & {r["grup"] for r in S["v2_duzeltme"]["val"]}),
  "benzerlik": {r["id"]: round(vd.benzer(r["orijinal"], r["sade"]), 2) for r in yeni}}
json.dump(rapor, open(CIKTI / "kalite_raporu.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for ad in S:
    for b in ("train", "val"):
        x = rapor[ad][b]; print(ad, b, {k: (v if not isinstance(v, list) else len(v)) for k, v in x.items() if k not in ("banka", "kategori")})
    print("  ortak grup:", rapor[ad]["train_val_ortak_grup"])
y = rapor["yeni_kayitlar"]; print("YENI uyari:", y["uyari_alan"]); print("YENI max jaccard v2:", y["v2_train_val_ile_max_jaccard"], y["v2_ile_030_ustu"], "| ic:", y["kendi_icinde_030_ustu"])
print("YENI benzerlik:", sorted(y["benzerlik"].values()))
print("kritik_sayisi_sadede_yok v2 train:", rapor["v2_genis"]["train"]["kritik_sayisi_sadede_yok"])
