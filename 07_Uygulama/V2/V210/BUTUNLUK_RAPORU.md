# Kör değerlendirme ve SARI denetimi (2026-12-22)

## Kör dosyalar: sağlam

- İki dosyanın SHA-256 değeri anahtardakiyle aynı; henüz puan girilmemiş.
- 150 kayıt-sistem eşleşmesi tam; kodların gösterdiği metinler sistem çıktılarıyla birebir aynı (uyumsuz 0).
- Boş aday: `K4U99` kodunda hiç kritik bilgi yok. Doğruluk 0, Tamlık 0, Yanlış madde sayısı 0, Uydurma H verilmeli.

## puanla.py: hesap doğru, girdi denetimi zayıf

V2.9 dosyası olduğu için değiştirilmedi. Şunları sessizce kabul ediyor: aralık dışı puan (7), küçük harfli "h" (hata sayılmaz), değişmiş aday metni.
Önce `V210\puan_denetle.py`, sonra `puanla.py` çalıştırılmalı. İkisinin çıktısı da ancak tür "İnsan" veya "Hukukçu" ise insan değerlendirmesidir.

## SARI - EASSE: doğrulanamadı

İki deneme de otomatik güvenlik denetimince "Undermining Oversight" gerekçesiyle engellendi. İkinci deneme yalnız EASSE'nin genel fonksiyonunu ve desteklenen ayırıcılarını kullanıyordu. Aşma denenmedi. SARI "EASSE ile doğrulanmadı" notuyla raporlanmalı.

## V2.9'da bulunan hata

`edilgen_mi`, "bilgilendirilecektir" gibi ettirgen-edilgen eylemleri kaçırıyor; etkilenen tarafı eylemi yapan sayabiliyor. V2.9 değiştirilmedi. V2.10 istem kartında düzeltildi; doğrulayıcıda düzeltme ayrıca ölçülmeli.
