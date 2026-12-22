"""Nihai metrikler ve rapor tablolari. Uretim yapmaz, test.jsonl acmaz.

A) val (50, GELISTIRME verisi): otomatik metrikler + yapay zeka degerlendirmesi
B) test (48, GECMISTE GORULMUS): yalniz eski kayitli ciktilar; nihai motor testte CALISTIRILMADI
"""
import csv, json, random, statistics as st, sys
from pathlib import Path
B = Path(__file__).resolve().parent; V2 = B.parent; N = B / "nihai"
sys.path[:0] = [str(V2 / "V29/deneyler"), str(B)]
import gpu_val_analiz as g
from bozuk_uretim_v29 import ayristir
AD = "Nihai"
oku = lambda p: json.loads(Path(p).read_text(encoding="utf-8-sig"))


def olc(ids, D, sis):
    k, t, r = ([f(i) for i in ids] for f in (lambda i: D[i]["orijinal"], lambda i: sis[i][0], lambda i: D[i]["sade"]))
    a = g.y.toplu(k, t, r); e = g.v1.etiket_skorlari([sis[i][1] for i in ids], [D[i]["kritik"] for i in ids]); var = [x for x in t if x]
    return {"cikti": len(var), "SARI": a["SARI"], "KBKO": a["KBKO_mikro"], "uydurma_sayi": a["uydurma_sayi"], "baslik_F1": e["baslik_F1"], "madde_chrF": e["madde_chrF"],
            "atesman": st.mean(map(g.v1.atesman, var)), "V1_SARI": st.mean(g.v1.sari(x, y or "", z) for x, y, z in zip(k, t, r)), "baslik_F1_detay": e["baslik_F1_detay"]}


def val():
    ids, S = g.IDS, g.SISTEM; K0 = {int(p.stem): oku(p) for p in (B / "sonuclar/kol_a/K0").glob("*.json")}
    assert len(K0) == 16
    S[AD] = {**S["V2.9"], **{i: g.tas(d["sonuc"]["inceleme_taslagi"]) for i, d in K0.items()}}
    assert all(d["sonuc"]["yontem"] != "YEDEK" for d in g.G.values()), "V2.9'da E2 secilmis"
    R = {s: olc(ids, g.D, S[s]) for s in ("E3_ham", "V2.8", "V2.9", AD)}
    rnd = random.Random(0); orn = [rnd.choices(ids, k=50) for _ in range(2000)]; boot = {}
    ag = {i: sum(map(len, g.D[i]["kritik"].values())) for i in ids}
    tek = {s: {i: g.v1.etiket_skorlari([S[s][i][1]], [g.D[i]["kritik"]])["madde_chrF"] * ag[i] for i in ids} for s in R}
    chrf = lambda x, s: sum(tek[s][i] for i in x) / sum(ag[i] for i in x)
    for b in ("E3_ham", "V2.8"):
        for ad, f in (("SARI", g.sari_hizli), ("madde_chrF", chrf)):
            f0 = sorted(f(x, AD) - f(x, b) for x in orn)
            boot[f"{AD} - {b} {ad}"] = [f(ids, AD) - f(ids, b), f0[50], f0[1949]]
    kol = {k: {i: g.tas(oku(B / f"sonuclar/kol_a/{k}/{i}.json")["sonuc"]["inceleme_taslagi"]) for i in K0} for k in ("K0", "A")}
    return {"n": 50, "veri": "val (gelistirme)", "otomatik": R, "bootstrap_%95": boot,
            "V2.9'dan_farkli_kayit": [i for i in ids if S[AD][i] != S["V2.9"][i]],
            "temel": {"kopya": olc(ids, g.D, {i: (g.D[i]["orijinal"], {}) for i in ids})["SARI"], "atesman_kaynak": st.mean(g.v1.atesman(g.D[i]["orijinal"]) for i in ids), "atesman_referans": st.mean(g.v1.atesman(g.D[i]["sade"]) for i in ids)},
            "kol_a_16": {**{k: {a: b for a, b in olc(sorted(K0), g.D, v).items() if a != "baslik_F1_detay"} for k, v in kol.items()}, "karar": oku(B / "yapay_zeka_degerlendirme/kol_a/karar.json")},
            "sure_sn_K0_16": {"medyan": st.median(d["sure_sn"] for d in K0.values()), "en_uzun": max(d["sure_sn"] for d in K0.values())}}


