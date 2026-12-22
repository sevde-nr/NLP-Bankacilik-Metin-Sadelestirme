# Teslim listesi (2026-12-22)

## Dosyalar

| Ne | Nerede |
|---|---|
| Nihai motor | `V210/nihai_motor.py`, `motor_v210.py`, `taraf_normalize_v210.py`; `V29/*_v29.py`, `V29/deneyler/{ortak,gpu_val_v29}.py`; `hibrit_v26/`; V2 denetim modülleri; `07_Uygulama/{bankacilik_motoru,metrikler}.py` |
| Uygulama | `V210/uygulama.py`, `uygulama_cekirdek.py` |
| Çalıştırıcı ve özetler | `V210/V210_CALISTIR.py`, `NIHAI_SHA256.json` |
| Eğitilmiş adaptör | `05_Nihai_Sonuclar/E3_qlora_3b_20261221_171324/adapter_e3_qlora` |
| Temel model ve NLI (6,3 GB) | `hf_cache`; teslimatta dosya yerine model adları verilebilir (Qwen/Qwen2.5-3B-Instruct, mDeBERTa NLI) |
| Veri | `01_Orijinal_Proje/nlp_proje_v2/nlp_proje` (train/val/test), `10_Veri_Surumleri/E3_FINAL/train.jsonl` |
| Rapor tabloları, grafikleri, ham metrikler | `08_Akademik_Rapor/METRIKLER/` (güncel set); `V210/nihai/` önceki kısa set |
| Kararlar ve kanıt | `V210/NIHAI_KARAR.md`, `DENEY_PLANI.md`, `YAPAY_ZEKA_DEGERLENDIRME_RAPORU.md`, `yapay_zeka_degerlendirme/`, `sonuclar/kol_a/`, `V29/sonuclar/` |
| Testler | V2 `test_*.py`, `V29/testler/`, `V210/testler/`; son regresyon: `V210/nihai/regresyon_*.json` |
| Bağımlılıklar | `requirements_local.txt` |

Teslimata koymayın: `.venv`, `pip_cache`, `yedek_*`, eski kontrol noktaları.
Akademik rapor (`08_Akademik_Rapor`) metni ve sunum (`09_Sunum`) henüz yazılmadı; metrik seti hazır.

## Bilinen sınırlılıklar

1. **Anlam güvenilirliği düşük.** Sunulan 44 taslağın 27'sinde yapay zekâya göre ağır anlam hatası var. Sistem insan incelemesi olmadan kullanılamaz.
2. **Denetim ağır hataları ayırt etmiyor.** "Sorun bulunmadı" denen 29 metnin 20'sinde, uyarı verilen 15 metnin 7'sinde ağır hata var. "Geçti" sonucu doğruluk göstergesi değildir.
3. En sık hatalar: koşul (15), yükümlülük (14), taraf (13).
4. **İnsan ve hukukçu değerlendirmesi yok;** insanlar arası kappa hesaplanmadı. Anlam puanları ChatGPT ve Claude'a aittir; her öğeyi tek yapay zekâ puanladı.
5. **Bağımsız test sonucu yok.** Nihai sonuçlar val üzerindedir; val geliştirmede kullanıldı ve değerler iyimser olabilir. 48 kayıtlık test önceki sürümlerde görüldü; nihai motor bu kümede çalıştırılmadı.
6. Örneklem küçük (50 kayıt; kol A 16 kayıt). Metin SARI'si E3 ham modelden 3,0 puan düşük; %95 aralık [-7,0; +0,1] sıfırı içerir.
7. SARI yerel olarak yazıldı; EASSE ile karşılaştırılarak doğrulanmadı.
8. Uygulama belge kategorisini kendisi belirlemez; kullanıcı seçer. Kritik bilgi başlıklarını (koşul, süre vb.) sistem çıkarır.
9. Veri yalnız belirli bankaların Türkçe sözleşme metinlerini içerir. Yaklaşık 1600 karakterden uzun metin denenmedi; uygulama 2000 karakterle sınırlıdır.
10. RTX 3050'de 16 kayıtta ortanca süre 65 saniye, en uzun süre 395 saniyedir.
