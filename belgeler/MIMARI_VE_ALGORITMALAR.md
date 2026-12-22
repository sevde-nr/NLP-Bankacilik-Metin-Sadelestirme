# Sistem mimarisi ve algoritmalar

Kaynak kodun açıklama satırları ve sabitlerinden derlendi; kod `kaynak_kod/` içindedir.

## Akış (nihai motor)

```
Kaynak metin
 -> Qwen2.5-3B-Instruct + E3 adaptörü (NF4, FP16)  -> JSON: sade metin + kritik bilgiler
 -> Bozuk üretim denetimi  -> sayı, hukuki ifade, olumsuzluk, taraf/kip, NLI denetimleri
 -> GECTI / UYARILI: aday seçilir
 -> KALDI: yeniden üretim (anlam hatasında ipuçlu 1, bozuk çıktıda örneklemeli en çok 2 deneme)
 -> Kritik bilgi onarma ve kaynaktan tamamlama
 -> Taslak + denetim raporu   (otomatik onay kapalı)   |   aday kalmazsa RED, taslak yok
```

Taraf normalizasyonu ve E2 yedeği kodda vardır ama nihai motorda **kapalıdır**.

## Üretim
- İlk deneme belirlenimci, tekrar cezası 1,05. İpuçlu deneme: tekrar cezası 1,0, hata türü istemde açıklanır. Örneklemeli deneme: tekrar cezası 1,0, T=0,7, top_p=0,95, tohum 1000 ve 1001.
- Belirteç sınırı: en az 512, kaynağın 5 katı, en çok 1400.

## Denetimler
| Modül | Yöntem | Temel sabitler |
|---|---|---|
| `bozuk_uretim_v29` | Art arda tekrar, kesilme, yabancı alfabe, geçersiz JSON, aşırı uzunluk | 3 tekrar; uzunluk oranı 0,25-1,9 |
| `sayi_normalizasyonu` | Yazı ve rakamla sayı, tarih, süre, tutar ve oranı ortak biçime çevirip karşılaştırır; eksik, yeni, çelişkili ve yer değiştirmiş sayıyı ayırır | kural tabanlı |
| `hukuki_kontrol` | Hak, yasak, zorunluluk, sınır, istisna gibi öğeleri desenle çıkarır; taraf-eylem ve bağlaç modüllerini içerir | kural tabanlı |
| `olumsuzluk_kontrolu` | Aynı kökten eylemleri eşler, olumlu/olumsuz yön değişimini arar | örtüşme 0,5; yüksek 0,6 |
| `taraf_kip_v29` | Kişi ve iyelik eklerini tarafa çevirir ("-ebiliriz" banka, "-ebilirsiniz" müşteri); (taraf, kip, kök) üçlülerini karşılaştırır | bağlam 0,25; kurallar yalnız train ile yazıldı |
| `anlamsal_kontrol` | mDeBERTa-v3 mnli-xnli ile iki yönlü çıkarım, CPU | çelişki ve destek 0,80 (kalibre edilmedi) |

Durum: ret nedeni varsa KALDI, uyarı varsa UYARILI, yoksa GECTI. **GECTI "sorun bulunamadı" demektir, "anlam korundu" demek değildir.**

## Aday seçimi
KALDI olmayan adaylar sırayla şu ölçütlerle karşılaştırılır: teknik durum, az uyarı, az denetlenemeyen alan, metnin gerçekten değişmiş olması (benzerlik < 0,95). Ağırlıklı puan kullanılmaz; ret nedeni başka bir ölçütle telafi edilemez.

## Kritik bilgi (`kritik_v29`)
1. Kural çıkarımı: desenler train referanslarında kesinliği en az 0,75 ise eklendi, 0,50'nin altındaysa çıkarıldı.
2. Onarma: kaynakla çelişen model maddesi atılır, nedeni kaydedilir.
3. Tamamlama: modelin boş bıraktığı başlığa kaynaktan aynen cümle eklenir. Bu yüzden eklenen maddeler sadeleşmemiştir ve başlık seçimi yanlış olabilir.

## Metrikler (`metrikler_v29`)
Derlem düzeyi SARI (EASSE tanımı izlendi, paketle doğrulanmadı), KBKO (birimli tam öğe eşleşmesi, mikro ortalama), başlık F1, madde chrF.

## Sürümler
V1: tek model, sayı puanına göre en çok 4 örnekleme. V2.1-V2.4: denetim modülleri. V2.5: üretim ayarı deneyleri. V2.6-V2.8: kural ağırlıklı hibrit. V2.9: model adayı öncelikli hibrit ve yeniden üretim. V2.10: V2.9 + denenen taraf normalizasyonu; nihai motor bu sürümün normalizasyonsuz ayarıdır.

---
Belgedeki bazı dosya yolları ayrı rapor kanıt paketine aittir.
