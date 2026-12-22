"""Akademik rapor icin butun metrikler. Yalniz KAYITLI ciktilar okunur; uretim ve egitim yok, test.jsonl acilmaz.

Cikti: 08_Akademik_Rapor/METRIKLER/ham/*.json
Anlam ve kritik bilgi puanlari YAPAY ZEKAYA aittir (metin: ChatGPT, kritik: Claude); insan degerlendirmesi degildir.
"""
import json, math, random, statistics as st, sys
from pathlib import Path
B = Path(__file__).resolve().parent
sys.path.insert(0, str(B))
import nihai_metrikler as nm
from nihai_metrikler import V2, ayristir, g, oku
KOK = V2.parent.parent; CIK = KOK / "08_Akademik_Rapor/METRIKLER"; KAT = g.v1.KATEGORILER
Y = B / "yapay_zeka_degerlendirme"
# 273: nihai motorun sade metni V2.9 ile ayni; yalniz kritik bilgi listesi farkli. Kor degildir.
K273 = {"Doğruluk (0-2)": 2, "Tamlık (0-2)": 2, "Yanlış madde sayısı": 0, "Uydurma var mı": "H",
        "Not": "V2.9'da eksik olan kur hükmü eklenmiş; Süre başlığında yer alıyor (referans: Tutar/oran). Diğer maddeler V2.9 puanındaki ölçütle aynı kabul edildi."}


def bol(a, b): return a / b if b else 0.0
def f1(p, r): return bol(2 * p * r, p + r)
def yaz(ad, x):
    p = CIK / "ham" / ad; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(x, ensure_ascii=False, indent=1), encoding="utf-8")


def wilson(k, n, z=1.96):
    if not n: return None
    p = k / n; m = (p + z * z / 2 / n) / (1 + z * z / n); h = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
    return [m - h, m + h]


def sinif(tp, fp, fn, tn):
    p, r = bol(tp, tp + fp), bol(tp, tp + fn)
    return {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "precision": p, "recall": r, "F1": f1(p, r), "accuracy": bol(tp + tn, tp + fp + fn + tn)}


def baslik(sis, D, ids):
    """Kayit x baslik: baslik ciktida var mi / referansta var mi. Maddenin icerik dogrulugunu olcmez."""
    per = {}
    for k in KAT:
        c = [0, 0, 0, 0]
        for i in ids:
            t, r = bool((sis[i][1] or {}).get(k)), bool(D[i]["kritik"].get(k)); c[0 if t and r else 1 if t else 2 if r else 3] += 1
        per[k] = sinif(*c)
    top = [sum(per[k][a] for k in KAT) for a in ("TP", "FP", "FN", "TN")]
    return {"kategori": per, "mikro": sinif(*top), "makro": {m: st.mean(per[k][m] for k in KAT) for m in ("precision", "recall", "F1")}}


def chrf_metin(ids, D, sis):
    from sacrebleu.metrics import CHRF
    return CHRF().corpus_score([sis[i][0] or "" for i in ids], [[D[i]["sade"] for i in ids]]).score


def paket(ids, D, sis):
    o = nm.olc(ids, D, sis); o.pop("baslik_F1_detay"); b = baslik(sis, D, ids)
    assert abs(b["mikro"]["F1"] - o["baslik_F1"]) < 1e-9
    return {"n": len(ids), "cikti_orani": o["cikti"] / len(ids), **o, "metin_chrF": chrf_metin(ids, D, sis), "baslik": b}


