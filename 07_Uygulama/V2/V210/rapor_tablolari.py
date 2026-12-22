"""METRIKLER/ham dosyalarindan rapor tablolari (CSV + TABLOLAR.md). Yeni hesap yapmaz."""
import csv, json
from pathlib import Path
M = Path(__file__).resolve().parents[3] / "08_Akademik_Rapor/METRIKLER"
o = lambda a: json.loads((M / "ham" / a).read_text(encoding="utf-8"))
f = lambda x, n=3: "—" if x is None else f"{x:.{n}f}".replace(".", ",")
yz = lambda x: f(100 * x, 1)
ar = lambda a, n=3, k=1: f"[{f(k * a[0], n)}; {f(k * a[1], n)}]"
AD = {"E3_ham": "E3 ham model", "V2.8": "V2.8", "Nihai": "Nihai motor", "mevcut": "V1 modeli", "e1": "E1", "e2": "E2", "e3": "E3", "V2.6": "V2.6", "V2.7": "V2.7", "A_MEVCUT": "V1 modeli", "B_E3": "E3 ham model", "C_HIBRIT_V28": "V2.8"}
KAT = {"islem": "İşlem", "kosul": "Koşul", "sure": "Süre", "tutar_oran": "Tutar/oran", "yukumluluk": "Yükümlülük", "hak_yetki": "Hak/yetki", "kisitlama_yasak": "Kısıtlama/yasak", "sonuc": "Sonuç"}
T = []


def tablo(ad, baslik, h, r, not_=""): T.append((f"tablo{len(T) + 1:02d}_{ad}", f"Tablo {len(T) + 1}. {baslik}", h, r, not_))


