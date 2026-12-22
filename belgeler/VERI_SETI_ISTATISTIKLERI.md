# Veri seti istatistikleri

Bu belge paket için veri dosyalarından hesaplandı. Test kümesinin metinleri açılmadı; test sayıları yalnız `split_listesi.csv` dosyasındandır.

## Banka dağılımı

| Küme | Toplam | Akbank | Garanti BBVA | İş Bankası |
|---|---|---|---|---|
| V1/E1 train | 231 | 115 | 116 | 0 |
| E2 train | 331 | 185 | 138 | 8 |
| E3 train | 530 | 276 | 147 | 107 |
| val (özgün) | 50 | 22 | 28 | 0 |
| val (düzeltilmiş) | 50 | 22 | 28 | 0 |
| test | 48 | 22 | 26 | 0 |

## Belge kategorisi dağılımı

| Kategori | V1/E1 train | E2 train | E3 train | val (özgün) | val (düzeltilmiş) | test |
|---|---|---|---|---|---|---|
| Bankacılık Hizmetleri | 41 | 56 | 144 | 9 | 9 | 8 |
| Hesap ve Mevduat | 39 | 91 | 114 | 8 | 8 | 8 |
| Konut Finansmanı | 32 | 46 | 61 | 7 | 7 | 6 |
| Kredi Kartı | 40 | 52 | 102 | 9 | 9 | 9 |
| Kredili Mevduat | 31 | 32 | 38 | 7 | 7 | 6 |
| Taşıt Kredisi | 13 | 16 | 24 | 6 | 6 | 4 |
| Tüketici Kredisi | 35 | 38 | 47 | 4 | 4 | 7 |

## Metin uzunluğu (sözcük)

| Küme | Kaynak ortalama | Kaynak ortanca | Kaynak en az-en çok | Sade ortalama | Sade / kaynak |
|---|---|---|---|---|---|
| V1/E1 train | 73,6 | 59,0 | 32-199 | 65,3 | 0,89 |
| E2 train | 75,3 | 66,0 | 32-199 | 67,3 | 0,89 |
| E3 train | 71,8 | 63,0 | 32-199 | 63,6 | 0,89 |
| val (özgün) | 80,7 | 63,0 | 36-197 | 69,7 | 0,86 |
| val (düzeltilmiş) | 80,7 | 63,0 | 36-197 | 70,7 | 0,88 |

## Kritik bilgi başlıklarının dolu olduğu kayıt sayısı

| Başlık | V1/E1 train | E2 train | E3 train | val (özgün) | val (düzeltilmiş) |
|---|---|---|---|---|---|
| islem | 224 | 324 | 523 | 45 | 45 |
| kosul | 205 | 203 | 239 | 48 | 47 |
| sure | 103 | 102 | 113 | 29 | 27 |
| tutar_oran | 88 | 99 | 121 | 24 | 23 |
| yukumluluk | 96 | 140 | 222 | 20 | 20 |
| hak_yetki | 116 | 174 | 268 | 26 | 25 |
| kisitlama_yasak | 45 | 92 | 167 | 10 | 10 |
| sonuc | 182 | 231 | 327 | 39 | 39 |
| Toplam madde | 1744 | 2054 | 2761 | 403 | 386 |

## Notlar

- Düzeltilmiş val, özgün val ile aynı 50 kaydı içerir; 21 kaydın referansı değişmiştir. Raporlanan otomatik metrikler özgün val iledir.
- İş Bankası kayıtları yalnız E2 ve E3 eğitim verisindedir; val ve testte yoktur.
- E3 eğitim verisi: E2 (331) + 199 yeni kayıt = 530. Hazırlanan 200 kaydın biri sorumluluk belirsizliği nedeniyle çıkarıldı (`E3_hazirlik/E3_BILGI.json`). `E3_hazirlik/README.md` 531 kayıtlık öneri aşamasını anlatır.
- Bölmeler arası yakın benzerler (üç sözcüklük dizi Jaccard): train 6-val 199 (0,78), train 214-test 20 (0,62), train 344-val 199 (0,51), train 266-val 109 (0,50). Kaynak: `v1_denetim`, PROJE_DURUMU bölüm 5 ve 16.
- E3 için eklenen kayıtların sade metinlerini yapay zekâ (Claude) yazdı (`E3_hazirlik/README.md`). E2 kayıtları için belgede yalnız "elle yazıldı" denir; yazarı raporda netleştirin. İkisinde de bağımsız hukukçu incelemesi yapılmadı.
- Tam veri dosyaları (`*.jsonl`) ve bütün metinleri içeren inceleme dökümleri pakete konmadı.

---
Belgedeki bazı dosya yolları ayrı rapor kanıt paketine aittir.
