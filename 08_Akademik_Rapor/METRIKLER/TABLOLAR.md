# Akademik rapor tabloları

Bütün değerler `ham/` klasöründeki dosyalardan üretilir. Yapay zekâ değerlendirmeleri (YZ) insan değerlendirmesi değildir.

**Tablo 1. Genel sonuçlar, 50 val kaydı (geliştirme verisi)**

| Ölçü | E3 ham model | V2.8 | Nihai motor |
|---|---|---|---|
| Çıktı üretme oranı | 49/50 (%98,0) | 15/50 (%30,0) | 44/50 (%88,0) |
| Accuracy: tam anlam doğruluğu (YZ) | 15/50 (%30,0) | 14/50 (%28,0) | 16/50 (%32,0) |
| Accuracy %95 aralık (%) | [19,1; 43,8] | [17,5; 41,7] | [20,8; 45,8] |
| Ağır anlam hatası, tüm kayıtlar (YZ) | 33/50 (%66,0) | 0/50 (%0,0) | 27/50 (%54,0) |
| Ağır anlam hatası, sunulan metinler (YZ) | 33/49 (%67,3) | 0/15 (%0,0) | 27/44 (%61,4) |
| SARI | 53,4 | 32,2 | 50,4 |
| BERTScore F1, yerel uyarlama (tüm / sunulan) | 0,825 / 0,842 | 0,259 / 0,864 | 0,744 / 0,846 |
| chrF, sade metin | 71,6 | 28,4 | 62,2 |
| KBKO (mikro) | 0,963 | 0,213 | 0,889 |
| Uydurma sayı içeren çıktı | 2 | 0 | 0 |
| Kritik başlık: precision (mikro) | 0,812 | 0,868 | 0,795 |
| Kritik başlık: recall (mikro) | 0,573 | 0,191 | 0,755 |
| Kritik başlık: F1 (mikro) | 0,672 [0,609; 0,725] | 0,313 [0,183; 0,433] | 0,774 [0,710; 0,830] |
| Kritik başlık: F1 (makro) | 0,567 [0,495; 0,630] | 0,320 [0,183; 0,436] | 0,717 [0,639; 0,780] |
| Kritik madde chrF (0-1) | 0,269 | 0,091 | 0,351 |
| Kritik bilgi doğru (YZ) | 15/50 (%30,0) | 14/50 (%28,0) | 17/50 (%34,0) |
| Kritik bilgi eksiksiz (YZ) | 14/50 (%28,0) | 11/50 (%22,0) | 37/50 (%74,0) |
| Kritik bilgi doğru ve eksiksiz (YZ) | 9/50 (%18,0) | 11/50 (%22,0) | 17/50 (%34,0) |
| Sadelik / akıcılık, 1-5 (YZ, sunulan) | 2,73 / 3,14 | 1,07 / 3,13 | 2,73 / 3,14 |

*YZ: yapay zekâ değerlendirmesi (metin ChatGPT, kritik bilgi Claude); insan değerlendirmesi değildir. Çıktı yoksa kayıt başarısız veya 0 sayılır. Kaynağın aynen kopyası SARI 18,5 ve BERTScore 0,856 alır; BERTScore kopyayı bütün sistemlerin üstünde veya onlara yakın puanladığı için sadeleştirme kalitesini ayırt etmez. V2.8 ağır hata yapmadan yalnız 15 metin sunar; bunlar neredeyse hiç sadeleşmemiştir (sadelik 1,07).*

**Tablo 2. Kritik bilgi başlıkları, Nihai motor, 50 val kaydı**

