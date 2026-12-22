# V2.9 geliştirme raporu (2026-12-22)

Kapsam: yalnızca train ve val. `test.jsonl` açılmadı, eğitim yapılmadı, V2.8 ve eski sonuçlar değişmedi.
Çalıştırma ortamı: geçici Linux (torch 1.12.1, transformers 4.40.2). NLI skorları Windows kayıtlarıyla en fazla 0,00005 farklı.

## Kabul edilenler

| Modül | Değişiklik | Kanıt |
|---|---|---|
| `hibrit_v29.py` | Model adayı elenmez; sözlük yalnızca yedek ve veto edemez; `teknik_durum` ile `insan_incelemesi` ayrı; otomatik onay kapalı | Pilotta taslak V2.8 4/15, V2.9 13/15 |
| `taraf_kip_v29.py` | Kişi eki, iyelik, örtük taraf, yön, yetki/zorunluluk | Val yapay hata: 62/127 (V2.8: 0/127); referansta yanlış alarm 1/50 (train 4/231) |
| `kritik_v29.py` | Çelişen madde atılır, boş başlık kaynaktan dolar | Val 16, E3: başlık F1 0,687 -> 0,888; chrF 0,260 -> 0,426; doğru referans maddede yanlış atma 5/403 |
| `sade_sozluk_v29.py` | `azami`, `suretiyle`, `müteakip`, özel ad hataları giderildi | Birim test |
| `bozuk_uretim_v29.py`, `yeniden_uretim_v29.py` | Döngü/kesilme/yabancı yazı algılama, erken durdurma, ipuçlu üretim, E2 yedeği | Referansta yanlış alarm 0/281; pilotta bilinen 3 bozuk çıktının 3'ü. **GPU'da çalıştırılmadı** |
| `metrikler_v29.py` | KBKO tam öğe eşleşmesi, ölçülemeyen kayıt hariç, mikro ortalama; derlem düzeyi SARI | Pozitif/negatif testler; anlamsız tek kelime V1 SARI'yi 17,4 -> 34,5, V2.9'u 18,5 -> 20,0 yapıyor |

## Reddedilenler

| Yöntem | Sonuç | Karar |
|---|---|---|
| Cümle düzeyi NLI (`cumle_nli_v29.py`) | Val yapay hatada AUC 0,59 (paragraf 0,56); %4 yanlış alarmda yalnız %6 yakalama; insan etiketli pilotta destek AUC 0,31 | Nihai sisteme eklenmedi, deney olarak duruyor |
| Her kayıtta 5 örnekleme adayı | 4 kayıtta seçim değişti; okunan 4 metnin 3'ünde anlam hatası var, 1'i tartışmalı | Yalnızca bozuk üretimde kullanılır |
| Yetki -> kesin ifade değişimini RED yapmak | Referans metinler de bunu sık yapıyor | Uyarı düzeyinde kaldı |

## Sınırlar

- Pilot n=15; etiketler tek yapay zekâ okuyucusundan. İki taraf kuralı pilot çıktıları görülerek düzeltildi; pilot sonucu bağımsız kanıt değildir.
- Etiketli 43 hatalı çıktının 28'i hâlâ reddedilmiyor, 13'ü hiç uyarı almıyor. Otomatik onay bu yüzden kapalıdır.
- Başlık F1 zayıf bir ölçüdür: 8 başlığı her zaman dolu saymak pilotta 0,782 verir. chrF ve insan okuması birlikte raporlanmalı.
- Referans sade metinlerin val KBKO'su 0,889; referansların kendisi de öğe düşürüyor.
- SARI, EASSE paketiyle çapraz doğrulanmadı.
- `test_uretim_motoru_v2` (11 test) `peft` olmadığı için burada çalışmadı; Windows gerekir.

## Çalıştırma

    cd 07_Uygulama\V2\V29
    python V29_CALISTIR.py test
    python V29_CALISTIR.py pilot
    python V29_CALISTIR.py val
