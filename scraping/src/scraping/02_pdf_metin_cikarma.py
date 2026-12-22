import re
import time
import requests
import pymupdf
import pandas as pd

from pathlib import Path


# ============================================================
# 1. PROJE KLASÖRLERİ
# ============================================================

proje = Path(__file__).resolve().parents[2]

raw = proje / "data" / "raw"
candidates = proje / "data" / "candidates"

raw.mkdir(parents=True, exist_ok=True)
candidates.mkdir(parents=True, exist_ok=True)

liste_yolu = candidates / "garanti_secili_pdf_linkleri.csv"

df = pd.read_csv(liste_yolu)

print(f"Seçili belge sayısı: {len(df)}")


# ============================================================
# 2. TEST AYARI
# ============================================================

# Tüm seçili PDF'leri işle
TEST_LIMITI = None

if TEST_LIMITI is not None:
    df = df.head(TEST_LIMITI)

print(f"Bu çalıştırmada işlenecek belge: {len(df)}")


# ============================================================
# 3. DOSYA ADI TEMİZLEME
# ============================================================

def dosya_adi_temizle(metin):

    metin = str(metin).casefold()

    ceviri = str.maketrans({
        "ç": "c",
        "ğ": "g",
        "ı": "i",
        "ö": "o",
        "ş": "s",
        "ü": "u"
    })

    metin = metin.translate(ceviri)

    metin = re.sub(
        r"[^a-z0-9]+",
        "_",
        metin
    )

    return metin.strip("_")[:100]


# ============================================================
# 4. SAYFA METNİNİ TEMİZLE
# ============================================================

def sayfa_temizle(metin):

    metin = metin.replace("\r\n", "\n")
    metin = metin.replace("\r", "\n")

    # Satır sonunda bölünmüş kelimeleri birleştir.
    # Örnek:
    # müş-
    # teri
    # ->
    # müşteri

    metin = re.sub(
        r"([A-Za-zÇĞİÖŞÜçğıöşü])-+\n"
        r"([A-Za-zÇĞİÖŞÜçğıöşü])",
        r"\1\2",
        metin
    )

    # Gereksiz yatay boşluklar
    metin = re.sub(
        r"[ \t]+",
        " ",
        metin
    )

    # Çok fazla boş satır
    metin = re.sub(
        r"\n{3,}",
        "\n\n",
        metin
    )

    return metin.strip()


# ============================================================
# 5. PDF'NİN TAM METNİNİ OLUŞTUR
# ============================================================

def tam_metin_olustur(belge):

    sayfalar = []

    for sayfa_no, sayfa in enumerate(
        belge,
        start=1
    ):

        metin = sayfa.get_text("text")

        metin = sayfa_temizle(
            metin
        )

        if metin:

            sayfalar.append({
                "sayfa": sayfa_no,
                "metin": metin
            })

    # Sayfaları tek satır sonuyla birleştiriyoruz.
    # Böylece sayfa sonunda yarım kalan cümlelerin
    # yapay olarak ayrı paragraf olması azaltılıyor.

    tam_metin = "\n".join(
        sayfa["metin"]
        for sayfa in sayfalar
    )

    return tam_metin, sayfalar


# ============================================================
# 6. GEREKSİZ SATIRLARI TEMİZLE
# ============================================================

def gereksiz_satirlari_temizle(metin):

    satirlar = metin.splitlines()

    temiz = []

    gereksiz_ifadeler = [
        "mersis no",
        "ticaret sicil",
        "müşteri imzası",
        "musteri imzasi",
        "banka imzası",
        "banka imzasi",
        "kaşe",
        "kase",
        "imza tarihi",
        "sayfa no",
        "www.garantibbva",
        "444 0 333",
        "garanti bbva müşteri iletişim merkezi"
    ]

    for satir in satirlar:

        satir = satir.strip()

        if not satir:
            temiz.append("")
            continue

        kucuk = satir.casefold()

        # Tek başına bulunan sayfa numaralarını kaldır.
        if re.fullmatch(
            r"(sayfa\s*)?\d+(\s*/\s*\d+)?",
            kucuk
        ):
            continue

        # Footer / iletişim / imza bilgilerini kaldır.
        if any(
            ifade in kucuk
            for ifade in gereksiz_ifadeler
        ):
            continue

        temiz.append(satir)

    return "\n".join(temiz)


# ============================================================
# 7. MADDE / BÖLÜM BAŞLIKLARINDAN BÖL
# ============================================================

def maddelere_bol(metin):

    # Örnek:
    #
    # 5. KREDİ KULLANIMINDAN CAYMA
    #
    # 8.1 Sigorta Yaptırılması
    #
    # 8.2. Sözleşmenin Geçerlilik Süresi

    baslik_deseni = re.compile(
        r"(?m)^"
        r"(?="
        r"\d{1,2}"
        r"(?:\.\d{1,2})*"
        r"\.?"
        r"\s+"
        r"[A-ZÇĞİÖŞÜ]"
        r")"
    )

    parcalar = baslik_deseni.split(
        metin
    )

    return [
        parca.strip()
        for parca in parcalar
        if parca.strip()
    ]