| Başlık | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy |
|---|---|---|---|---|---|---|---|---|
| İşlem | 40 | 4 | 5 | 1 | 0,909 | 0,889 | 0,899 | 0,820 |
| Koşul | 36 | 1 | 12 | 1 | 0,973 | 0,750 | 0,847 | 0,740 |
| Süre | 22 | 5 | 7 | 16 | 0,815 | 0,759 | 0,786 | 0,760 |
| Tutar/oran | 15 | 6 | 9 | 20 | 0,714 | 0,625 | 0,667 | 0,700 |
| Yükümlülük | 15 | 5 | 5 | 25 | 0,750 | 0,750 | 0,750 | 0,800 |
| Hak/yetki | 18 | 9 | 8 | 15 | 0,667 | 0,692 | 0,679 | 0,660 |
| Kısıtlama/yasak | 3 | 7 | 7 | 33 | 0,300 | 0,300 | 0,300 | 0,720 |
| Sonuç | 33 | 10 | 6 | 1 | 0,767 | 0,846 | 0,805 | 0,680 |
| Mikro (toplam) | 182 | 47 | 59 | 112 | 0,795 | 0,755 | 0,774 | 0,735 |
| Makro (ortalama) |  |  |  |  | 0,737 | 0,701 | 0,717 |  |

*Birim: kayıt × başlık (50 × 8 = 400 karar). Başlığın çıktıda ve referansta bulunup bulunmadığı karşılaştırılır; maddenin içerik doğruluğunu ölçmez. TN'ler nedeniyle accuracy tek başına yorumlanmaz.*

**Tablo 3. Kritik bilgi başlıkları, E3 ham model, 50 val kaydı**

| Başlık | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy |
|---|---|---|---|---|---|---|---|---|
| İşlem | 44 | 5 | 1 | 0 | 0,898 | 0,978 | 0,936 | 0,880 |
| Koşul | 15 | 0 | 33 | 2 | 1,000 | 0,312 | 0,476 | 0,340 |
| Süre | 4 | 3 | 25 | 18 | 0,571 | 0,138 | 0,222 | 0,440 |
| Tutar/oran | 13 | 3 | 11 | 23 | 0,812 | 0,542 | 0,650 | 0,720 |
| Yükümlülük | 14 | 8 | 6 | 22 | 0,636 | 0,700 | 0,667 | 0,720 |
| Hak/yetki | 11 | 0 | 15 | 24 | 1,000 | 0,423 | 0,595 | 0,700 |
| Kısıtlama/yasak | 1 | 4 | 9 | 36 | 0,200 | 0,100 | 0,133 | 0,740 |
| Sonuç | 36 | 9 | 3 | 2 | 0,800 | 0,923 | 0,857 | 0,760 |
| Mikro (toplam) | 138 | 32 | 103 | 127 | 0,812 | 0,573 | 0,672 | 0,662 |
| Makro (ortalama) |  |  |  |  | 0,740 | 0,515 | 0,567 |  |

*Birim: kayıt × başlık (50 × 8 = 400 karar). Başlığın çıktıda ve referansta bulunup bulunmadığı karşılaştırılır; maddenin içerik doğruluğunu ölçmez. TN'ler nedeniyle accuracy tek başına yorumlanmaz.*

**Tablo 4. Otomatik denetimin ağır anlam hatasını bulma başarısı**

