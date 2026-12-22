# Benzerlik ve grup çakışması raporu

- Yeni kayıt ID çakışması (E2 train+val): 0
- Grup çakışması: 0
- Yeni kayıtlar içinde tekrar ID: 0; tekrar orijinal: 0
- Yeni orijinal ile E2 train+val arasındaki en yüksek 3-gram Jaccard: 0.297 (eşik 0.30)
- Yeni kayıtlar arası Jaccard ≥0.30 çift: [[11419, 11886, 0.306]] → 11419/11886 farklı banka (İş/Garanti), farklı tutar (250/150 TL) ve 11419'da ek 13 ay kuralı; gerekçeli kabul, istenirse çıkarılabilir
- Havuz aşamasında: aday kaynaklar etiketli 350 kaynakla (test kaynakları dahil, test kümesi açılmadan yalnız kaynak metinleri) Jaccard <0.30 filtresinden geçirildi; havuz içi yakın tekrarlar (≥0.40) elendi; E2'de kullanılan 100 aday dışlandı
- Orijinal–sade benzerliği (vd.benzer): min 0.092, max 0.789, ort 0.601; ≥0.80 kayıt yok (kaynağa çok yakın kayıtlar yeniden yazıldı)
- Kritik bilginin sade cümleyi tekrar oranı: 100/711 (14%)
