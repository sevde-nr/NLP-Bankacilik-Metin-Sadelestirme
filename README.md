# Türkçe Bankacılık Metinlerinin Sadeleştirilmesi

Bankacılık sözleşmelerindeki ağır ifadeleri sade Türkçeye çeviren, kritik bilgileri çıkaran ve çıktıyı otomatik denetleyen araştırma prototipi. TÜBİTAK 2209-A çalışmasıyla ilişkilidir.

**Built with Qwen.** Temel model: Qwen2.5-3B-Instruct (Qwen Research License). `NOTICE` ve `LICENSES/` dosyalarına bakın.

> **Güvenilirlik uyarısı.** Yapay zekâ değerlendirmesine göre sunulan 44 metnin 27'sinde ağır anlam hatası vardır; otomatik denetimin sorun bulmadığı 29 metnin 20'si de buna dahildir. Çıktılar orijinal metinle karşılaştırılmadan kullanılmamalıdır. Hukuki veya finansal danışmanlık değildir.

## Nasıl çalışır

Kaynak metin → Qwen2.5-3B + E3 LoRA adaptörü (NF4) → sayı, hukuki ifade, olumsuzluk, taraf/kip ve NLI denetimleri → gerekirse yeniden üretim → kritik bilgi onarma ve tamamlama → sade metin ve denetim raporu. Ayrıntı: `belgeler/MIMARI_VE_ALGORITMALAR.md`.

## Veri

Başlangıç veri havuzu, araştırmacı tarafından bankaların kamuya açık kaynaklarından web scraping ile toplandı. İlk veri seti (329 kayıt) manuel hazırlandı. Sonraki genişletme (299 kayıt), mevcut veri havuzu üzerinden yapay zekâ desteğiyle gerçekleştirildi. Nihai set 628 kayıttır: 530 eğitim, 50 doğrulama, 48 test.

Banka metinlerinin yeniden paylaşım izni belirsiz olduğu için **tam metinler bu depoda yoktur**. Kayıtların bağlantı ve özet dizini `veri/kaynak_dizini.csv` dosyasındadır. Ayrıntı: [DATASET.md](DATASET.md).

## Kurulum

Python 3.12, CUDA destekli ekran kartı (6 GB ile denendi) ve modeller için yaklaşık 6 GB disk gerekir.

```powershell
git lfs install
git clone <depo-adresi>
cd <depo-klasoru>
python -m venv .venv
.venv\Scripts\activate
pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements.txt
python model_indir.py
```

PowerShell betik çalıştırmaya izin vermiyorsa etkinleştirme adımını atlayıp `python` yerine `.venv\Scripts\python.exe` yazın.

Modeller başka bir klasördeyse `model_indir.py` yerine `HF_HOME` ortam değişkenini o klasöre ayarlayın.

## Çalıştırma

```powershell
cd 07_Uygulama\V2\V210
python V210_CALISTIR.py dogrula     # motor dosyaları ve adaptörün SHA-256 denetimi
python V210_CALISTIR.py test        # 32 test, ekran kartı gerekmez
python V210_CALISTIR.py regresyon   # bütün testler
python V210_CALISTIR.py uygulama    # Streamlit arayüzü
```

Kısıtlı veri olmadan `test` içindeki 4 test atlanır ve arayüzde hazır örnekler görünmez; yeni metin sadeleştirme bundan etkilenmez. Sonuçları yeniden hesaplayan `rapor_*.py`, `nihai_metrikler.py`, `kol_a_kor.py` ve `V29/deneyler` betikleri kısıtlı veriyi gerektirir.

## Klasörler

| Klasör | İçerik |
|---|---|
| `07_Uygulama/V2/V210` | **Nihai motor** (`nihai_motor.py`), Streamlit arayüzü, rapor betikleri, testler |
| `07_Uygulama/V2/V29` | Hibrit karar, taraf/kip, kritik bilgi, yeniden üretim, metrikler |
| `07_Uygulama/V2` | Denetim modülleri, üretim motoru, E1-E3 değerlendirme betikleri, testler |
| `05_Nihai_Sonuclar` | E3 adaptörü (Git LFS), V1-E3 eğitim logları ve yapılandırmaları |
| `08_Akademik_Rapor/METRIKLER` | 12 tablo, 11 grafik, ham metrikler |
| `egitim` | V1, E1, E2 ve E3 eğitim defterleri (Colab) |
| `scraping` | Veri toplama, metin çıkarma ve aday seçme kodları |
| `10_Veri_Surumleri` | E2 ve E3 veri hazırlama kodları ve raporları |
| `01_Orijinal_Proje` | V1 metrikleri ve ilk veri bölünmesi |
| `veri` | Kaynak dizini, örnek kayıt; kısıtlı metinlerin yeri |
| `belgeler` | Mimari, eğitim, süre/bellek, sınırlılıklar |

Klasör adları, kodun beklediği yolları korumak için proje aslındaki gibidir.

## Sonuçlar (50 doğrulama kaydı)

| | E3 ham model | V2.8 | Nihai motor |
|---|---:|---:|---:|
| Çıktı üretme | 49 | 15 | 44 |
| Tam anlam doğruluğu* | %30 | %28 | %32 |
| Ağır anlam hatası* | 33 | 0 | 27 |
| Kritik başlık F1, mikro / makro | 0,672 / 0,567 | 0,313 / 0,320 | 0,774 / 0,717 |
| SARI | 53,4 | 32,2 | 50,4 |
| KBKO | 0,963 | 0,213 | 0,889 |
| Kritik bilgi eksiksiz* | 14 | 11 | 37 |

\* Yapay zekâ değerlendirmesidir (metin ChatGPT, kritik bilgi Claude); **insan değerlendirmesi değildir.**

![Sonuç dağılımı](08_Akademik_Rapor/METRIKLER/grafikler/sekil02_anlam_sonuclari.png)

- Doğrulama verisi geliştirmede kullanıldı. 48 kayıtlık test önceki sürümlerde görüldü ve nihai motor onda çalıştırılmadı; bağımsız test sonucu yoktur.
- İnsan veya hukukçu değerlendirmesi yapılmadı. SARI, EASSE ile doğrulanmadı.
- Bütün tablolar: `08_Akademik_Rapor/METRIKLER/TABLOLAR.md`. Denenip seçilmeyen yöntemler: `belgeler/SINIRLILIKLAR_VE_BASARISIZ_DENEYLER.md`.

## Eksikler

- E3 defteri kuru çalışma ayarıyla (`KURU_CALISMA = True`) ve çıktısız kaydedilmiştir; asıl eğitim için bu değer `False` yapılır. Defterler, GitHub dışında tutulan eğitim verisini gerektirir.
- `scraping` paket sürümleri kaydedilmemiştir ve kodlar bu depo için yeniden çalıştırılmadı.

## Lisans

- E3 adaptörü Qwen2.5-3B-Instruct türevidir ve **Qwen Research License** koşullarına bağlıdır (ticari olmayan kullanım): `LICENSES/QWEN_RESEARCH_LICENSE.txt`.
- Banka belgelerinin hakları ilgili bankalara aittir.
- Proje kodu için henüz bir lisans seçilmemiştir.