# ============================================================
# 8. SATIRLARI BİRLEŞTİR
# ============================================================

def satirlari_birlestir(metin):

    # Gerçek paragraf boşluklarını geçici olarak koru.
    metin = re.sub(
        r"\n\s*\n",
        " <PARAGRAF> ",
        metin
    )

    # PDF'nin normal satır kırılmalarını birleştir.
    metin = re.sub(
        r"\s*\n\s*",
        " ",
        metin
    )

    # Gerçek paragraf sınırlarını geri getir.
    metin = metin.replace(
        "<PARAGRAF>",
        "\n\n"
    )

    metin = re.sub(
        r"[ \t]+",
        " ",
        metin
    )

    return metin.strip()


# ============================================================
# 9. ADAY KALİTE KONTROLÜ
# ============================================================

def uygun_aday_mi(metin):

    metin = metin.strip()

    kelimeler = metin.split()
    kelime_sayisi = len(kelimeler)

    # --------------------------------------------------------
    # A. UZUNLUK KONTROLÜ
    # --------------------------------------------------------

    # Çok kısa parçaları alma.
    if kelime_sayisi < 30:
        return False

    # Aşırı uzun parçaları alma.
    if kelime_sayisi > 220:
        return False

    # --------------------------------------------------------
    # B. HARF / TABLO YOĞUNLUĞU
    # --------------------------------------------------------

    harf_sayisi = len(
        re.findall(
            r"[A-Za-zÇĞİÖŞÜçğıöşü]",
            metin
        )
    )

    if len(metin) == 0:
        return False

    harf_orani = (
        harf_sayisi / len(metin)
    )

    # Sayı/tablo ağırlıklı içerikleri azalt.
    if harf_orani < 0.50:
        return False

    # --------------------------------------------------------
    # C. CÜMLE YAPISI
    # --------------------------------------------------------

    # En az bir anlamlı noktalama işareti olsun.
    if not re.search(
        r"[.!?;:]",
        metin
    ):
        return False

    # --------------------------------------------------------
    # D. YARIM KALMIŞ METİNLER
    # --------------------------------------------------------

    # Adayın sonunun bir cümle sonuna benzemesini
    # istiyoruz. Böylece "Bu durumda", "Banka",
    # "Krediden Cayar" gibi yarım parçaları azaltıyoruz.

    if not re.search(
        r'[.!?;:)"”’]$',
        metin
    ):
        return False

    # --------------------------------------------------------
    # E. TABLO BAŞLIKLARINI ELE
    # --------------------------------------------------------

    tablo_ifadeleri = [
        "taksit no",
        "taksit tutarı",
        "anapara tutarı",
        "faiz tutarı",
        "fon tutarı",
        "vergi tutarı",
        "kalan anapara tutarı"
    ]

    tablo_eslesme = sum(
        ifade in metin.casefold()
        for ifade in tablo_ifadeleri
    )

    # Bir metinde 4 veya daha fazla tablo sütun
    # başlığı varsa aday olarak alma.
    if tablo_eslesme >= 4:
        return False

    # --------------------------------------------------------
    # F. BOŞ FORM ALANLARINI ELE
    # --------------------------------------------------------

    form_ifadeleri = [
        "müşteri adı soyadı",
        "müşteri numarası",
        "kredi hesap numarası"
    ]

    form_eslesme = sum(
        ifade in metin.casefold()
        for ifade in form_ifadeleri
    )

    # Birden fazla boş form alanı bulunuyorsa
    # eğitim adayı olarak alma.
    if form_eslesme >= 2:
        return False

    # Bütün kontrollerden geçti.
    return True


# ============================================================
# 10. ADAYLARI OLUŞTUR
# ============================================================

def adaylari_olustur(tam_metin):

    # Footer, imza vb. temizle.
    tam_metin = gereksiz_satirlari_temizle(
        tam_metin
    )

    # Numaralı maddelere ayır.
    maddeler = maddelere_bol(
        tam_metin
    )

    adaylar = []

    for madde in maddeler:

        madde = satirlari_birlestir(
            madde
        )

        # Madde içerisinde gerçek ayrı paragraflar
        # bulunuyorsa onları da ayrı değerlendir.
        alt_parcalar = re.split(
            r"\n\s*\n",
            madde
        )

        for parca in alt_parcalar:

            parca = re.sub(
                r"\s+",
                " ",
                parca
            ).strip()

            if uygun_aday_mi(parca):
                adaylar.append(parca)

    return adaylar


# ============================================================
# 11. PDF İNDİRME VE İŞLEME
# ============================================================

headers = {
    "User-Agent": (
        "Mozilla/5.0 "
        "(Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 "
        "Chrome/154.0 Safari/537.36"
    )
}

