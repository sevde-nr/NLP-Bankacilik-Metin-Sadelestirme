# Rapor tabloları

**Tablo 1. Otomatik metrikler, 50 val kaydı (geliştirme verisi)**

| Sistem | Çıktı | SARI | KBKO | Uydurma sayı | Başlık F1 | Madde chrF | Ateşman (çıktılar) |
|---|---|---|---|---|---|---|---|
| E3 ham model | 49/50 | 53,4 | 0,963 | 2 | 0,672 | 0,269 | 24,8 |
| V2.8 | 15/50 | 32,2 | 0,213 | 0 | 0,313 | 0,091 | 22,0 |
| V2.9 | 44/50 | 50,4 | 0,889 | 0 | 0,776 | 0,351 | 25,2 |
| Nihai motor | 44/50 | 50,4 | 0,889 | 0 | 0,774 | 0,351 | 25,2 |

**Tablo 2. Yapay zekâ değerlendirmesi, 50 val kaydı (insan değerlendirmesi değildir)**

| Ölçü | E3 ham model | V2.8 | V2.9 / Nihai* |
|---|---|---|---|
| Metin tam doğru | 15 | 14 | 16 |
| Ağır anlam hatası | 33 | 0 | 27 |
| Çıktı yok | 1 | 35 | 6 |
| Sadelik (1-5, sunulanlar) | 2,73 | 1,07 | 2,73 |
| Akıcılık (1-5, sunulanlar) | 3,14 | 3,13 | 3,14 |
| Kritik bilgi: doğru | 15 | 14 | 17 |
| Kritik bilgi: eksiksiz | 14 | 11 | 36 |
| Kritik bilgi: doğru ve eksiksiz | 9 | 11 | 16 |

**Tablo 3. Geçmişte görülmüş test kümesi, 48 kayıt (nihai motor çalıştırılmadı)**

| Sistem | Çıktı | SARI | KBKO | Uydurma sayı | Başlık F1 | Madde chrF | Ateşman (çıktılar) |
|---|---|---|---|---|---|---|---|
| V1 modeli | 44/48 | 48,8 | 0,875 | 1 | 0,730 | 0,330 | 24,5 |
| E3 ham model | 45/48 | 51,2 | 0,850 | 0 | 0,650 | 0,254 | 22,1 |
| V2.8 | 14/48 | 29,0 | 0,375 | 0 | 0,294 | 0,091 | -0,5 |

**Tablo 4. Otomatik denetim sonucu ile yapay zekâya göre ağır hata (V2.9, sunulan 44 metin)**

| Denetim sonucu | Metin | Ağır hata |
|---|---|---|
| Sorun bulunmadı | 29 | 20 |
| Uyarı var | 15 | 7 |

**Tablo 5. Taraf normalizasyonu, 16 val kaydı (keşifsel; yapay zekâ okuması)**

| Kol | Ağır hata | Çıktı yok | SARI | KBKO | Madde chrF |
|---|---|---|---|---|---|
| K0 (normalizasyon yok) | 8 | 2 | 51,6 | 1,000 | 0,365 |
| A (normalizasyon var) | 7 | 2 | 48,7 | 0,875 | 0,340 |

\* Nihai motorun 50 sade metni V2.9 ile aynıdır. Yalnız 273 numaralı kaydın kritik bilgi listesi farklıdır; yenilenen puanla nihai motorda eksiksiz 37, doğru ve eksiksiz 17'dir. Güncel rapor seti: 08_Akademik_Rapor/METRIKLER.

Çıktı yoksa SARI, KBKO ve kritik bilgi ölçüleri kaydı boş çıktı olarak sayar. Tablo 1 ile Tablo 3 farklı veri kümeleridir; birbiriyle karşılaştırılmaz. SARI, EASSE ile karşılaştırılarak doğrulanmadı.
