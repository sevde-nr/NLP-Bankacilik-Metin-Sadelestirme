# Süre ve GPU belleği kayıtları

| Ölçüm | Değer | Kaynak |
|---|---|---|
| Nihai akış, kayıt başına süre (41 kayıt) | ortanca 52, p90 166, en uzun 395 sn | `08_Akademik_Rapor/METRIKLER/ham/sure.json` |
| Ham model pilotu, 4'lü toplu üretim, tepe | 2,64 GB | `08_Akademik_Rapor/METRIKLER/ham/pilot_15.json` |
| Kayıp ölçümü, NF4 / 8 bit, tepe | 3,87 / 5,14 GB | yerel ölçüm kaydı (depoda yok) |
| 3B bellek testi, 1200 belirteç girdi, tepe | 2,33 GB | yerel ölçüm kaydı (depoda yok) |
| 7B bellek testi, 2600 belirteç girdi, tepe | 6,3-8,3 GB (6 GB kart yetmedi) | yerel ölçüm kaydı (depoda yok) |
| E1 Colab T4 kuru çalışması (3 adım), tepe | 5,82 GB | araştırmacı notu; ham kaydı yok |
| E2 eğitimi, Colab T4, toplam süre / tepe bellek | 32,2 dk / 5,98 GB | `egitim/E2_qlora_3b.ipynb` çıktısı |
| Eğitim ortamında bir val değerlendirmesi | V1 181 sn, E1 24, E2 32, E3 31 sn | `05_Nihai_Sonuclar/` eğitim günlükleri |

**Kaydı olmayanlar:** V1, E1 ve E3'ün toplam eğitim süresi ve asıl eğitimlerinin GPU belleği; nihai motorun tepe GPU belleği.

Not: Metrik klasöründeki Tablo 12, E2 defteri bulunmadan önce hazırlandı; E2 için bu tablodaki süre ve bellek değerleri geçerlidir.