def aralik(ids, D, sis, tekrar=2000):
    """Kayit duzeyinde yeniden orneklemeyle mikro/makro F1 araliklari."""
    v = {i: [(bool((sis[i][1] or {}).get(k)), bool(D[i]["kritik"].get(k))) for k in KAT] for i in ids}; r = random.Random(0); mi, ma = [], []
    for _ in range(tekrar):
        c = [[0, 0, 0] for _ in KAT]
        for i in r.choices(ids, k=len(ids)):
            for j, (t, a) in enumerate(v[i]):
                c[j][0] += t and a; c[j][1] += t and not a; c[j][2] += a and not t
        F = lambda x: bol(2 * x[0], 2 * x[0] + x[1] + x[2]); mi.append(F([sum(q) for q in zip(*c)])); ma.append(st.mean(map(F, c)))
    s = lambda x: [sorted(x)[int(tekrar * .025)], sorted(x)[int(tekrar * .975) - 1]]
    return {"mikro_F1": s(mi), "makro_F1": s(ma)}


def degerlendirme():
    """Metin puanlari nihai motora aynen gecer (50 metnin 50'si V2.9 ile ayni); 273'un kritik puani yenilendi."""
    M = oku(Y / "metin_chatgpt_ham.json")["puan"]; K = oku(Y / "kritik_claude.json")["puan"]; E = oku(V2 / "V29/degerlendirme/ANAHTAR_PUANLAMA_BITMEDEN_ACMAYIN/anahtar.json")["eslesme"]
    P = {}
    for e in E: P.setdefault(e["sistem"], {})[e["id"]] = (M.get(e["metin_kodu"]), K.get(e["kritik_kodu"])) if e["cikti_var"] else (None, None)
    P["Nihai"] = {**P["V2.9"], 273: (P["V2.9"][273][0], K273)}
    boy = ("Taraf", "Yetki", "Yükümlülük", "Koşul", "İstisna", "Sayısal bilgi"); S = {}
    for s, d in P.items():
        m = [x[0] for x in d.values()]; k = [x[1] for x in d.values() if x[1]]; var = [x for x in m if x]; a = [int(x["Anlam (0-2)"]) for x in var]
        kati = sum(int(x["Anlam (0-2)"]) == 2 and not any(x[b] == "H" for b in boy) for x in var); ag = a.count(0); q = lambda alan, v: sum(int(x[alan]) == v for x in k)
        S[s] = {"n": len(m), "sunulan": len(var), "tam_dogru": kati, "accuracy_tum": kati / len(m), "accuracy_ga95": wilson(kati, len(m)), "accuracy_sunulan": bol(kati, len(var)),
                "agir_hata": ag, "agir_hata_orani_tum": ag / len(m), "agir_hata_orani_sunulan": bol(ag, len(var)), "agir_hata_sunulan_ga95": wilson(ag, len(var)),
                "boyut_hatasi": {b: sum(x[b] == "H" for x in var) for b in boy}, "sadelik": st.mean(int(x["Sadelik (1-5)"]) for x in var), "akicilik": st.mean(int(x["Akıcılık (1-5)"]) for x in var),
                "kritik": {"puanlanan": len(k), "dogru": q("Doğruluk (0-2)", 2), "eksiksiz": q("Tamlık (0-2)", 2), "ikisi": sum(int(x["Doğruluk (0-2)"]) == 2 == int(x["Tamlık (0-2)"]) for x in k),
                           "dogruluk_dagilimi": {v: q("Doğruluk (0-2)", v) for v in (0, 1, 2)}, "tamlik_dagilimi": {v: q("Tamlık (0-2)", v) for v in (0, 1, 2)},
                           "uydurma": sum(x["Uydurma var mı"] == "E" for x in k), "yanlis_madde": sum(int(x["Yanlış madde sayısı"]) for x in k)}}
    return S, P