| Karar | TP | FP | FN | TN | Precision | Recall [%95] | F1 | Özgüllük [%95] | Dengeli accuracy |
|---|---|---|---|---|---|---|---|---|---|
| E3 ilk üretimi (49): uyarı veya ret | 15 | 8 | 18 | 8 | 0,652 | 0,455 [0,30; 0,62] | 0,536 | 0,500 [0,28; 0,72] | 0,477 |
| E3 ilk üretimi (49): yalnız ret | 9 | 1 | 24 | 15 | 0,900 | 0,273 [0,15; 0,44] | 0,419 | 0,938 [0,72; 0,99] | 0,605 |
| Nihai motorun sunduğu metin (44): uyarı | 7 | 8 | 20 | 9 | 0,467 | 0,259 [0,13; 0,45] | 0,333 | 0,529 [0,31; 0,74] | 0,394 |
| Tek modül, E3 ilk üretimi: Sayısal | 1 | 1 | 32 | 15 | 0,500 | 0,030 [0,01; 0,15] | 0,057 | 0,938 [0,72; 0,99] | 0,484 |
| Tek modül, E3 ilk üretimi: Hukuki | 5 | 0 | 28 | 16 | 1,000 | 0,152 [0,07; 0,31] | 0,263 | 1,000 [0,81; 1,00] | 0,576 |
| Tek modül, E3 ilk üretimi: Olumsuzluk | 4 | 1 | 29 | 15 | 0,800 | 0,121 [0,05; 0,27] | 0,211 | 0,938 [0,72; 0,99] | 0,529 |
| Tek modül, E3 ilk üretimi: Taraf ve kip | 5 | 0 | 28 | 16 | 1,000 | 0,152 [0,07; 0,31] | 0,263 | 1,000 [0,81; 1,00] | 0,576 |
| Tek modül, E3 ilk üretimi: Anlamsal (NLI) | 5 | 7 | 28 | 9 | 0,417 | 0,152 [0,07; 0,31] | 0,222 | 0,562 [0,33; 0,77] | 0,357 |

*Olumlu sınıf ağır anlam hatasıdır; etiket ChatGPT okumasıdır (yapay zekâ). Dengeli accuracy 0,5 rastgele karar düzeyidir. Üçüncü satır, ret edilen metinler çıkarıldıktan sonra kalan kümedir.*

**Tablo 5. E1, E2, E3 ve motor sürümleri, aynı 15 val pilot kaydı**

| Sistem | Çıktı | Anlam korunan (YZ) | SARI | BERTScore (sunulan) | chrF | KBKO | F1 mikro | F1 makro | Madde chrF | Aynen kopya |
|---|---|---|---|---|---|---|---|---|---|---|
| V1 modeli | 15/15 | 1/15 | 48,5 | 0,802 | 68,6 | 0,889 | 0,805 | 0,671 | 0,352 | 0 |
| E1 | 14/15 | 4/15 | 50,1 | 0,835 | 70,1 | 1,000 | 0,776 | 0,668 | 0,365 | 0 |
| E2 | 15/15 | 5/15 | 51,9 | 0,840 | 73,3 | 1,000 | 0,761 | 0,610 | 0,385 | 0 |
| E3 | 15/15 | 6/15 | 53,6 | 0,852 | 74,6 | 1,000 | 0,677 | 0,599 | 0,253 | 0 |
| V2.6 | 11/15 | — | 26,0 | 0,842 | 45,5 | 0,778 | 0,557 | 0,496 | 0,190 | 8 |
| V2.7 | 14/15 | — | 38,3 | 0,854 | 71,3 | 1,000 | 0,750 | 0,733 | 0,330 | 6 |
| V2.8 | 4/15 | — | 31,8 | 0,845 | 29,3 | 0,278 | 0,416 | 0,414 | 0,119 | 0 |
| Nihai motor | 13/15 | — | 52,0 | 0,856 | 67,0 | 0,944 | 0,808 | 0,742 | 0,357 | 0 |

*V1, E1, E2 ve E3 ham model çıktısıdır (aynı istem ve üretim ayarı). V2.6-Nihai, E3 çıktısını işleyen motorlardır. Anlam puanı dört ham modelin birlikte okunduğu tek ChatGPT okumasıdır; motorlar o okumada yoktur. Ölçüt bütün çıktıyı (kritik bilgi dahil) kapsar; Tablo 1'deki accuracy ile karşılaştırılmaz. 15 kayıtta 1 kayıt 6,7 puandır; fark üstünlük kanıtı değildir.*

**Tablo 6. Eğitim ve doğrulama kaybı**

