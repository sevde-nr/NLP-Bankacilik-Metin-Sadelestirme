# Veri seti

## Nasıl hazırlandı

1. **Toplama.** Web scraping proje kapsamında araştırmacı tarafından gerçekleştirildi. Bankaların kamuya açık sayfalarından 131 PDF belge (sözleşme ve bilgilendirme formu) indirildi: Garanti BBVA 38 (11 Ekim 2026), İş Bankası 41 (17 Ekim 2026), Akbank 52 (18 Ekim 2026). Kod: `scraping/`. Toplama sırasındaki paket sürümleri kaydedilmedi; `scraping/requirements.txt` mevcut ortamın sürümlerini verir. Temizleme ve seçim sonrası havuzda 4.149 aday metin vardır (Akbank 2.325, İş Bankası 1.545, Garanti BBVA 279).
2. **İlk 329 kayıt.** Bu havuzdan araştırmacı tarafından manuel hazırlandı (Garanti BBVA 170, Akbank 159).
3. **Sonraki 299 kayıt.** Aynı havuz üzerinden yapay zekâ desteğiyle hazırlandı: E2 için 100, E3 için 199 kayıt. Kod ve raporlar: `10_Veri_Surumleri/`. E3 için hazırlanan 200 kayıttan biri, kaynağındaki sorumluluk belirsizliği nedeniyle çıkarıldı.

Genişletme kayıtları ve otomatik kontrolleri bağımsız bir hukukçu tarafından incelenmedi.

## Nihai set: 628 kayıt

| Bölüm | Kayıt | Akbank | Garanti BBVA | İş Bankası |
|---|---:|---:|---:|---:|
| Eğitim | 530 | 276 | 147 | 107 |
| Doğrulama | 50 | 22 | 28 | 0 |
| Test | 48 | 22 | 26 | 0 |

| Kategori | Eğitim | Doğrulama | Test |
|---|---:|---:|---:|
| Bankacılık Hizmetleri | 144 | 9 | 8 |
| Hesap ve Mevduat | 114 | 8 | 8 |
| Kredi Kartı | 102 | 9 | 9 |
| Konut Finansmanı | 61 | 7 | 6 |
| Tüketici Kredisi | 47 | 4 | 7 |
| Kredili Mevduat | 38 | 7 | 6 |
| Taşıt Kredisi | 24 | 6 | 4 |

## Sürümler

| Dosya | Kayıt | Kullanım |
|---|---:|---|
| `veri/nihai_628/{train,val,test}.jsonl` | 530 / 50 / 48 | Nihai set. `val` düzeltilmiş doğrulama sürümüdür |
| `01_Orijinal_Proje/nlp_proje_v2/nlp_proje/{train,val,test}.jsonl` | 231 / 50 / 48 | V1 ve E1 eğitimi. **Raporlanan metrikler buradaki özgün `val` iledir** |
| `10_Veri_Surumleri/E2_FINAL/train.jsonl` | 331 | E2 eğitimi |
| `10_Veri_Surumleri/E3_FINAL/val.jsonl` | 50 | Düzeltilmiş doğrulama; E2 ve E3 eğitiminde ve duyarlılık hesabında kullanıldı |

İki doğrulama sürümü aynı 50 kaydı içerir; 21 kaydın referansı farklıdır. Test dosyası iki yerde aynıdır.

## Kayıt biçimi

`veri/ornek_kayit.jsonl` uydurma bir örnektir.

| Alan | Açıklama |
|---|---|
| `id`, `grup` | Kayıt numarası; aynı gruptaki kayıtlar tek bölümde tutulur |
| `banka`, `kategori` | Kaynak banka ve belge kategorisi |
| `orijinal`, `sade` | Banka metni ve sadeleştirilmiş hâli |
| `kritik` | 8 başlık: `islem`, `kosul`, `sure`, `tutar_oran`, `yukumluluk`, `hak_yetki`, `kisitlama_yasak`, `sonuc` |

## Kaynak bağlantıları

`veri/kaynak_dizini.csv` 628 kaydın bölümünü, aşamasını, belge adını, bağlantısını ve kaynak metnin SHA-256 özetini verir.

| `baglanti_yontemi` | Kayıt | Anlamı |
|---|---:|---|
| `hazırlık kaydı` | 299 | Bağlantı, kayıt hazırlanırken yazıldı |
| `metin birebir eşleşti` | 236 | İlk 329 kayıtta bağlantı saklanmamıştı; metin, toplama havuzuyla birebir eşleştirilerek bulundu |
| `metin birden çok belgede var` | 93 | Aynı metin birden çok belgede geçiyor; hangisinden alındığı bilinmiyor, bütün adaylar yazıldı |

İndirme tarihleri, indirilen dosyaların tarihlerine dayanır. Bağlantıların bugün açılıp açılmadığı denetlenmedi.

## Paylaşım izni

Banka belgeleri kamuya açıktır, ancak yeniden yayımlama izni **belirsizdir**; ayrıca izin alınmamıştır. Bu yüzden şu içerikler `.gitignore` ile GitHub dışında tutulur:

- bütün `*.jsonl` veri dosyaları (sade metin ve kritik bilgiler, banka metninin türevi olduğu için dahil),
- kaynak metni içeren model çıktıları (`V29/sonuclar/gpu_val*`, `V210/sonuclar`, `olcum_v25/e3`, `olcum_v28` altındaki ilgili dosyalar),
- hazırlık taslakları (`10_Veri_Surumleri/araclar/*.json`, `E3_ONERI/gruplar/`) ve içinde metin geçen iki düzeltme betiği (`veri_v2_oneriler.py`, `veri_v2_hitap.py`).

Paylaşmak için bankalardan izin alınması veya hukuki görüş gerekir.

## Bilinen sorunlar

- İş Bankası doğrulama ve testte yoktur; banka ve kategori dağılımı dengeli değildir.
- "Koşul" başlığı ilk eğitim verisinin %89'unda, nihai eğitim verisinin %45'inde doludur.
- Bölümler arası yakın benzerler (üç sözcüklük dizi, Jaccard): eğitim 6 - doğrulama 199 (0,78), eğitim 214 - test 20 (0,62), eğitim 344 - doğrulama 199 (0,51), eğitim 266 - doğrulama 109 (0,50).
- Test kümesi önceki sürümlerin değerlendirmesinde görüldü; yeni bir çalışma için bağımsız test sayılmaz.