tum_adaylar = []
rapor = []


for belge_no, (_, satir) in enumerate(
    df.iterrows(),
    start=1
):

    kategori = satir["kategori"]
    belge_adi = satir["belge_adi"]
    kaynak_url = satir["kaynak_url"]

    print("\n==========================================")
    print(f"{belge_no}/{len(df)}")
    print(f"Belge: {belge_adi}")
    print(f"Kategori: {kategori}")
    print("==========================================")

    try:

        # ----------------------------------------------------
        # PDF İNDİR
        # ----------------------------------------------------

        cevap = requests.get(
            kaynak_url,
            headers=headers,
            timeout=90
        )

        cevap.raise_for_status()

        # Gerçekten PDF geldiğini doğrula.
        if not cevap.content.startswith(
            b"%PDF-"
        ):

            print(
                "UYARI: Gelen içerik PDF değil."
            )

            rapor.append({
                "belge_adi": belge_adi,
                "kategori": kategori,
                "durum": "PDF değil",
                "sayfa_sayisi": 0,
                "karakter_sayisi": 0,
                "aday_sayisi": 0
            })

            continue

        guvenli_ad = dosya_adi_temizle(
            belge_adi
        )

        pdf_yolu = (
            raw /
            f"{belge_no:02d}_{guvenli_ad}.pdf"
        )

        pdf_yolu.write_bytes(
            cevap.content
        )

        # ----------------------------------------------------
        # PDF'DEN METİN ÇIKAR
        # ----------------------------------------------------

        with pymupdf.open(
            pdf_yolu
        ) as belge:

            sayfa_sayisi = len(belge)

            tam_metin, sayfalar = (
                tam_metin_olustur(
                    belge
                )
            )

        # Ham metni TXT olarak sakla.
        txt_yolu = (
            raw /
            f"{belge_no:02d}_{guvenli_ad}.txt"
        )

        txt_yolu.write_text(
            tam_metin,
            encoding="utf-8"
        )

        # ----------------------------------------------------
        # ADAY METİNLER
        # ----------------------------------------------------

        adaylar = adaylari_olustur(
            tam_metin
        )

        for aday_no, aday in enumerate(
            adaylar,
            start=1
        ):

            tum_adaylar.append({
                "banka": "Garanti BBVA",
                "kategori": kategori,
                "belge_adi": belge_adi,
                "aday_no": aday_no,
                "metin": aday,
                "kelime_sayisi": len(
                    aday.split()
                ),
                "kaynak_url": kaynak_url
            })

        print(
            f"Sayfa sayısı: "
            f"{sayfa_sayisi}"
        )

        print(
            f"Karakter sayısı: "
            f"{len(tam_metin)}"
        )

        print(
            f"Yeni aday sayısı: "
            f"{len(adaylar)}"
        )

        rapor.append({
            "belge_adi": belge_adi,
            "kategori": kategori,
            "durum": "Başarılı",
            "sayfa_sayisi": sayfa_sayisi,
            "karakter_sayisi": len(tam_metin),
            "aday_sayisi": len(adaylar)
        })

        # Siteye arka arkaya çok hızlı istek atma.
        time.sleep(2)

    except Exception as hata:

        print(
            f"HATA: {hata}"
        )

        rapor.append({
            "belge_adi": belge_adi,
            "kategori": kategori,
            "durum": f"Hata: {hata}",
            "sayfa_sayisi": 0,
            "karakter_sayisi": 0,
            "aday_sayisi": 0
        })


# ============================================================
# 12. ADAY CSV DOSYASI
# ============================================================

aday_df = pd.DataFrame(
    tum_adaylar,
    columns=[
        "banka",
        "kategori",
        "belge_adi",
        "aday_no",
        "metin",
        "kelime_sayisi",
        "kaynak_url"
    ]
)

aday_yolu = (
    candidates /
    "garanti_aday_metinler_v3.csv"
)

aday_df.to_csv(
    aday_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 13. İŞLEME RAPORU
# ============================================================

rapor_df = pd.DataFrame(
    rapor
)

rapor_yolu = (
    candidates /
    "garanti_pdf_isleme_raporu_v3.csv"
)

rapor_df.to_csv(
    rapor_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 14. SONUÇ
# ============================================================

print("\n==========================================")
print("ADAY ÇIKARMA TAMAMLANDI")
print("==========================================")

print(
    f"İşlenen PDF: {len(df)}"
)

print(
    f"Toplam aday: {len(aday_df)}"
)

if len(aday_df) > 0:

    print(
        "Ortalama kelime: "
        f"{aday_df['kelime_sayisi'].mean():.1f}"
    )

    print(
        "En kısa: "
        f"{aday_df['kelime_sayisi'].min()} kelime"
    )

    print(
        "En uzun: "
        f"{aday_df['kelime_sayisi'].max()} kelime"
    )

print("\nYeni aday dosyası:")
print(aday_yolu)

print("\nRapor:")
print(rapor_yolu)