| Model | Eğitim kaydı | Adım | Seçilen epoch | Eğitim kaybı (epoch ort.) | Eğitim ortamındaki val kaybı | Yerel val kaybı, özgün val | Yerel val kaybı, düzeltilmiş val | Token doğruluğu, özgün val |
|---|---|---|---|---|---|---|---|---|
| V1 | 231 | 45 | 3 | 0,411 | 0,527 | 0,573 | 0,583 | 0,851 |
| E1 | 231 | 45 | 3 | 0,404 | 0,536 | 0,536 | 0,546 | 0,860 |
| E2 | 331 | 63 | 3 | 0,380 | 0,517 | 0,511 | 0,517 | 0,867 |
| E3 | 530 | 102 | 2 | 0,431 | 0,510 | 0,503 | 0,510 | 0,867 |

*Eğitim ortamındaki val kayıpları doğrudan karşılaştırılmaz: V1 ve E1 özgün val, E2 ve E3 düzeltilmiş val ile ölçüldü; V1 farklı eğitim kurulumundan gelir. Yerel sütunlarda dört model aynı veri ve ayarla (NF4, fp16) ölçüldü ve karşılaştırılabilir. Token doğruluğu öğretmen zorlamalıdır; metin doğruluğu değildir.*

**Tablo 7. İşlem süresi ve GPU belleği (RTX 3050, 6 GB)**

