# Kol A: taraf normalizasyonu, keşifsel deney (2026-12-22, sonuç görülmeden yazıldı)

**Niteliği:** Yapay zekâ değerlendirmesine dayalı keşifsel deney. İnsan değerlendirmesi yoktur; sonuç "insan onaylı" veya istatistiksel kanıt olarak sunulmaz.
İlk tasarım insan puanı istiyordu; kapsam değiştiği için bu plan onun yerini aldı (`kapsam_disi/DENEY_PLANI_ilk_tasarim.md`). B, C, E kolları, E4 ve DPO kapsam dışıdır.

- **Soru:** Üretim girdisinde "biz" anlatımını "banka"ya çevirmek ağır anlam hatasını azaltıyor mu?
- **Kollar:** K0 = V2.9 akışı, E2 yedeği kapalı. A = K0 + normalizasyon. Tek fark model girdisidir; doğrulama iki kolda da orijinal kaynakladır.
- **Kayıtlar:** Normalizasyonun değiştirdiği 16 val kaydı, iki kolda da yeniden üretilir. Diğer 34 kayıtta kollar özdeştir; nihai tabloda V2.9 çıktıları kullanılır (E2 hiçbirinde seçilmemişti).
- **Okuma:** Claude; kol adları gizli, sıra rastgele. Aynı metin bir kez puanlanır. Çıktı yoksa ağır hata sayılır.
- **Karar kuralı:** Ağır hatada (düzelen - bozulan) >= 3 ve bozulan <= 1 ve çıktısız kayıt sayısı artmıyorsa A seçilir. Aksi hâlde normalizasyon kapalı kalır. İki durumda da E2 yedeği kapalıdır.
- **Sınırlar:** n=16, tek yapay zekâ okuyucusu, val geliştirmede kullanıldı.

16 dönüşüm GPU'dan önce Claude tarafından okundu; hüküm değişikliği görülmedi (yapay zekâ incelemesidir).
