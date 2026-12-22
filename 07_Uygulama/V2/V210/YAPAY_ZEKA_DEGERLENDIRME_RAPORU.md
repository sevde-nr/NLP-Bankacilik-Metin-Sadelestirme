# V2.9 yapay zekâ değerlendirmesi (2026-12-22)

**Bu bir insan değerlendirmesi değildir.** Metinleri ChatGPT (69), kritik bilgileri Claude (105) puanladı. Veri: 50 val kaydı (geliştirme verisi). Çıktı yoksa kayıt başarısız sayılır.

| Ölçü (payda 50) | E3 ham | V2.8 | V2.9 |
|---|---:|---:|---:|
| Metin: tam doğru (Anlam 2, hiçbir boyut H değil) | 15 | 14 | 16 |
| Metin: ağır anlam hatası | 33 | 0 | 27 |
| Çıktı yok | 1 | 35 | 6 |
| Sadelik / akıcılık (1-5, sunulanlar) | 2,73 / 3,14 | 1,07 / 3,13 | 2,73 / 3,14 |
| Kritik: doğruluk 2 | 15 | 14 | 17 |
| Kritik: tamlık 2 | 14 | 11 | 36 |
| Kritik: ikisi de 2 | 9 | 11 | 16 |

V2.9 sunulan metinlerinde boyut hataları: koşul 15, yükümlülük 14, taraf 13, yetki 4, istisna 2, sayı 1.

## Sınırlılıklar

- Bağımsız insan ve hukukçu değerlendirmesi yapılmadı; insanlar arası kappa hesaplanmadı (kapsam dışı).
- Her boyutu tek yapay zekâ okudu. ChatGPT ile Claude'un önceki metin okuması 69 metnin 60'ında "ağır hata var/yok" kararında birleşti; bu insan uyumu değildir.
- Kritik bilgi okumasında körlük kısmidir: kaynaktan aynen alınan cümleler sistemi tahmin ettirebilir.
- ChatGPT'nin listede olmayan 5 hata adı ham dosyada korundu, yalnız analizde eşlendi.
