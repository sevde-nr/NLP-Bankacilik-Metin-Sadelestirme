# Eğitim yapılandırmaları

Kaynak: aynı klasördeki defterler, `*_BILGI.json`, `adapter_config.json`, `egitim_log_*.json`, `E1_TEKNIK_FARKLAR.md`.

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
- V1 ile E1 farkı yalnız NF4'e bağlanamaz (`E1_TEKNIK_FARKLAR.md` bölüm 4).
- V1 öğrenme eğrisi: %25 ve %75 logları burada; %50 logu hiçbir yerde yok.
- Adaptör ağırlıkları pakete konmadı; SHA-256 değerleri `E*_BILGI.json` içinde.

---
Belgedeki bazı dosya yolları ayrı rapor kanıt paketine aittir.
