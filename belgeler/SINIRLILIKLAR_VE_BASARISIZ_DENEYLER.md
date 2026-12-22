# Sınırlılıklar ve başarısız deneyler

Sınırlılık listesi: `07_Uygulama/V2/V210/TESLIM.md`.

## Denenip seçilmeyen veya ölçütü geçemeyen yöntemler

| Deney | Sonuç | Kanıt |
|---|---|---|
| Tekrar cezasını kaldırma (8 val) | Anlamı korunan 1/8 -> 2/8; ana neden değil | yerel okuma kaydı (depoda yok) |
| 8 bit quantization (8 val) | 3/8 (NF4 2/8), 2,4 kat yavaş | yerel okuma kaydı (depoda yok) |
| Ek istem | Fayda yok, geçerli JSON 6/8 | aynı |
| Few-shot + 8 bit (15 pilot) | 6/15; önceden konan ölçüt 11/15 | yerel okuma kaydı (depoda yok) |
| 7B model, 6 GB kart | Uzun girdide 0,15-0,7 belirteç/sn, bellek yetmedi | yerel ölçüm kaydı (depoda yok) |
| E1, E2, E3 (15 pilot) | 4, 5, 6/15; hiçbiri 11/15 ölçütünü geçmedi | `07_Uygulama/V2/olcum_v25/e3/e3_karsilastirma.json` |
| V2.6-V2.8 kural ağırlıklı hibrit | Kopya çıktı (8/15, 6/15) veya çok az çıktı (4/15) | Tablo 5 |
| Cümle düzeyi NLI | Val yapay hatada AUC 0,59; eklenmedi | `07_Uygulama/V2/V29/sonuclar/cumle_nli_deneyi.json` |
| Her kayıtta 5 örnekleme | Seçimi değişen 4 metnin 3'ünde anlam hatası | `07_Uygulama/V2/V29/RAPOR.md` |
| E2 yedeği | 0/6 başarı; kapatıldı | `07_Uygulama/V2/V29/RAPOR_GPU_VAL.md` |
| Taraf normalizasyonu (Kol A) | Net 1 düzelme, gereken 3; seçilmedi | `07_Uygulama/V2/V210/NIHAI_KARAR.md` |
| İnsan değerlendirmesi ve kappa | Yapılmadı; kapsamdan çıkarıldı | `07_Uygulama/V2/V210/DENEY_PLANI.md` |
| E4 ve DPO | Yalnız planlandı, eğitim yapılmadı | `07_Uygulama/V2/V29/sonuclar/e4_dpo_bulgular.json` |
| SARI'nin EASSE ile doğrulanması | Çalıştırma otomatik güvenlik denetimince engellendi | `07_Uygulama/V2/V210/BUTUNLUK_RAPORU.md` |

## Raporda tartışılmaya değer gözlemler

- **SARI yükselirken anlam doğruluğu neredeyse değişmedi.** KBKO 1,000 iken 8 çıktının 5'i hatalıydı.
- **Koşul başlığının verideki payı düştü:** V1 train 205/231 (%89), E3 train 239/530 (%45); val 48/50. E3 ham modelin koşul recall'ı 0,31'dir. Veri dağılımı olası bir açıklamadır; ayrı deneyle sınanmadı.
- Kaynakta "biz" anlatımı varken ağır hata 13/18, yokken 12/31 (Claude ön okuması, sonradan bakılan ayrım).
- Aynı metinlerde yapay zekâ okuyucuları ayrıştı: 69 metnin 60'ında "ağır hata var/yok" kararı aynı. ChatGPT, Claude'un ön okumasından daha çok ağır hata buldu (nihai/V2.9: 27'ye karşı 18). **Raporun ana değeri ChatGPT okumasıdır; iki sayı karıştırılmamalı.**
- Pilotta E1 için Claude 4/15, ChatGPT ilk okumada 3/15, son okumada 4/15 verdi.