def yapay_zeka():
    """V2.9 ciktilari puanlandi; nihai motor V2.9'dan yalniz yukarida sayilan kayitta ayrilir."""
    Y = B / "yapay_zeka_degerlendirme"; A = oku(Y / "analiz.json")["sistemler"]; M = oku(Y / "metin_chatgpt_ham.json")["puan"]; E = oku(V2 / "V29/degerlendirme/ANAHTAR_PUANLAMA_BITMEDEN_ACMAYIN/anahtar.json")["eslesme"]
    den = {}
    for e in E:
        if e["sistem"] == "V2.9" and e["metin_kodu"]:
            d = den.setdefault(g.G[e["id"]]["sonuc"]["teknik_durum"], {"n": 0, "agir_hata": 0}); d["n"] += 1; d["agir_hata"] += int(M[e["metin_kodu"]]["Anlam (0-2)"]) == 0
    return {"tur": "Yapay zeka (ChatGPT metin, Claude kritik bilgi); insan degerlendirmesi degildir", "sistemler": A, "teknik_durum_agir_hata": den}


def test():
    d = oku(V2 / "olcum_v28/nihai_degerlendirme/sonuc.json"); C = {}
    for s, r in d.items():
        D = {x["id"]: {"orijinal": x["orijinal"], "sade": x["referans_sade"], "kritik": x["referans_kritik"]} for x in r}
        if s == "C_HIBRIT_V28": sis = {x["id"]: g.tas(x["cikti"]) for x in r}
        else: sis = {x["id"]: ayristir(x["ham_model"]) or (None, None) for x in r}
        C[s] = {k: v for k, v in olc(sorted(D), D, sis).items() if k != "baslik_F1_detay"}
    return {"n": 48, "veri": "test (gecmiste goruldu, bagimsiz kanit degildir)", "not": "Nihai motor bu kumede calistirilmadi.", "sistemler": C}


