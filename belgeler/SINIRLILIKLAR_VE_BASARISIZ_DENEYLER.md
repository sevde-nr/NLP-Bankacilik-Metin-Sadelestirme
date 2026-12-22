# Sınırlılıklar ve başarısız deneyler

Güncel sınırlılık listesi `11_PROJE_BELGELERI/TESLIM.md`, modül düzeyindekiler `PROJE_DURUMU.md` bölüm 14.

## Denenip seçilmeyen veya ölçütü geçemeyen yöntemler

| Deney | Sonuç | Kanıt |
|---|---|---|
| Tekrar cezasını kaldırma (8 val) | Anlamı korunan 1/8 -> 2/8; ana neden değil | `elle_inceleme_tarama.json`, PROJE_DURUMU 16 |
| 8 bit quantization (8 val) | 3/8 (NF4 2/8), 2,4 kat yavaş | `elle_inceleme_tarama_int8.json` |
| Ek istem | Fayda yok, geçerli JSON 6/8 | aynı |
| Few-shot + 8 bit (15 pilot) | 6/15; önceden konan ölçüt 11/15 | `elle_inceleme_pilot_kor.json` |
| 7B model, 6 GB kart | Uzun girdide 0,15-0,7 belirteç/sn, bellek yetmedi | `04_SURE_VE_BELLEK/bellek_testi_7b.json` |
| E1, E2, E3 (15 pilot) | 4, 5, 6/15; hiçbiri 11/15 ölçütünü geçmedi | `06_MODEL_VE_MOTOR_KARSILASTIRMA/e3_karsilastirma.json` |
| V2.6-V2.8 kural ağırlıklı hibrit | Kopya çıktı (8/15, 6/15) veya çok az çıktı (4/15) | Tablo 5 |
| Cümle düzeyi NLI | Val yapay hatada AUC 0,59; eklenmedi | `cumle_nli_deneyi.json` |
| Her kayıtta 5 örnekleme | Seçimi değişen 4 metnin 3'ünde anlam hatası | `06_.../RAPOR.md` |
| E2 yedeği | 0/6 başarı; kapatıldı | `06_.../RAPOR_GPU_VAL.md` |
| Taraf normalizasyonu (Kol A) | Net 1 düzelme, gereken 3; seçilmedi | `07_NIHAI_MOTOR_SECIMI/` |
| İnsan değerlendirmesi ve kappa | Yapılmadı; kapsamdan çıkarıldı | `DENEY_PLANI.md` |
| E4 ve DPO | Yalnız planlandı, eğitim yapılmadı | `e4_dpo_bulgular.json`, `E4_VERI_STRATEJISI.md` |
| SARI'nin EASSE ile doğrulanması | Çalıştırma otomatik güvenlik denetimince engellendi | `BUTUNLUK_RAPORU.md` |

## Raporda tartışılmaya değer gözlemler

- **SARI yükselirken anlam doğruluğu neredeyse değişmedi.** KBKO 1,000 iken 8 çıktının 5'i hatalıydı.
- **Koşul başlığının verideki payı düştü:** V1 train 205/231 (%89), E3 train 239/530 (%45); val 48/50. E3 ham modelin koşul recall'ı 0,31'dir. Veri dağılımı olası bir açıklamadır; ayrı deneyle sınanmadı.
- Kaynakta "biz" anlatımı varken ağır hata 13/18, yokken 12/31 (Claude ön okuması, sonradan bakılan ayrım).
- Aynı metinlerde yapay zekâ okuyucuları ayrıştı: 69 metnin 60'ında "ağır hata var/yok" kararı aynı. ChatGPT, Claude'un ön okumasından daha çok ağır hata buldu (nihai/V2.9: 27'ye karşı 18). **Raporun ana değeri ChatGPT okumasıdır; iki sayı karıştırılmamalı.**
- Pilotta E1 için Claude 4/15, ChatGPT ilk okumada 3/15, son okumada 4/15 verdi.

---
Belgedeki bazı dosya yolları ayrı rapor kanıt paketine aittir.
