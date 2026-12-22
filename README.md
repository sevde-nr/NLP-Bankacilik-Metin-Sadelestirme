# Türkçe Bankacılık Metinlerinin Sadeleştirilmesi

Bankacılık sözleşmelerindeki uzun ve ağır ifadeleri sade Türkçeye dönüştüren, metindeki kritik bilgileri başlıklar hâlinde çıkaran bir doğal dil işleme sistemi. TÜBİTAK 2209-A araştırma çalışması kapsamında geliştirilmiştir.

> Akademik araştırma prototipidir. Çıktılar hata içerebilir; orijinal metinle doğrulanmalıdır. Hukuki veya finansal danışmanlık niteliği taşımaz.

## Özellikler

- Sözleşme metnini sade Türkçeye dönüştürme
- Sekiz başlıkta kritik bilgi çıkarımı: işlem, koşul, süre, tutar/oran, yükümlülük, hak/yetki, kısıtlama/yasak, sonuç
- Sayı, hukuki ifade, olumsuzluk, taraf ve anlam için otomatik denetim
- Kontrol edilmesi gereken noktaları gösteren Streamlit arayüzü
- Tamamen yerel çalışma: girilen metin bilgisayardan çıkmaz

## Teknolojiler

Python 3.12 · PyTorch · Transformers · PEFT (QLoRA) · bitsandbytes · Qwen2.5-3B-Instruct · mDeBERTa-v3 (NLI) · Streamlit · Requests · BeautifulSoup · PyMuPDF

## Sistem mimarisi

```
Banka metni
  → Qwen2.5-3B-Instruct + E3 QLoRA adaptörü
  → Otomatik denetim (kural tabanlı modüller + NLI)
  → Gerekirse yeniden üretim
  → Kritik bilgilerin kaynakla karşılaştırılması ve tamamlanması
  → Sade metin, kritik bilgiler, kontrol noktaları
```

Ayrıntı: [Mimari ve algoritmalar](belgeler/MIMARI_VE_ALGORITMALAR.md)

## Veri seti

Veri havuzu, proje kapsamında araştırmacı tarafından Akbank, Garanti BBVA ve İş Bankası'nın kamuya açık belgelerinden web scraping ile toplandı. İlk 329 kayıt manuel hazırlandı. Sonraki 299 kayıt, mevcut havuz üzerinden yapay zekâ desteğiyle hazırlandı.

| Eğitim | Doğrulama | Test | Toplam |
|---:|---:|---:|---:|
| 530 | 50 | 48 | 628 |

Banka metinlerinin yeniden paylaşım izni belirsiz olduğundan tam metinler depoda yer almaz. Kaynak bağlantıları `veri/kaynak_dizini.csv` dosyasındadır. Ayrıntı: [DATASET.md](DATASET.md)

## Kurulum

Git LFS, CUDA destekli bir ekran kartı (6 GB bellekle denendi) ve modeller için yaklaşık 6 GB disk alanı gerekir.

```powershell
git lfs install
git clone https://github.com/sevde-nr/NLP-Bankacilik-Metin-Sadelestirme.git
cd NLP-Bankacilik-Metin-Sadelestirme
python -m venv .venv
.venv\Scripts\activate
pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements.txt
python model_indir.py
```

## Çalıştırma

```powershell
cd 07_Uygulama\V2\V210
python V210_CALISTIR.py uygulama
```

Testler: `python V210_CALISTIR.py test`. Depoda bulunmayan veriyi gerektiren testler atlanır ve arayüzde hazır örnekler görünmez.

## Klasör yapısı

| Klasör | İçerik |
|---|---|
| `07_Uygulama/V2/V210` | Nihai motor ve Streamlit arayüzü |
| `07_Uygulama/V2/V29`, `07_Uygulama/V2` | Karar, denetim ve üretim modülleri; testler |
| `05_Nihai_Sonuclar` | E3 adaptörü (Git LFS), eğitim günlükleri |
| `egitim` | Eğitim defterleri |
| `scraping` | Veri toplama ve aday seçme kodları |
| `10_Veri_Surumleri`, `veri` | Veri hazırlama kodları, kaynak dizini |
| `08_Akademik_Rapor/METRIKLER` | Deney sonuçları, tablolar ve grafikler |
| `belgeler` | Teknik belgeler |

## Akademik sonuçlar

Deney sonuçları, değerlendirme yöntemi ve grafikler: [08_Akademik_Rapor/METRIKLER](08_Akademik_Rapor/METRIKLER/BENIOKU.md). Sınırlılıklar: [belgeler](belgeler/SINIRLILIKLAR_VE_BASARISIZ_DENEYLER.md).

## Lisans

**Built with Qwen.** E3 adaptörü Qwen2.5-3B-Instruct türevidir ve ticari olmayan kullanıma izin veren [Qwen Research License](LICENSES/QWEN_RESEARCH_LICENSE.txt) koşullarına bağlıdır ([NOTICE](NOTICE)). Banka belgelerinin hakları ilgili bankalara aittir. Proje kodu için henüz bir lisans belirlenmemiştir.

## Geliştirici

**Sevde Nur Koç**, bilgisayar mühendisliği öğrencisi · [github.com/sevde-nr](https://github.com/sevde-nr)