def denetim(P):
    """Olumlu sinif = agir anlam hatasi (ChatGPT okumasi). Isaret = denetimin uyarisi veya reddi."""
    def tab(kayit, isaret):
        c = [0, 0, 0, 0]
        for ag, d in kayit: c[(0 if ag else 1) if isaret(d) else (2 if ag else 3)] += 1
        s = sinif(*c); tp, fp, fn, tn = c
        return {**s, "ozgulluk": bol(tn, tn + fp), "dengeli_accuracy": (s["recall"] + bol(tn, tn + fp)) / 2, "recall_ga95": wilson(tp, tp + fn), "ozgulluk_ga95": wilson(tn, tn + fp)}
    ag = lambda s, i: int(P[s][i][0]["Anlam (0-2)"]) == 0
    ham = [(ag("E3_ham", i), g.G[i]["sonuc"]["aday_raporlari"][0]) for i in g.IDS if P["E3_ham"][i][0]]
    son = [(ag("V2.9", i), {"teknik_durum": g.G[i]["sonuc"]["teknik_durum"]}) for i in g.IDS if P["V2.9"][i][0]]
    mod = {}
    for m in ("sayisal", "hukuki", "olumsuzluk", "taraf_kip", "anlamsal", "uretim"):
        t = lambda r: any(x.split("/")[0] == m for x in r["red_nedenleri"] + r["uyarilar"]); mod[m] = tab(ham, t)
    return {"etiket": "ChatGPT okumasi (yapay zeka)", "E3_ilk_uretim_49": {"uyari_veya_red": tab(ham, lambda r: r["teknik_durum"] != "GECTI"), "yalniz_red": tab(ham, lambda r: r["teknik_durum"] == "KALDI")},
            "nihai_sunulan_44": {"uyari": tab(son, lambda r: r["teknik_durum"] == "UYARILI")}, "modul_E3_ilk_uretim": mod}


def pilot(D):
    """15 val pilot kaydi: V1 modeli, E1, E2, E3 ayni istem, ayni ayar, ayni referans."""
    h = g.o.pilot(); K = oku(g.o.E3 / "e3_karsilastirma.json")["ozet"]; ids = sorted(map(int, g.o.kararlar())); S = {}
    for m in g.o.MODELLER: S[m] = {i: ayristir(h[m][i]["ham"]) or (None, None) for i in ids}
    for v in ("26", "27", "28"):
        x = oku(g.o.E3 / f"hibrit_v{v}_pilot/sonuc.json"); S[f"V2.{v[1]}"] = {r["id"]: g.tas(r["sonuc"]["inceleme_taslagi"]) for r in x}
    S["Nihai"] = {i: g.SISTEM["Nihai"][i] for i in ids}; C = {}
    for s, d in S.items():
        assert sorted(d) == ids, s
        C[s] = {**paket(ids, D, d), "kopya": sum(d[i][0] is not None and d[i][0].strip() == D[i]["orijinal"].strip() for i in ids)}
        if s in K: C[s]["anlam_korunan_yz"] = K[s]["K"]
    b = lambda m: [r for r in h[m].values()]
    return {"idler": ids, "okuyucu": "ChatGPT (4 model birlikte)", "sistemler": C, "uretim": {m: {"kayit": len(b(m)), "toplu_boyut": 4, "tepe_gpu_gb": max(r["gpu_peak_gb"] for r in b(m)), "ort_token": st.mean(r["token_sayisi"] for r in b(m)), "ort_sn_kayit": st.mean(r["sure_sn"] for r in b(m))} for m in h}}


def kayip():
    C = {"yerel": {}, "egitim": {}}
    for m in g.o.MODELLER:
        x = oku(g.o.E3 / f"kayip_{m}.json"); C["yerel"][m] = {v: {a: x[v]["nf4_fp16"][a] for a in ("val_loss", "token_dogrulugu", "gpu_peak_gb", "sure_sn")} for v in ("v1", "v2")}
    N = KOK / "05_Nihai_Sonuclar"
    for ad, p in (("V1", N / "nlp_sonuclar_tum (1)/sonuclar_3b/egitim_log_tam.json"), ("E1", N / "E1_qlora_3b_20261218_144624/indirilen/egitim_log_e1.json"), ("E2", N / "E2_qlora_3b_20261219_165258/indirilen/egitim_log_e2.json"), ("E3", N / "E3_qlora_3b_20261221_171324/indirilen/egitim_log_e3.json")):
        L = oku(p); t = [(r["epoch"], r["loss"]) for r in L if "loss" in r]; e = [(round(r["epoch"]), r["eval_loss"]) for r in L if "eval_loss" in r]
        C["egitim"][ad] = {"adim": len(t), "egitim_adim": t, "val_epoch": e, "egitim_epoch_ort": [[k, st.mean(l for q, l in t if k - 1 < q <= k + 1e-9)] for k, _ in e], "secilen_epoch": min(e, key=lambda x: x[1])[0]}
    return C


