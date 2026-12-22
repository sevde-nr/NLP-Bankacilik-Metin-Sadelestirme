# Veri v2 ve genişletilmiş sürüm: inceleme özeti (ÖNERİ, onaylanmadı)

Tarih: 2026-12-19. Hiçbir dosya onaylanmış veri setine aktarılmadı. `01_Orijinal_Proje\nlp_proje_v2\nlp_proje\{train,val}.jsonl` salt okunur kaldı (SHA-256 her çalıştırmada denetlendi). `test.jsonl` açılmadı, kopyalanmadı.

## Klasörler
- `v2_duzeltme_oneri/` → yalnızca düzeltme: `train.jsonl` (231), `val.jsonl` (50), `degisiklik_kaydi.csv` (151 satır, `onay` sütunu sizin için), `ozet.json`.
- `v2_genis_oneri/` → v2 düzeltme + 100 yeni kayıt (yalnızca train; 1. tur 32 + 2. tur 68): `train.jsonl` (331), `val.jsonl` (v2 ile aynı 50).
- `yeni_kayit_oneri/` → `yeni_kayitlar.jsonl`, `kaynak_izlenebilirlik.csv` (aday id, belge, URL, kaynak SHA-256, `onay`), `aday_kisa_liste*.csv` (1. tur, 57 aday), `aday_uzun_liste_3.csv` (2. tur, 135 aday; seçim elle). `kaynak_izlenebilirlik.csv`'de `tur` sütunu 1/2.
- `inceleme_metinleri.md` → elle yazılan her metin kaynağıyla yan yana (D5, kritik düzeltmeleri, yeni kayıtlar).
- `kalite_raporu.json`, `araclar/` (üretici betikler; v1'e dokunmaz).

## Ne yapıldı
| Kalem | Kapsam | Yöntem |
|---|---|---|
| D1/D2/D4 + hitap | 48 öneri (önceki CSV) | Aynen uygulandı; ID 56 seçenek A ("…Kambiyo Gider Vergisini sizin ödemeniz gerekir"), ID 31 edilgen ("Hesap vadeden önce kapatılırsa") |
| D5 | 20 kayıt (kaynağa benzerlik ≥ 0,80) | Elle yeniden sadeleştirildi; benzerlik 0,80-0,93 → 0,34-0,72 |
| Kritik ters istisna | train 6, train 344, val 279 | İstisna koşul gibi yazılmıştı (E1'deki 199/279 hatalarının veri kaynağı); kisitlama_yasak'a taşındı |
| D3 | 87 değişiklik | Yalnızca güvenli silme: daha özgül başlıkta kökleri kendisini tamamen kapsayan bilgi varsa; olumsuzluk imzası aynı olmalı; `islem` ve `kosul` dokunulmaz/koruyucu değil |
| Yeni kayıt, 1. tur | 32 (Akbank 17, Garanti 7, İş Bankası 8) | E1 hata türlerine göre seçildi, kılavuza göre yazıldı |
| Yeni kayıt, 2. tur | 68 (Akbank 53, Garanti 15; İş Bankası alınmadı) | 135 adaylık uzun listeden elle seçildi (`araclar/aday_sec_genis.py`, `aday_sec.py` süzgeçleri aynen + en az 1 öncelik yapısı, belge başına ≤5, ilk 32 ile 3-gram Jaccard < 0,4); `araclar/yeni_kayit_taslak_2.json` |

## Kalite (otomatik + elle)
| | v1 train | v2 train | geniş train | v1 val | v2 val |
|---|---|---|---|---|---|
| Kritik tekrar | %49 | %42 | %38 | %51 | %47 |
| Kaynağa benzerlik ≥ 0,80 | 17 | 0 | 0 | 3 | 0 |
| Kritikteki sayı sade metinde yok | 1 | 0 | 0 | 1 | 0 |
| Şema hatası / train-val ortak grup | 0 / 0 | 0 / 0 | 0 / 0 | – | – |

- Değişen 59 sade metinde sayısal, hukuki ve olumsuzluk kontrolleri **yeni uyarı üretmiyor**; 15 kayıtta uyarı azaldı.
- Yeni kayıtlar: v2 train/val ile en yüksek üç kelimelik Jaccard 0,246; kendi aralarında ≥ 0,30 yok; eski etiketleme havuzuyla (350 kaynak, test kaynakları dahil; `test.jsonl` açılmadan) < 0,30.
- Otomatik kontroller elle yazımda kaçan **7 gerçek hatayı** yakaladı ve düzeltildi ("ve" → "ya da" iki kez, "ve/veya" kısaltması üç kez, "hariç" kaybı, kip ifadesi). Kalan 5 uyarı okunarak yanlış alarm olarak işaretlendi: 10216 (açıklama parantezi), 10658 ve 12035 ("-mazsa" olumsuzluğu tanınmıyor), 10863 ve 11316 (paragraf numarası, kılavuz 3.5).
- Elenen adaylar: cümle ortasında başlayan/biten, başlık veya imza artığı taşıyan parçalar (kaynak kırpılmadığı için), birbirinin kopyası olanlar, kategori uyuşmazlığı (menkul kıymet ödünç, repo), dağılım için 2 İş Bankası.

## 2. tur (68 kayıt) kalite kontrolü
- Elle seçim: 135 adayın her biri okundu; 67'si elendi. Gerekçeler: kategori uyuşmazlığı (menkul kıymet emri, repo, ödünç piyasası metinleri "Kredi Kartı"/"Kredili Mevduat" etiketli), form boşluğu ("……"), cümle ortasında başlayan veya kesilen parça, imza/form artığı, örnek hesap tablosu, kaynağa zaten çok yakın kısa metin (gerçek sadeleştirme olmaz), aynı hükmün başka belgedeki kopyası.
- Anlamsal kopya: 3453, 1. turdaki 12738 ile aynı hüküm (sebepsiz zenginleşme) çıktı (Jaccard 0,35); çıkarıldı, yerine 2616 yazıldı.
- Her kayıt kaynakla karşılaştırıldı: taraf, kip (-ir / -ebilir), "ve"/"veya"/"ve/veya", hariç/dışında/haricinde, sayılar, atıflar (5464, 5490, 7201 sayılı Kanun, 15. madde, 17. ve 18. maddeler) korunarak yazıldı; paragraf numaraları yazılmadı (kılavuz 3.5).
- Otomatik kontrollerin yakaladığı ve düzeltilen gerçek sorunlar: 2 açıklama parantezi yeni sayı/olumsuzluk ekliyordu ("iki kez", "geri dönülemez") → değiştirildi; "yurt dışında" istisna gibi okunuyordu → "yabancı ülkelerde"; "dışındaki/dışında" kaynakla eşitlendi (3); "gerekir" zorunluluk sözlüğünde yok, kaynağın zorunluluğu kayboluyor görünüyordu → "-malıdır/zorunludur" (5); 94'te "geçemez" → kaynaktaki "geçmeyecek oranda"; 2920 kaynağa çok yakındı (0,91) → yeniden yazıldı (0,52).
- Kalan uyarılar okundu, yanlış alarm: hukuki 9 (10063, 10170, 10263, 12625, 12729, 12798, 12903, 12934, 13027: kaynaktaki "-amayacaktır", "yetkimiz bulunmaktadır", "hakkı mevcut", "sahibiz" kalıpları sözlükte tanınmıyor, sade metindeki eşdeğeri tanınıyor); sayısal 16 (paragraf numarası; 13372'de "Madde 14.7-" başlığı). Olumsuzluk uyarısı yok.
- Sonuç: 68 kayıtta şema hatası yok; kritikteki her sayı sade metinde; kaynağa benzerlik 0,39-0,76 (ort. 0,59); v2 train/val ile en yüksek Jaccard 0,296; 100 yeni kayıt kendi aralarında ≥ 0,30 yok; geniş train kritik tekrar %38.
- Öncelik yapısı dağılımı (2. tur, bir kayıt birden çok): olumsuzluk/istisna 53, koşul yönü 23, hak-yetki-yükümlülük 15, sayısal/kip 10, ihbar/tahsilat 8, iade kapsamı 1, taraf 1. Taraf ve iade kapsamı adayları havuzda tükendi (kalanlar kategori dışı yatırım metinleri).

## Karar bekleyen noktalar
1. **Onay:** `degisiklik_kaydi.csv` ve `kaynak_izlenebilirlik.csv` `onay` sütunları (veya toplu onay).
2. **Kritik tekrar (%41, hedef < %10):** Kalan tekrar çiftlerinin %60'ı (286/475) `islem` konu satırından, kalanın çoğu kılavuzun izin verdiği koşul-hüküm bağlantısından. Seçenekler: (a) `islem`'i konu başlığı kabul edip ölçüden çıkarmak, (b) yaklaşık 190 kaydın kritik bilgisini elle yeniden düzenlemek (birkaç saat inceleme).
3. **İş Bankası kayıtları (8):** Val/test'te yok; dağılım farkı. Tutmak veya çıkarmak.
4. **Kategori ve banka dağılımı (geniş train):** Hesap ve Mevduat 47 → 91 (%27; val'de %16), Akbank 185 / Garanti 138. 2. turun 44'ü Hesap ve Mevduat; temiz havuzun %38'i bu kategoride. Seçenek: olduğu gibi kullanmak veya 2. turdaki Hesap ve Mevduat kayıtlarından bir kısmını çıkarmak (öneri listesi istenirse hazırlanır).

## Sınırlamalar
- Elle yazılan tüm metinler tek yazara (Claude) aittir; hukukçu değerlendirmesi değildir. İnsan incelemesi olmadan eğitime alınmamalıdır.
- Taşıt Kredisi ve Tüketici Kredisi yeni kayıtları az (toplam 3 + 3); temiz aday havuzu bu kategorilerde dar.
- Val düzeltildiği için E2 val loss'u E1 ile doğrudan karşılaştırılamaz: E2 hem v1 val hem v2 val ile ölçülmeli. Pilot 15 kayıt kaynağa göre okunduğu için etkilenmez.
- E2 düzeltme ve genişletme etkisini ayırmak için iki eğitim gerekir: E2a (v2 düzeltme) ve E2b (v2 geniş).
