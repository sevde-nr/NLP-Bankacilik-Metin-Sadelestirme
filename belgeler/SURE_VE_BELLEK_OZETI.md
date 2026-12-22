# Süre ve GPU belleği kayıtları

| Ölçüm | Değer | Kaynak |
|---|---|---|
| Nihai akış, kayıt başına süre (41 kayıt) | ortanca 52, p90 166, en uzun 395 sn | `sure.json` |
| Ham model pilotu, 4'lü toplu üretim, tepe | 2,64 GB | `01_METRIKLER/ham/pilot_15.json` |
| Kayıp ölçümü, NF4 / 8 bit, tepe | 3,87 / 5,14 GB | `03_EGITIM/kayip_karsilastirma.json` |
| 3B bellek testi, 1200 belirteç girdi, tepe | 2,33 GB | `bellek_testi_7b.json` |
| 7B bellek testi, 2600 belirteç girdi, tepe | 6,3-8,3 GB (6 GB kart yetmedi) | `bellek_testi_7b.json` |
| E1 Colab T4 kuru çalışması (3 adım), tepe | 5,82 GB | PROJE_DURUMU bölüm 16; **kullanıcı bildirimi, ham kaydı yok** |
| E2 eğitimi, Colab T4, toplam süre / tepe bellek | 32,2 dk / 5,98 GB | `egitim/E2_qlora_3b.ipynb` çıktısı |
| Eğitim ortamında bir val değerlendirmesi | V1 181 sn, E1 24, E2 32, E3 31 sn | `03_EGITIM/*/egitim_log_*.json` |

**Kaydı olmayanlar:** V1, E1 ve E3'ün toplam eğitim süresi ve asıl eğitimlerinin GPU belleği; nihai motorun tepe GPU belleği.

Not: `01_METRIKLER` Tablo 12, eğitim GPU belleği için "günlüklerde kayıt yok" der. Tablo, E2 defteri bulunmadan önce hazırlandı; E2 için yukarıdaki 32,2 dk ve 5,98 GB geçerlidir. 5,82 GB yalnız E1'in 3 adımlık kuru çalışmasına ait bir bildirimdir.

---
Belgedeki bazı dosya yolları ayrı rapor kanıt paketine aittir.