def sure():
    """Tek kayitlik kosular. V2.9'da ilk uretimi toplu pilottan alinan kayitlarin toplam suresi ilk uretimi icermez; bunlar disarida kalir."""
    R, dis, pil = [], [], set(g.o.pilot()["e3"])
    for i in g.IDS:
        p = B / f"sonuclar/kol_a/K0/{i}.json"
        if p.exists(): d = oku(p); a = d["sonuc"]["adaylar"]; kos = "K0"
        elif i in pil: dis.append(i); continue
        else: d = g.G[i]; a = d["adaylar"]; kos = "V2.9"
        s = [x.get("sure_sn") or 0 for x in a]; e2 = sum(x for x, y in zip(s, a) if y["yontem"] == "YEDEK"); assert d["sure_sn"] >= sum(s) - .5, i
        # E2 uretimi nihai motorda yok; suresi dusulur. E2 adayinin denetim suresi ayrilamadigi icin iceride kalir (ust sinir).
        R.append({"id": i, "kosu": kos, "toplam": d["sure_sn"] - e2, "uretim": sum(s) - e2, "ilk_uretim": s[0], "denetim_ve_diger": d["sure_sn"] - sum(s), "deneme": sum(y["yontem"] != "YEDEK" for y in a), "e2_dusulen": e2, "ilk_token": a[0].get("token_sayisi")})
    q = lambda k: (lambda x: {"ortanca": st.median(x), "ortalama": st.mean(x), "p90": x[math.ceil(.9 * len(x)) - 1], "en_uzun": x[-1]})(sorted(r[k] for r in R))
    return {"n": len(R), "disarida": dis, "ozet": {k: q(k) for k in ("toplam", "uretim", "denetim_ve_diger")}, "ilk_uretim_token_sn": sum(r["ilk_token"] for r in R) / sum(r["ilk_uretim"] for r in R), "tek_deneme": sum(r["deneme"] == 1 for r in R), "kayitlar": R}


def kayit_tablosu(P):
    import csv
    p = CIK / "ham/kayit_bazinda_val.csv"; A = ("Anlam (0-2)", "Taraf", "Yetki", "Yükümlülük", "Koşul", "İstisna", "Sayısal bilgi", "Sadelik (1-5)", "Akıcılık (1-5)"); C = ("Doğruluk (0-2)", "Tamlık (0-2)", "Yanlış madde sayısı", "Uydurma var mı")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(["id", "sistem", "cikti", "teknik_durum", *(f"metin: {a}" for a in A), *(f"kritik: {a}" for a in C)])
        for s in P:
            for i, (m, k) in sorted(P[s].items()): w.writerow([i, s, "var" if m else "yok", g.G[i]["sonuc"]["teknik_durum"] if s in ("V2.9", "Nihai") else "", *((m or {}).get(a, "") for a in A), *((k or {}).get(a, "") for a in C)])


