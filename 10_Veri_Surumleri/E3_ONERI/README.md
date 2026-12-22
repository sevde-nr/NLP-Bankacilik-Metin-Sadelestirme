# E3_ONERI — 200 yeni eğitim kaydı [ÖNERİ, onay bekliyor]

Tarih: 2026-12-19. Eğitim başlatılmadı. E2_FINAL, val ve test değiştirilmedi; test kümesi açılmadı.

## Sonuç
- `yeni_kayitlar.jsonl`: 200 kayıt (ID 10000 + havuz genel_aday_id, grup `y<id>`)
- `train.jsonl`: 531 = E2_FINAL train 331 (aynen, aynı sıra) + 200
- `val.jsonl`: 50, E2_FINAL val ile bayt-bayt aynı
- Test: 48 (dokunulmadı) → toplam 629

## Dosyalar
| Dosya | İçerik |
|---|---|
| kaynak_izlenebilirlik.csv | kayıt başına banka, belge, dosya, kaynak URL, havuz grupları, E3 hedef grubu, kaynak metin SHA-256 |
| kalite_kontrol_raporu.md, kalite_raporu_grup1..4.json | grup sonrası kalite kontrolleri (grup4 = 200 kaydın tamamı) |
| benzerlik_grup_cakisma_raporu.md | ID/grup çakışması, Jaccard, kaynağa yakınlık |
| dagilim_raporu.md | E3 hedef grubu, banka, kategori, belge dağılımı |
| otomatik_uyarilar.csv / otomatik_uyarilar_inceleme.csv | 115 uyarı, her biri için karar ve gerekçe |
| inceleme_metinleri.md | 200 kaydın orijinal, sade, kritik ve kaynak bilgisi |
| aday_havuzu_e3.csv | seçim yapılan 375 adaylık havuz |
| gruplar/ | grup taslakları (grup1..4_taslak.json), grup_atama.json, uyari_inceleme.json |
| araclar/ | e3_aday_havuz.py, e3_uret_kontrol.py, e3_uyari_inceleme.py, e3_rapor.py |

## Süreç
1. Havuz: eski klasördeki `ana_havuz_kalite_siniflandirma.csv` (salt okunur), A_TEMIZ, 35–130 kelime, parça/başlık/imza/form süzgeçleri, E2'de kullanılan 100 aday hariç; E2_FINAL train+val ve etiketli 350 kaynakla 3-gram Jaccard < 0,30; havuz içi ≥ 0,40 yakın tekrar elendi → 375 aday.
2. Adaylar tek tek okundu; yanlış etiketli (aracı kurum metinleri), ücret tabloları, form/imza parçaları, yarım cümleler, seçilmiş veya E2'deki hükümlerin neredeyse aynısı olan adaylar alınmadı.
3. 50'şer kayıtlık 4 grup elle sadeleştirildi (YAZIM_KILAVUZU). Her grup sonrası mevcut sayısal, hukuki (taraf-eylem ve mantıksal bağlaç dahil), olumsuzluk ve kategori kontrolleri, hitap, kanun no, kaynağa yakınlık (≥0,80), Jaccard kontrolleri çalıştırıldı. Gerçek sorunlar düzeltildi; yanlış alarmlar gerekçeyle kaydedildi.
4. Kontrol araçları değiştirilmedi; yalnızca E3'e özel üretim/rapor betikleri yazıldı.

## Sınırlamalar ve karar bekleyen noktalar
- Hedef grup dağılımı tam tutmadı (her kayda tek birincil grup atandı): G1 istisna/cayma 21/35, G4 koşul-sonuç 26/30, G7 çoklu koşul 13/15 eksik; G2 43/35, G5 38/30, G6 28/25 fazla. Havuzda kalan uygun cayma/istisna kaynağı tükendi; benzer kayıtlarla doldurulmadı.
- Banka dengesi: yeni kayıtlar İş Bankası 99, Akbank 92, Garanti 9 (havuzda Garanti adayı ~20). İş Bankası val/test'te yok; E3 train'de 107 kayıt.
- Sayfa numarası havuzda yok ("kaynakta yok"); izlenebilirlik belge, dosya, URL ve metin SHA-256 ile sağlanır.
- 12963 ve 13165'te havuz metnindeki sayfa üst bilgisi (adres/MERSİS) orijinalden çıkarıldı; hüküm metni değişmedi.
- 11419/11886 Jaccard 0,306 (farklı banka ve tutar) gerekçeli tutuldu; istenirse çıkarılabilir.
- Tek yazar (Claude); insan incelemesi bekliyor. Otomatik kontrol sözlükleri bazı kalıpları (ör. "gerektiğini", "-acaktır", "hakkı bulunduğunu") algılamıyor; bu uyarılar elle değerlendirildi.
