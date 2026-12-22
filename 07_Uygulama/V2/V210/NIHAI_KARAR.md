# Nihai motor kararı (2026-12-22)

**Seçilen:** V2.9 akışı (E3 adaptörü), taraf normalizasyonu kapalı, E2 yedeği kapalı. Dosya: `nihai_motor.py`. Özetler: `NIHAI_SHA256.json`.

## Kol A sonucu

16 val kaydı K0 ve A ile üretildi. Metinleri Claude, kol adları gizliyken puanladı; puan dosyasının özeti anahtar açılmadan alındı. **Bu, yapay zekâ değerlendirmesidir.**

| Ölçüt (üretimden önce yazıldı) | Gereken | Sonuç |
|---|---|---|
| Düzelen - bozulan (ağır hata) | en az 3 | 2 - 1 = 1 |
| Bozulan | en çok 1 | 1 |
| Çıktısız kayıt | artmamalı | 2 → 2 |

İlk ölçüt sağlanmadı; normalizasyon seçilmedi.

## Kararın dayanıklılığı

Üç metnin puanı 0 ile 1 arasında sınırdaydı (43/K0, 101/A, 33/A). Sekiz olası birleşimin yedisinde karar aynı kalır. Yalnız 101/A ve 33/A lehte, 43/K0 aleyhte okunursa A eşiği tam karşılar. Sonuç "normalizasyon işe yaramaz" anlamına gelmez; bu veriyle yararı gösterilemedi.

## Yeniden üretilebilirlik

K0'da üretilen 16 kaydın 15'i V2.9 çıktısıyla aynıdır. 273 numaralı kayıtta sade metin yine aynıdır, yalnız kritik bilgi listesi farklıdır (kur hükmü eklenmiş). Bu kaydın kritik puanı 2026-12-22'de yenilendi: doğruluk 2, tamlık 2 (V2.9'da tamlık 1; Claude, kör değil). V2.9'da pilot kayıtların ilk çıktısı toplu (4'lü) üretimden alınmıştı; olası neden budur, ayrıca sınanmadı. E2, V2.9'da hiçbir kayıtta seçilmemişti; kapatılması sonuç değiştirmez.
