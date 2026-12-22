# Eğitim yapılandırmaları

Kaynak: `egitim/` defterleri; `05_Nihai_Sonuclar/` altındaki `*_BILGI.json`, `adapter_config.json` ve `egitim_log_*.json`.

| | V1 (`adapter_tam`) | E1 | E2 | E3 (nihai motorda) |
|---|---|---|---|---|
| Temel model | Qwen2.5-3B-Instruct | aynı | aynı | aynı |
| Yöntem | LoRA, 16 bit, quantization yok | QLoRA, NF4 çift quantization, FP16 | E1 ile aynı | E1 ile aynı |
| Eğitim kaydı | 231 | 231 (V1 ile aynı veri) | 331 | 530 |
| Val sürümü | özgün | özgün | düzeltilmiş | düzeltilmiş |
| LoRA | r=16, alpha=32, dropout 0,05, 7 katman türü | aynı | aynı | aynı |
| En yüksek öğrenme oranı | 2e-4 | 2e-4 | 2e-4 | 2e-4 |
| Etkin batch / epoch | 16 / 3 | 16 / 3 | 16 / 3 | 16 / 3 |
| Adım | 45 | 45 | 63 | 102 |
| Val kaybı, epoch 1 / 2 / 3 | 0,584 / 0,535 / 0,527 | 0,598 / 0,543 / 0,536 | 0,579 / 0,524 / 0,517 | 0,566 / 0,510 / 0,515 |
| Seçilen epoch | 3 | 3 | 3 | 2 |
| Aynı koşulda yerel val kaybı (özgün val) | 0,573 | 0,536 | 0,511 | 0,503 |

E2 ve E3 defterleri E1 defteriyle aynı eğitim ayarlarını kullanır; farklar veri dosyaları, SHA-256 değerleri ve klasör adlarıdır.

- Zamanlayıcı cosine, warmup %5, seed 42, gradient checkpointing açık (dört defterde de görüldü).
- V1 defterindeki `HIZLI_TEST = True` kaydı nihai eğitimi yansıtmaz.
- V1 ile E1 farkı yalnız NF4'e bağlanamaz (`egitim/E1_TEKNIK_FARKLAR.md` bölüm 4).
- V1 öğrenme eğrisi: %25 ve %75 günlükleri vardır; %50 günlüğü saklanmamıştır.
- Depoda yalnız E3 adaptörünün ağırlıkları vardır; bütün SHA-256 değerleri `E*_BILGI.json` içindedir.
- E1 ve E3 asıl eğitimleri `KURU_CALISMA = False` ile tamamlandı: günlüklerde sırasıyla 45 ve 102 adım, ikisinde de 3 epoch vardır (kuru çalışma 3 adımdır). Defterlerin saklanan kopyalarında bu değer `True` kalmıştı; depodaki kopyalar gerçek eğitim ayarına getirildi. Bu iki defterin çıktıları saklanmamıştır.
