# Nihai motorun bilinen sınırlılıkları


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