def main():
    v = nm.val(); D, S, ids = g.D, g.SISTEM, g.IDS
    assert all(S["Nihai"][i][0] == S["V2.9"][i][0] for i in ids), "Nihai metinler V2.9'dan farkli"
    V = {s: {**paket(ids, D, S[s]), "ga95": aralik(ids, D, S[s])} for s in ("E3_ham", "V2.8", "V2.9", "Nihai")}
    v2 = {r["id"]: {"orijinal": r["orijinal"], "sade": r["sade"], "kritik": r["kritik"]} for r in g.o.satirlar(KOK / "10_Veri_Surumleri/E3_FINAL/val.jsonl")}
    duy = {"farkli_kayit": sum(any(D[i][a] != v2[i][a] for a in ("orijinal", "sade", "kritik")) for i in ids), **{s: {a: b for a, b in paket(ids, v2, S[s]).items() if a in ("SARI", "KBKO", "baslik_F1", "madde_chrF")} for s in ("E3_ham", "Nihai")}}
    yaz("val_otomatik.json", {"veri": "val, 50 kayit (gelistirme verisi)", "sistemler": V, "bootstrap_%95": v["bootstrap_%95"], "temel": v["temel"], "duzeltilmis_val_ile_duyarlilik": duy})
    YZ, P = degerlendirme(); yaz("val_yapay_zeka.json", {"UYARI": "Yapay zeka degerlendirmesi; insan degerlendirmesi degildir", "sistemler": YZ, "kayit_273": K273}); yaz("denetim_basarisi.json", denetim(P)); kayit_tablosu(P)
    yaz("pilot_15.json", pilot(D)); yaz("kayip.json", kayip()); yaz("sure.json", sure())
    d = oku(V2 / "olcum_v28/nihai_degerlendirme/sonuc.json"); T = {}
    for s, r in d.items():
        X = {x["id"]: {"orijinal": x["orijinal"], "sade": x["referans_sade"], "kritik": x["referans_kritik"]} for x in r}
        T[s] = paket(sorted(X), X, {x["id"]: g.tas(x["cikti"]) if s == "C_HIBRIT_V28" else ayristir(x["ham_model"]) or (None, None) for x in r})
    W = KOK / "05_Nihai_Sonuclar/nlp_sonuclar_tum (1)/sonuclar_3b"
    yaz("test_gecmis.json", {"UYARI": "Gecmiste gorulmus test (48); bagimsiz kanit degil. Nihai motor calistirilmadi.", "V2_sureci": T, "V1_kayitli_metrikler": {a: oku(W / f"{a}_metrikler.json") for a in ("baseline_fewshot", "egri_25", "egri_50", "egri_75", "lora_finetune", "lora_anlam_koruma")}})
    return V, YZ


if __name__ == "__main__":
    main(); o = lambda a: oku(CIK / "ham" / a); f = lambda x: round(x, 3) if isinstance(x, float) else {k: f(v) for k, v in x.items()} if isinstance(x, dict) else [f(v) for v in x] if isinstance(x, list) else x
    v = o("val_otomatik.json")
    for s, d in v["sistemler"].items(): print(s, f(d))
    print("duyarlilik", f(v["duzeltilmis_val_ile_duyarlilik"])); print("YZ", f(o("val_yapay_zeka.json")["sistemler"])); print("DENETIM", f(o("denetim_basarisi.json")))
    p = o("pilot_15.json"); print("PILOT", f({s: {k: x for k, x in d.items() if k != "baslik"} | {"P": d["baslik"]["mikro"]["precision"], "R": d["baslik"]["mikro"]["recall"], "makroF1": d["baslik"]["makro"]["F1"]} for s, d in p["sistemler"].items()}), f(p["uretim"]))
    k = o("kayip.json"); print("KAYIP", f(k["yerel"]), {a: f([x["val_epoch"], x["egitim_epoch_ort"], x["secilen_epoch"], x["adim"]]) for a, x in k["egitim"].items()})
    print("TEST", f({s: {k: x for k, x in d.items() if k != "baslik"} for s, d in o("test_gecmis.json")["V2_sureci"].items()}))
    s = o("sure.json"); print("SURE", f({k: v for k, v in s.items() if k != "kayitlar"}))
