# E3 kalite kontrol raporu

- Yeni kayıt: 200 (4 grup × 50); train 531 = E2 331 + 200; val 50 (E2 ile bayt-bayt aynı, SHA ebb7a9738cd59c6e…)
- E2_FINAL SHA256SUMS her çalıştırmada doğrulandı: True
- Test kümesi açılmadı, kullanılmadı.
- Şema: 7 alan, kritik başlıkları ONCELIK listesinde, boş başlık yok (her kayıtta assert)
- Otomatik uyarı: 115 ({'hukuki': 28, 'sayisal': 83, 'olumsuzluk': 2, 'hitap': 1, 'yeni_kayitlar_arasi_yakin': 1}); 79 kayıtta
- İnceleme kararları: {'yanlis_alarm': 114, 'kabul_gerekceli': 1}; incelenmemiş: 0
- Gerçek hata bulunup düzeltilen kayıtlar (gruplar boyunca): ve/veya değişimi (11417, 12581), kesinlik/zorunluluk (10639, 10920, 11520), istisna algılama ('yurt dışında' 10582, 10854, 11418), eklenen sayı (10861), yanlış kritik başlık (11940, 11890), kaynağa çok yakın kayıtlar yeniden yazıldı (11680, 13609, 10881, 11416, 11845, 12013, 13636, 13165), alt/üst sınır ifadesi (12464), sayı tekrarı (13641), istisna ifadesi (10417)
- Yanlış alarm gerekçeleri `otomatik_uyarilar_inceleme.csv` içinde kayıt kayıt yazıldı. Sayısal uyarıların çoğu kaynaktaki paragraf/madde sıra numaralarıdır (kılavuz 3.5); otomatik kapatılan her biri bağlamıyla elle kontrol edildi.
- Kaynak ön eki: 12963 ve 13165'in havuz metninde sayfa üst bilgisi (Akbank adres/MERSİS) vardı; yalnızca bu ön ek orijinalden çıkarıldı, hüküm metni değişmedi. kaynak_sha256 ham havuz metninindir.
- Şüpheli olup ayrı tutulan kayıt: yok (şüpheli adaylar veri setine alınmadı, README'de reddedilen aday türleri listelendi).
