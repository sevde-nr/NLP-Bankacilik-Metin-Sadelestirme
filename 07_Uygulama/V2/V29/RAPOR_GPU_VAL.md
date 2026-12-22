# V2.9 GPU val sonuçları (2026-12-22)

50 val kaydı; geliştirme verisidir, bağımsız test değildir. Yeni üretim, eğitim veya motor değişikliği yapılmadı; `test.jsonl` açılmadı.
V2.8, değiştirilmeden, kayıtlı E3 çıktıları üzerinde çalıştırıldı (15 kayıtlı pilot + 35 yeniden doğrulama).

## Otomatik metrikler (payda 50)

| Sistem | Çıktı | SARI | KBKO mikro | Başlık F1 | Madde chrF |
|---|---:|---:|---:|---:|---:|
| E3 ham | 49 | 53,4 | 0,963 | 0,672 | 0,269 |
| V2.8 | 15 | 32,2 | 0,213 | 0,313 | 0,091 |
| V2.9, yeniden üretimsiz | 39 | 49,1 | 0,833 | 0,729 | 0,307 |
| V2.9 | 44 | 50,4 | 0,889 | 0,776 | 0,351 |

Temel çizgiler: kaynak kopyası SARI 18,5; 8 başlığı hep dolu saymak başlık F1 0,752.
Bootstrap %95: V2.9 - E3 SARI -3,0 [-7,0; +0,1]; chrF +0,082 [+0,021; +0,143].

## Yeniden üretim

11 kayıtta tetiklendi. Teknik geçiş: ipuçlu üretim 4/10, örnekleme 1/2, E2 yedeği 0/6. Ek süre 1167 sn.

## Yapay zekâ ön okuması (İNSAN DEĞERLENDİRMESİ DEĞİLDİR)

Tek okuyucu (Claude), yalnızca metin anlamı, körlük kısmi. Ayrıntı: `degerlendirme/YAPAY_ZEKA_ON_OKUMA`.

| Sistem | Tam doğru | Küçük kayıp | Ağır hata | Çıktı yok |
|---|---:|---:|---:|---:|
| E3 ham | 14 | 10 | 25 | 1 |
| V2.8 | 13 | 2 | 0 | 35 |
| V2.9 | 15 | 11 | 18 | 6 |

- V2.8'in doğru metinleri kaynağın neredeyse aynısıdır (14/15 benzerlik >= 0,95).
- Denetim E3'ün 25 ağır hatasından 9'unu eledi, 14 doğru metnin hiçbirini elemedi.
- Yeniden üretilip sunulan 5 metin: 1 tam doğru, 2 küçük kayıplı, 2 ağır hatalı.

## E4 / DPO için bulgular

- E3 ağır hataları: taraf 11, koşul 5, uydurma 3, eksik hüküm 2, istisna 2, diğer 2.
- "Biz/bankamız/-ebiliriz" anlatımlı kaynakta ağır hata 13/18, diğerlerinde 12/31.
- Bu anlatım val'de 18/50, E3 eğitim verisinde 93/530.
- DPO için train referanslarından 475 kayıtta 1221 yapay zıt örnek üretilebilir; kalite denetimi yapılmadı.

## Açık

- SARI'nin EASSE ile karşılaştırması tamamlanmadı: çalıştırma otomatik güvenlik denetimince engellendi.
- İnsan değerlendirmesi yapılmadı.