def main():
    N.mkdir(exist_ok=True); C = {"val": val(), "yapay_zeka_val": yapay_zeka(), "test_gecmis": test()}
    (N / "metrikler.json").write_text(json.dumps(C, ensure_ascii=False, indent=1), encoding="utf-8")
    f = lambda x, n=1: f"{x:.{n}f}".replace(".", ","); V = C["val"]["otomatik"]; Z = C["yapay_zeka_val"]["sistemler"]; T = C["test_gecmis"]["sistemler"]
    sat = lambda d, n: [f"{d['cikti']}/{n}", f(d["SARI"]), f(d["KBKO"], 3), str(d["uydurma_sayi"]), f(d["baslik_F1"], 3), f(d["madde_chrF"], 3), f(d["atesman"])]
    bas = ["Sistem", "Çıktı", "SARI", "KBKO", "Uydurma sayı", "Başlık F1", "Madde chrF", "Ateşman (çıktılar)"]
    tab = {"tablo1_val_otomatik": ("Tablo 1. Otomatik metrikler, 50 val kaydı (geliştirme verisi)", bas, [[{"E3_ham": "E3 ham model", AD: "Nihai motor"}.get(s, s)] + sat(d, 50) for s, d in V.items()]),
           "tablo2_val_yapay_zeka": ("Tablo 2. Yapay zekâ değerlendirmesi, 50 val kaydı (insan değerlendirmesi değildir)", ["Ölçü", "E3 ham model", "V2.8", "V2.9 / Nihai*"],
               [[ad] + [str(h(Z[s])) for s in ("E3_ham", "V2.8", "V2.9")] for ad, h in (("Metin tam doğru", lambda z: z["kabul_kati"]), ("Ağır anlam hatası", lambda z: z["agir_anlam_hatasi"]), ("Çıktı yok", lambda z: z["cikti_yok"]),
                ("Sadelik (1-5, sunulanlar)", lambda z: f(z["sadelik"], 2)), ("Akıcılık (1-5, sunulanlar)", lambda z: f(z["akicilik"], 2)), ("Kritik bilgi: doğru", lambda z: z["kritik"]["dogru_2"]), ("Kritik bilgi: eksiksiz", lambda z: z["kritik"]["tam_2"]), ("Kritik bilgi: doğru ve eksiksiz", lambda z: z["kritik"]["ikisi_de_2"]))]),
           "tablo3_test_gecmis": ("Tablo 3. Geçmişte görülmüş test kümesi, 48 kayıt (nihai motor çalıştırılmadı)", bas, [[{"A_MEVCUT": "V1 modeli", "B_E3": "E3 ham model", "C_HIBRIT_V28": "V2.8"}[s]] + sat(d, 48) for s, d in T.items()])}
    dn = C["yapay_zeka_val"]["teknik_durum_agir_hata"]; ka = C["val"]["kol_a_16"]; kr = ka["karar"]; agir = lambda k: sum(x == 0 for x in kr[k].values())
    tab["tablo4_denetim_durumu"] = ("Tablo 4. Otomatik denetim sonucu ile yapay zekâya göre ağır hata (V2.9, sunulan 44 metin)", ["Denetim sonucu", "Metin", "Ağır hata"], [[{"GECTI": "Sorun bulunmadı", "UYARILI": "Uyarı var"}[k], str(dn[k]["n"]), str(dn[k]["agir_hata"])] for k in ("GECTI", "UYARILI")])
    tab["tablo5_kol_a"] = ("Tablo 5. Taraf normalizasyonu, 16 val kaydı (keşifsel; yapay zekâ okuması)", ["Kol", "Ağır hata", "Çıktı yok", "SARI", "KBKO", "Madde chrF"], [[ad, str(agir(k)), str(kr["ciktisiz_K0_A"][j]), f(ka[k]["SARI"]), f(ka[k]["KBKO"], 3), f(ka[k]["madde_chrF"], 3)] for j, (k, ad) in enumerate((("K0", "K0 (normalizasyon yok)"), ("A", "A (normalizasyon var)")))])
    md = ["# Rapor tabloları", ""]
    for ad, (b, h, r) in tab.items():
        with open(N / f"{ad}.csv", "w", newline="", encoding="utf-8-sig") as w: csv.writer(w, delimiter=";").writerows([h, *r])
        md += [f"**{b}**", "", "| " + " | ".join(h) + " |", "|---" * len(h) + "|", *("| " + " | ".join(x) + " |" for x in r), ""]
    fark = ", ".join(map(str, C["val"]["V2.9'dan_farkli_kayit"]))
    md += [f"\\* Nihai motorun 50 sade metni V2.9 ile aynıdır. Yalnız {fark} numaralı kaydın kritik bilgi listesi farklıdır; yenilenen puanla nihai motorda eksiksiz 37, doğru ve eksiksiz 17'dir. Güncel rapor seti: 08_Akademik_Rapor/METRIKLER.", "",
           "Çıktı yoksa SARI, KBKO ve kritik bilgi ölçüleri kaydı boş çıktı olarak sayar. Tablo 1 ile Tablo 3 farklı veri kümeleridir; birbiriyle karşılaştırılmaz. SARI, EASSE ile karşılaştırılarak doğrulanmadı.", ""]
    (N / "TABLOLAR.md").write_text("\n".join(md), encoding="utf-8"); return C


if __name__ == "__main__":
    C = main(); print((N / "TABLOLAR.md").read_text(encoding="utf-8")); v = C["val"]
    print(json.dumps({k: v[k] for k in ("bootstrap_%95", "V2.9'dan_farkli_kayit", "temel", "kol_a_16", "sure_sn_K0_16")}, ensure_ascii=False)); print(C["yapay_zeka_val"]["teknik_durum_agir_hata"]); print({s: x["V1_SARI"] for s, x in C["test_gecmis"]["sistemler"].items()})
