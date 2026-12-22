# Metrik seti (2026-12-22)

- `TABLOLAR.md`, `tablolar/`: 12 tablo (Markdown ve CSV)
- `grafikler/`: 11 grafik (PNG, 300 dpi)
- `ham/`: metriklerin ham değerleri; `kayit_bazinda_val.csv` kayıt kayıt puanlar

Yeniden üretme (`07_Uygulama\V2\V210` klasöründe, üretim ve eğitim yapmaz): `rapor_metrikleri.py`, `rapor_bertscore.py val|pilot|test`, `rapor_tablolari.py`, `rapor_grafikleri.py`.

## Rapora yazarken

1. **Accuracy, ağır hata, sadelik ve kritik bilgi doğruluğu yapay zekâ puanıdır** (metin ChatGPT, kritik bilgi Claude). İnsan değerlendirmesi değildir.
2. 50 val kaydı geliştirmede kullanıldı. 48 test kaydı daha önce görüldü ve nihai motor onda çalıştırılmadı. Bağımsız test sonucu yoktur.
3. Precision, recall ve F1, kritik bilgi **başlığının varlığını** ölçer; maddenin doğru yazıldığını göstermez.
4. BERTScore yerel uyarlamadır (mDeBERTa-v3 NLI, 10. katman). Kaynağın kopyası 0,856 alır; kalite kanıtı olarak kullanılmaz.
5. Karşılaştırılabilir kümeler Tablo 11'de, hesaplanamayanlar Tablo 12'dedir.
6. 273 numaralı kayıt: nihai motorun sade metni V2.9 ile aynıdır, metin puanı aynen geçer. Kritik bilgi listesi farklıdır; Claude yeniden puanladı (doğruluk 2, tamlık 2). Bu puan kör verilmedi. Eklenen kur hükmü "Süre" başlığındadır; referansta "Tutar/oran" başlığındadır.
   Aynı metni ChatGPT 2, Claude kol A okumasında 1 puanladı; Tablo 1 ChatGPT puanını kullanır.