def main():
    V, Z, D, P, K, S, B, G = o("val_otomatik.json"), o("val_yapay_zeka.json")["sistemler"], o("denetim_basarisi.json"), o("pilot_15.json"), o("kayip.json"), o("sure.json"), o("bertscore.json"), o("test_gecmis.json")
    v = V["sistemler"]; s3 = ("E3_ham", "V2.8", "Nihai"); n50 = lambda k: f"{k}/50 (%{yz(k / 50)})"; b = lambda s: v[s]["baslik"]
    A = (("Çıktı üretme oranı", lambda s: n50(v[s]["cikti"])), ("Accuracy: tam anlam doğruluğu (YZ)", lambda s: n50(Z[s]["tam_dogru"])), ("Accuracy %95 aralık (%)", lambda s: ar(Z[s]["accuracy_ga95"], 1, 100)), ("Ağır anlam hatası, tüm kayıtlar (YZ)", lambda s: n50(Z[s]["agir_hata"])),
         ("Ağır anlam hatası, sunulan metinler (YZ)", lambda s: f"{Z[s]['agir_hata']}/{Z[s]['sunulan']} (%{yz(Z[s]['agir_hata_orani_sunulan'])})"), ("SARI", lambda s: f(v[s]["SARI"], 1)), ("BERTScore F1, yerel uyarlama (tüm / sunulan)", lambda s: f"{f(B['val'][s]['tum'])} / {f(B['val'][s]['sunulan'])}"),
         ("chrF, sade metin", lambda s: f(v[s]["metin_chrF"], 1)), ("KBKO (mikro)", lambda s: f(v[s]["KBKO"])), ("Uydurma sayı içeren çıktı", lambda s: str(v[s]["uydurma_sayi"])), ("Kritik başlık: precision (mikro)", lambda s: f(b(s)["mikro"]["precision"])), ("Kritik başlık: recall (mikro)", lambda s: f(b(s)["mikro"]["recall"])),
         ("Kritik başlık: F1 (mikro)", lambda s: f"{f(b(s)['mikro']['F1'])} {ar(v[s]['ga95']['mikro_F1'])}"), ("Kritik başlık: F1 (makro)", lambda s: f"{f(b(s)['makro']['F1'])} {ar(v[s]['ga95']['makro_F1'])}"), ("Kritik madde chrF (0-1)", lambda s: f(v[s]["madde_chrF"])),
         ("Kritik bilgi doğru (YZ)", lambda s: n50(Z[s]["kritik"]["dogru"])), ("Kritik bilgi eksiksiz (YZ)", lambda s: n50(Z[s]["kritik"]["eksiksiz"])), ("Kritik bilgi doğru ve eksiksiz (YZ)", lambda s: n50(Z[s]["kritik"]["ikisi"])), ("Sadelik / akıcılık, 1-5 (YZ, sunulan)", lambda s: f"{f(Z[s]['sadelik'], 2)} / {f(Z[s]['akicilik'], 2)}"))
    tablo("genel_val", "Genel sonuçlar, 50 val kaydı (geliştirme verisi)", ["Ölçü", *(AD[s] for s in s3)], [[a, *(h(s) for s in s3)] for a, h in A],
          f"YZ: yapay zekâ değerlendirmesi (metin ChatGPT, kritik bilgi Claude); insan değerlendirmesi değildir. Çıktı yoksa kayıt başarısız veya 0 sayılır. Kaynağın aynen kopyası SARI {f(V['temel']['kopya'], 1)} ve BERTScore {f(B['val']['kaynak_kopyasi']['tum'])} alır; BERTScore kopyayı bütün sistemlerin üstünde veya onlara yakın puanladığı için sadeleştirme kalitesini ayırt etmez. V2.8 ağır hata yapmadan yalnız 15 metin sunar; bunlar neredeyse hiç sadeleşmemiştir (sadelik 1,07).")
    for s in ("Nihai", "E3_ham"):
        d = b(s); kr = lambda ad, x: [ad, *(str(x[c]) for c in ("TP", "FP", "FN", "TN")), *(f(x[c]) for c in ("precision", "recall", "F1", "accuracy"))]
        tablo(f"kategori_{s.lower()}", f"Kritik bilgi başlıkları, {AD[s]}, 50 val kaydı", ["Başlık", "TP", "FP", "FN", "TN", "Precision", "Recall", "F1", "Accuracy"], [*(kr(KAT[k], d["kategori"][k]) for k in KAT), kr("Mikro (toplam)", d["mikro"]), ["Makro (ortalama)", "", "", "", "", *(f(d["makro"][c]) for c in ("precision", "recall", "F1")), ""]],
              "Birim: kayıt × başlık (50 × 8 = 400 karar). Başlığın çıktıda ve referansta bulunup bulunmadığı karşılaştırılır; maddenin içerik doğruluğunu ölçmez. TN'ler nedeniyle accuracy tek başına yorumlanmaz.")
    dn = lambda ad, x: [ad, *(str(x[c]) for c in ("TP", "FP", "FN", "TN")), f(x["precision"]), f"{f(x['recall'])} {ar(x['recall_ga95'], 2)}", f(x["F1"]), f"{f(x['ozgulluk'])} {ar(x['ozgulluk_ga95'], 2)}", f(x["dengeli_accuracy"])]
    MOD = {"sayisal": "Sayısal", "hukuki": "Hukuki", "olumsuzluk": "Olumsuzluk", "taraf_kip": "Taraf ve kip", "anlamsal": "Anlamsal (NLI)"}
    tablo("denetim", "Otomatik denetimin ağır anlam hatasını bulma başarısı", ["Karar", "TP", "FP", "FN", "TN", "Precision", "Recall [%95]", "F1", "Özgüllük [%95]", "Dengeli accuracy"],
          [dn("E3 ilk üretimi (49): uyarı veya ret", D["E3_ilk_uretim_49"]["uyari_veya_red"]), dn("E3 ilk üretimi (49): yalnız ret", D["E3_ilk_uretim_49"]["yalniz_red"]), dn("Nihai motorun sunduğu metin (44): uyarı", D["nihai_sunulan_44"]["uyari"]), *(dn(f"Tek modül, E3 ilk üretimi: {MOD[m]}", D["modul_E3_ilk_uretim"][m]) for m in MOD)],
          "Olumlu sınıf ağır anlam hatasıdır; etiket ChatGPT okumasıdır (yapay zekâ). Dengeli accuracy 0,5 rastgele karar düzeyidir. Üçüncü satır, ret edilen metinler çıkarıldıktan sonra kalan kümedir.")
    p = P["sistemler"]
    tablo("pilot_15", "E1, E2, E3 ve motor sürümleri, aynı 15 val pilot kaydı", ["Sistem", "Çıktı", "Anlam korunan (YZ)", "SARI", "BERTScore (sunulan)", "chrF", "KBKO", "F1 mikro", "F1 makro", "Madde chrF", "Aynen kopya"],
          [[AD[s], f"{d['cikti']}/15", f"{d['anlam_korunan_yz']}/15" if "anlam_korunan_yz" in d else "—", f(d["SARI"], 1), f(B["pilot"][s]["sunulan"]), f(d["metin_chrF"], 1), f(d["KBKO"]), f(d["baslik"]["mikro"]["F1"]), f(d["baslik"]["makro"]["F1"]), f(d["madde_chrF"]), str(d["kopya"])] for s, d in p.items()],
          "V1, E1, E2 ve E3 ham model çıktısıdır (aynı istem ve üretim ayarı). V2.6-Nihai, E3 çıktısını işleyen motorlardır. Anlam puanı dört ham modelin birlikte okunduğu tek ChatGPT okumasıdır; motorlar o okumada yoktur. Ölçüt bütün çıktıyı (kritik bilgi dahil) kapsar; Tablo 1'deki accuracy ile karşılaştırılmaz. 15 kayıtta 1 kayıt 6,7 puandır; fark üstünlük kanıtı değildir.")
    E = {"mevcut": ("V1", 231), "e1": ("E1", 231), "e2": ("E2", 331), "e3": ("E3", 530)}; r = []
    for m, (ad, n) in E.items():
        e = K["egitim"][ad]; q = K["yerel"][m]; i = e["secilen_epoch"] - 1; r.append([ad, str(n), str(e["adim"]), str(e["secilen_epoch"]), f(e["egitim_epoch_ort"][i][1]), f(e["val_epoch"][i][1]), f(q["v1"]["val_loss"]), f(q["v2"]["val_loss"]), f(q["v1"]["token_dogrulugu"])])
    tablo("kayip", "Eğitim ve doğrulama kaybı", ["Model", "Eğitim kaydı", "Adım", "Seçilen epoch", "Eğitim kaybı (epoch ort.)", "Eğitim ortamındaki val kaybı", "Yerel val kaybı, özgün val", "Yerel val kaybı, düzeltilmiş val", "Token doğruluğu, özgün val"], r,
          "Eğitim ortamındaki val kayıpları doğrudan karşılaştırılmaz: V1 ve E1 özgün val, E2 ve E3 düzeltilmiş val ile ölçüldü; V1 farklı eğitim kurulumundan gelir. Yerel sütunlarda dört model aynı veri ve ayarla (NF4, fp16) ölçüldü ve karşılaştırılabilir. Token doğruluğu öğretmen zorlamalıdır; metin doğruluğu değildir.")
    z = S["ozet"]; u = P["uretim"]
    tablo("sure_bellek", "İşlem süresi ve GPU belleği (RTX 3050, 6 GB)", ["Ölçüm", "Değer"], [[f"Nihai akış, toplam süre ({S['n']} kayıt): ortanca / ortalama / p90 / en uzun", " / ".join(f(z["toplam"][a], 0) for a in ("ortanca", "ortalama", "p90", "en_uzun")) + " sn"], ["Metin üretimi: ortanca / p90", f"{f(z['uretim']['ortanca'], 0)} / {f(z['uretim']['p90'], 0)} sn"], ["Denetim ve diğer (NLI CPU'da): ortanca / p90", f"{f(z['denetim_ve_diger']['ortanca'], 0)} / {f(z['denetim_ve_diger']['p90'], 0)} sn"],
           ["Tek denemede biten kayıt", f"{S['tek_deneme']}/{S['n']}"], ["İlk üretim hızı", f"{f(S['ilk_uretim_token_sn'], 1)} belirteç/sn"], ["Tepe GPU belleği, ham model pilotu (4'lü toplu üretim)", f"{f(u['e3']['tepe_gpu_gb'], 2)} GB"], ["Tepe GPU belleği, kayıp ölçümü", f"{f(K['yerel']['e3']['v1']['gpu_peak_gb'], 2)} GB"], ["Tepe GPU belleği, nihai motor", "ölçülmedi"]],
          f"Süreler 16 K0 ve 25 V2.9 koşusundandır. {len(S['disarida'])} kayıt ilk üretimini eski toplu pilottan aldığı için dışarıda kaldı. V2.9 sürelerinden E2 üretimi düşüldü; E2 adayının denetim süresi ayrılamadığından değerler üst sınırdır. İlk kayıtlarda model yükleme payı bulunabilir.")
    tablo("test_gecmis", "Geçmişte görülmüş test kümesi, 48 kayıt: V2 sürecinde üretilen çıktılar", ["Sistem", "Çıktı", "SARI", "BERTScore (sunulan)", "chrF", "KBKO", "F1 mikro", "F1 makro", "Madde chrF"], [[AD[s], f"{d['cikti']}/48", f(d["SARI"], 1), f(B["test"][s]["sunulan"]), f(d["metin_chrF"], 1), f(d["KBKO"]), f(d["baslik"]["mikro"]["F1"]), f(d["baslik"]["makro"]["F1"]), f(d["madde_chrF"])] for s, d in G["V2_sureci"].items()],
          "Bağımsız kanıt değildir. Nihai motor bu kümede çalıştırılmadı.")
    W = {"baseline_fewshot": "Eğitimsiz, birkaç örnekli", "egri_25": "V1 LoRA, verinin %25'i", "egri_50": "V1 LoRA, verinin %50'si", "egri_75": "V1 LoRA, verinin %75'i", "lora_finetune": "V1 LoRA, tüm veri", "lora_anlam_koruma": "V1 LoRA + anlam koruma"}
    tablo("v1_kayitli", "V1 deneylerinin kayıtlı metrikleri, aynı 48 test kaydı", ["Sistem", "Geçerli JSON", "SARI (V1 tanımı)", "BERTScore (mBERT)", "KBKO (kayıt ort.)", "F1 mikro", "Madde chrF"], [[W[a], f(d["json_gecerlilik"]), f(d["SARI"], 1), f(d["BERTScore_F1"]), f(d["KBKO"]), f(d["baslik_F1"]), f(d["madde_chrF"])] for a, d in G["V1_kayitli_metrikler"].items()],
          "Dosyadan okundu, yeniden hesaplanmadı. SARI kayıt ortalaması, KBKO kayıt ortalaması ve BERTScore farklı modelle hesaplandığı için önceki tablolarla yan yana konmaz.")
    k0 = list(csv.reader(open(Path(__file__).resolve().parent / "nihai/tablo5_kol_a.csv", encoding="utf-8-sig"), delimiter=";")); tablo("kol_a", "Taraf normalizasyonu, 16 val kaydı (keşifsel; ağır hata Claude okuması)", k0[0], k0[1:], "Bu okuma Tablo 1'deki ChatGPT okumasından ayrıdır; ağır hata sayıları birleştirilmez.")
    tablo("karsilastirilabilirlik", "Hangi sonuçlar birbiriyle karşılaştırılabilir", ["Küme", "İçerdiği sistemler", "Durum"], [["50 val", "E3 ham, V2.8, V2.9, Nihai", "Karşılaştırılabilir (geliştirme verisi)"], ["15 val pilot", "V1, E1, E2, E3 ham; V2.6-Nihai", "Karşılaştırılabilir; çok küçük örneklem"], ["Yerel val kaybı", "V1, E1, E2, E3", "Karşılaştırılabilir"], ["Eğitim ortamı val kaybı", "V1, E1 / E2, E3", "Gruplar arası karşılaştırılamaz (val sürümü farklı)"], ["48 test, V2 süreci", "V1, E3 ham, V2.8", "Kendi içinde karşılaştırılabilir; test daha önce görüldü"], ["48 test, V1 kayıtları", "Eğitimsiz, V1 LoRA türleri", "Kendi içinde karşılaştırılabilir; metrik tanımları farklı"], ["16 val, kol A", "K0, A", "Kendi içinde karşılaştırılabilir; ayrı okuyucu"], ["val ile test", "—", "Karşılaştırılamaz (farklı kayıtlar)"]])
    tablo("hesaplanamayan", "Hesaplanamayan metrikler ve nedenleri", ["Metrik", "Neden"], [["İnsan değerlendirmesine dayalı accuracy, kappa", "İnsan puanı yok; kapsam dışı bırakıldı"], ["Nihai motorun bağımsız test sonucu", "Görülmemiş test verisi yok; mevcut testte de çalıştırılmadı"], ["E1 ve E2 için 50 kayıtlık accuracy, F1, SARI", "Yalnız 16 pilot kaydında çıktı üretilmiş; yeni üretim yapılmadı"], ["V2.6 ve V2.7 için anlam doğruluğu", "Karşılaştırılabilir okuma puanı kaydedilmemiş"], ["V2 çıktıları için standart BERTScore (mBERT)", "bert-base-multilingual-cased proje önbelleğinde yok; indirilmedi. Yerine projedeki mDeBERTa ile yerel uyarlama verildi"], ["Madde düzeyinde TP, FP, FN", "Çıktı ve referans maddeleri arasında elle eşleme yok; başlık düzeyi, madde chrF ve YZ puanı kullanıldı"], ["Nihai motorun tepe GPU belleği", "Koşu sırasında kaydedilmemiş; yalnız ham model ölçümleri var"], ["Eğitim süresi ve eğitim GPU belleği", "Eğitim günlüklerinde kayıt yok"], ["Standart araçla doğrulanmış SARI", "Yerel uygulama EASSE ile karşılaştırılmadı"]])
    (M / "tablolar").mkdir(exist_ok=True); md = ["# Akademik rapor tabloları", "", "Bütün değerler `ham/` klasöründeki dosyalardan üretilir. Yapay zekâ değerlendirmeleri (YZ) insan değerlendirmesi değildir.", ""]
    for ad, bas, h, r, n in T:
        with open(M / "tablolar" / f"{ad}.csv", "w", newline="", encoding="utf-8-sig") as w: csv.writer(w, delimiter=";").writerows([h, *r])
        md += [f"**{bas}**", "", "| " + " | ".join(h) + " |", "|" + "---|" * len(h), *("| " + " | ".join(x) + " |" for x in r), ""] + ([f"*{n}*", ""] if n else [])
    (M / "TABLOLAR.md").write_text("\n".join(md), encoding="utf-8")


if __name__ == "__main__": main(); print((M / "TABLOLAR.md").read_text(encoding="utf-8"))
