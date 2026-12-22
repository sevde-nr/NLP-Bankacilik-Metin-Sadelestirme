# Orijinal 3B eğitimi ile E1 arasındaki teknik farklar

Tarih: 2026-12-18. Kaynaklar: `01_Orijinal_Proje\nlp_proje_v2\nlp_proje\egitim_degerlendirme.ipynb` (kayıtlı hali), `sonuclar_3b\egitim_log_tam.json`, `adapter_tam\adapter_config.json`, `colab\E1_qlora_3b.ipynb`.
Etiketler: **[Doğrulandı]** dosyada görüldü; **[Bilinmiyor]** kayıtlarda yok; **[Çıkarım]** dolaylı kanıta dayanır.

## 1. Eğitimi etkileyen farklar

| # | Konu | Orijinal (adapter_tam) | E1 | Olası etki |
|---|---|---|---|---|
| 1 | Temel model hassasiyeti | 16 bit, quantization yok [Doğrulandı: `model_yukle`] | NF4 4 bit, çift quantization, FP16 hesap | Asıl deney değişkeni. Eğitim ve yerel çıkarım aynı NF4 biçimini kullanır |
| 2 | 16 bit türü | GPU BF16 destekliyorsa BF16, değilse FP16 [Doğrulandı: kod]; hangisinin kullanıldığı [Bilinmiyor] | FP16 (T4 BF16 desteklemez) | FP16'da gradyan ölçekleme gerekir; taşan adımlar atlanabilir |
| 3 | Mixed precision | `bf16=BF16, fp16=not BF16` | `fp16=True` | 2. satırla aynı |
| 4 | GPU | 3B dalı yalnızca 30 GB altındaki GPU'da seçilir [Doğrulandı: kod]; tür [Bilinmiyor] (T4 veya L4) | T4 (16 GB) | Sayısal sonuçta küçük fark; süre farkı |
| 5 | transformers | 4.57.3 [Doğrulandı: kurulum hücresi] | 5.27.1 (yerel ortamla aynı) | Varsayılanlar ve iç uygulama farklı olabilir; aşağıdaki maddeler bilinen farklardır |
| 6 | accelerate | 1.12.0 | 1.16.0 | Bilinen etkisi yok |
| 7 | peft | 0.18.0 | 0.18.0 | Fark yok |
| 8 | bitsandbytes | Kullanılmadı | 0.51.0 | NF4 için gerekli |
| 9 | torch | Colab'ın o tarihteki sürümü [Bilinmiyor] | Colab'ın güncel sürümü (defter ilk hücrede yazdırır) | Sayısal küçük farklar |
| 10 | Optimizer | Belirtilmemiş; transformers 4.57.3 varsayılanı torch ≥ 2.8 ise `adamw_torch_fused`, değilse `adamw_torch` [Doğrulandı: 4.57.3 kaynak kodu]; hangisi seçildi [Bilinmiyor] | Açıkça `adamw_torch_fused` | Aynı AdamW algoritması; uygulama farkı |
| 11 | Warmup | `warmup_ratio=0.05` | `warmup_steps=0.05`; 5.27.1'de `warmup_ratio` yok, 1'den küçük değer oran sayılır [Doğrulandı: 5.27.1 kaynak kodu] | Aynı hesap: ceil(toplam adım x 0,05) |
| 12 | Model sürümü | `Qwen/Qwen2.5-3B-Instruct`, revizyon belirtilmemiş [Bilinmiyor] | Revizyon `aa8e7253...` sabit (yerel önbellekle aynı) | Revizyon farklıysa ağırlık farkı; Qwen bu modeli 2024'ten beri güncellemedi [Çıkarım, doğrulanmadı] |
| 13 | Uzun örnek | 2048 tokende kesilir | Kesilmez; 2048'i aşan örnekte defter durur | En uzun örnek 1990 token: fiilen aynı |
| 14 | Gömme ve norm katmanları | 16 bit, donuk | 16 bit, donuk. `prepare_model_for_kbit_training` bilerek kullanılmadı; bu fonksiyon bu katmanları FP32'ye çevirir [Doğrulandı: peft 0.18.0 kaynak kodu] | Orijinal ve yerel çıkarımla aynı kalır |
| 15 | Veri sırası | `seed=42` | `seed=42, data_seed=42` (`data_seed` varsayılan olarak zaten `seed`) | Aynı sıra beklenir; sürümler arasında garanti değil |
| 16 | `device_map` | `'auto'` | `{'': 0}` | Tek GPU'da aynı |

## 2. Eğitimi etkilemeyen, işletimle ilgili farklar

| Konu | Orijinal | E1 |
|---|---|---|
| Checkpoint | Her epoch, `save_total_limit=1`, `load_best_model_at_end=True`; eğitim sonunda checkpoint silinir | Her 5 adımda Drive'a, en fazla 2 tane; her epoch sonu adaptör ayrı klasörde; en iyi epoch val loss ile elle seçilir (aynı ölçüt) |
| Kaldığı yerden devam | Yok | Var; eksik dosyalı checkpoint atlanır ve `EKSIK_` önekiyle ayrılır |
| NaN/Inf | Denetim yok; log filtresi açık (`logging_nan_inf_filter=True`, NaN log yerine ortalama yazılır) | Log filtresi kapalı; kayıp NaN/Inf veya 3 ardışık NaN/Inf gradyan normu eğitimi durdurur ve sonuç üretilmez |
| Kuru çalışma | `HIZLI_TEST`: 0,5B model, 48 örnek, 2 epoch | Aynı 3B model, tam veri, 3 adım; öncesinde ve sonrasında val loss |
| Veri doğrulaması | Yok | Dosya SHA-256, test dosyası engeli, sistem istemi SHA-256 |
| Değerlendirme | Aynı defterde test kümesi üzerinde üretim ve metrikler | Test kümesi yok. Değerlendirme yerelde: 15 pilot kaydı, körleme okuma, 11/15 ölçütü |

## 3. Aynı kalanlar [Doğrulandı]

Sistem istemi (SHA-256 ile), sohbet şablonu, istem ve cevabın ayrı tokenlaştırılması, etiket maskesi (istem -100), pad = EOS, sağdan dolgu, LoRA r=16 / alpha=32 / dropout 0,05 / 7 hedef katman, LoRA ağırlıkları FP32, lr 2e-4, cosine, 3 epoch, cihaz başına batch 1 ve gradyan biriktirme 16, `logging_steps=1`, her epoch sonunda tam val değerlendirmesi, en iyi epoch ölçütü (min val loss), gradient checkpointing (`use_reentrant=False`) ve `enable_input_require_grads`, SDPA attention, eğitim ve val dosyaları (SHA-256 aynı).

## 4. Karşılaştırmaya etkisi

- E1 ile `adapter_tam` arasındaki fark yalnızca NF4'e bağlanamaz: 2, 5, 9 ve 10. maddeler de katkı yapabilir. Raporda "QLoRA ile eğitilmiş model" olarak sunulur, NF4'ün saf etkisi olarak sunulmaz.
- Kuru çalışmadaki eğitim öncesi val loss, yerelde aynı ayarla ölçülen 0,8912 ile karşılaştırılır. 0,02'den büyük fark, kurulum farkının (1, 2, 5, 9, 12) etkili olduğunu gösterir ve asıl eğitimden önce incelenir.
- E1 ve E2 aynı defterle yapılırsa aralarındaki tek fark veri sürümü olur.