| Ölçüm | Değer |
|---|---|
| Nihai akış, toplam süre (41 kayıt): ortanca / ortalama / p90 / en uzun | 52 / 78 / 166 / 395 sn |
| Metin üretimi: ortanca / p90 | 37 / 122 sn |
| Denetim ve diğer (NLI CPU'da): ortanca / p90 | 13 / 27 sn |
| Tek denemede biten kayıt | 33/41 |
| İlk üretim hızı | 9,0 belirteç/sn |
| Tepe GPU belleği, ham model pilotu (4'lü toplu üretim) | 2,64 GB |
| Tepe GPU belleği, kayıp ölçümü | 3,87 GB |
| Tepe GPU belleği, nihai motor | ölçülmedi |

*Süreler 16 K0 ve 25 V2.9 koşusundandır. 9 kayıt ilk üretimini eski toplu pilottan aldığı için dışarıda kaldı. V2.9 sürelerinden E2 üretimi düşüldü; E2 adayının denetim süresi ayrılamadığından değerler üst sınırdır. İlk kayıtlarda model yükleme payı bulunabilir.*

**Tablo 8. Geçmişte görülmüş test kümesi, 48 kayıt: V2 sürecinde üretilen çıktılar**

| Sistem | Çıktı | SARI | BERTScore (sunulan) | chrF | KBKO | F1 mikro | F1 makro | Madde chrF |
|---|---|---|---|---|---|---|---|---|
| V1 modeli | 44/48 | 48,8 | 0,835 | 62,8 | 0,875 | 0,730 | 0,568 | 0,330 |
| E3 ham model | 45/48 | 51,2 | 0,851 | 66,9 | 0,850 | 0,650 | 0,509 | 0,254 |
| V2.8 | 14/48 | 29,0 | 0,834 | 33,9 | 0,375 | 0,294 | 0,297 | 0,091 |

*Bağımsız kanıt değildir. Nihai motor bu kümede çalıştırılmadı.*

**Tablo 9. V1 deneylerinin kayıtlı metrikleri, aynı 48 test kaydı**

| Sistem | Geçerli JSON | SARI (V1 tanımı) | BERTScore (mBERT) | KBKO (kayıt ort.) | F1 mikro | Madde chrF |
|---|---|---|---|---|---|---|
| Eğitimsiz, birkaç örnekli | 0,875 | 35,0 | 0,698 | 0,889 | 0,694 | 0,199 |
| V1 LoRA, verinin %25'i | 0,646 | 36,7 | 0,517 | 0,806 | 0,562 | 0,199 |
| V1 LoRA, verinin %50'si | 0,938 | 47,1 | 0,761 | 0,910 | 0,687 | 0,334 |
| V1 LoRA, verinin %75'i | 0,958 | 49,6 | 0,787 | 0,896 | 0,762 | 0,356 |
| V1 LoRA, tüm veri | 0,938 | 49,3 | 0,769 | 0,948 | 0,726 | 0,356 |
| V1 LoRA + anlam koruma | 1,000 | 51,0 | 0,815 | 0,990 | 0,758 | 0,391 |

*Dosyadan okundu, yeniden hesaplanmadı. SARI kayıt ortalaması, KBKO kayıt ortalaması ve BERTScore farklı modelle hesaplandığı için önceki tablolarla yan yana konmaz.*

**Tablo 10. Taraf normalizasyonu, 16 val kaydı (keşifsel; ağır hata Claude okuması)**

| Kol | Ağır hata | Çıktı yok | SARI | KBKO | Madde chrF |
|---|---|---|---|---|---|
| K0 (normalizasyon yok) | 8 | 2 | 51,6 | 1,000 | 0,365 |
| A (normalizasyon var) | 7 | 2 | 48,7 | 0,875 | 0,340 |

*Bu okuma Tablo 1'deki ChatGPT okumasından ayrıdır; ağır hata sayıları birleştirilmez.*

**Tablo 11. Hangi sonuçlar birbiriyle karşılaştırılabilir**

| Küme | İçerdiği sistemler | Durum |
|---|---|---|
| 50 val | E3 ham, V2.8, V2.9, Nihai | Karşılaştırılabilir (geliştirme verisi) |
| 15 val pilot | V1, E1, E2, E3 ham; V2.6-Nihai | Karşılaştırılabilir; çok küçük örneklem |
| Yerel val kaybı | V1, E1, E2, E3 | Karşılaştırılabilir |
| Eğitim ortamı val kaybı | V1, E1 / E2, E3 | Gruplar arası karşılaştırılamaz (val sürümü farklı) |
| 48 test, V2 süreci | V1, E3 ham, V2.8 | Kendi içinde karşılaştırılabilir; test daha önce görüldü |
| 48 test, V1 kayıtları | Eğitimsiz, V1 LoRA türleri | Kendi içinde karşılaştırılabilir; metrik tanımları farklı |
| 16 val, kol A | K0, A | Kendi içinde karşılaştırılabilir; ayrı okuyucu |
| val ile test | — | Karşılaştırılamaz (farklı kayıtlar) |

**Tablo 12. Hesaplanamayan metrikler ve nedenleri**

| Metrik | Neden |
|---|---|
| İnsan değerlendirmesine dayalı accuracy, kappa | İnsan puanı yok; kapsam dışı bırakıldı |
| Nihai motorun bağımsız test sonucu | Görülmemiş test verisi yok; mevcut testte de çalıştırılmadı |
| E1 ve E2 için 50 kayıtlık accuracy, F1, SARI | Yalnız 16 pilot kaydında çıktı üretilmiş; yeni üretim yapılmadı |
| V2.6 ve V2.7 için anlam doğruluğu | Karşılaştırılabilir okuma puanı kaydedilmemiş |
| V2 çıktıları için standart BERTScore (mBERT) | bert-base-multilingual-cased proje önbelleğinde yok; indirilmedi. Yerine projedeki mDeBERTa ile yerel uyarlama verildi |
| Madde düzeyinde TP, FP, FN | Çıktı ve referans maddeleri arasında elle eşleme yok; başlık düzeyi, madde chrF ve YZ puanı kullanıldı |
| Nihai motorun tepe GPU belleği | Koşu sırasında kaydedilmemiş; yalnız ham model ölçümleri var |
| Eğitim süresi ve eğitim GPU belleği | Eğitim günlüklerinde kayıt yok |
| Standart araçla doğrulanmış SARI | Yerel uygulama EASSE ile karşılaştırılmadı |
