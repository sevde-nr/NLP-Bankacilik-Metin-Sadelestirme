from pathlib import Path
import re
import pandas as pd


# ============================================================
# DOSYA YOLLARI
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]

GIRIS_DOSYASI = (
    BASE_DIR
    / "data"
    / "candidates"
    / "tum_bankalar_final_aday_havuzu.csv"
)

CIKIS_DOSYASI = (
    BASE_DIR
    / "data"
    / "candidates"
    / "ana_havuz_kalite_siniflandirma.csv"
)


# ============================================================
# YARDIMCI FONKSIYONLAR
# ============================================================

def metni_normallestir(metin):
    if pd.isna(metin):
        return ""

    metin = str(metin)

    # Sadece analiz için boşlukları düzenliyoruz.
    # Orijinal "metin" sütunu DEĞİŞTİRİLMİYOR.
    metin = re.sub(r"\s+", " ", metin).strip()

    return metin


def regex_var_mi(pattern, metin):
    return bool(re.search(pattern, metin, flags=re.IGNORECASE))


# ============================================================
# GÜÇLÜ BOZUKLUK SİNYALLERİ
# Bunlar tek başına C_CIKAR kararı verebilir.
# ============================================================

GUCLU_BOZUKLUKLAR = {
    "jcb_pdf_bozulmasi": r"\bjcb[a-zA-Z0-9+/=]{8,}",

    "ornek_artigi": r"\bÖRNEKTİR\b",

    "bosluk_doldurma_formu": (
        r"_{4,}"
        r"|\.{6,}"
    ),
}


# ============================================================
# FORM / SAYFA ARTIĞI SİNYALLERİ
# Bunlar tek başına otomatik silme nedeni DEĞİL.
# ============================================================

FORM_ARTIKLARI = {
    "form_alani": (
        r"\bT\.?\s*C\.?\s*Kimlik\s*(No|Numarası)\b"
        r"|\bMüşteri\s*No\b"
        r"|\bAd[ıi]\s*Soyad[ıi]\b"
        r"|\bAdı\s*ve\s*Soyadı\b"
        r"|\bCep\s*Telefonu\b"
        r"|\bTelefon\s*No\b"
        r"|\bE[- ]?posta\b"
        r"|\bİmza\b"
    ),

    "sayfa_artigi": (
        r"\bBanka\s+Nüshası\b"
        r"|\bMüşteri\s+Nüshası\b"
        r"|\bSayfa\s+\d+\s*/\s*\d+\b"
        r"|\bSözleşme\s+Versiyon\s+No\b"
    ),
}


# ============================================================
# ŞÜPHELİ BAŞLANGIÇLAR
#
# Bunlar otomatik olarak C yapmaz.
# Çünkü bazı sözleşme alt maddeleri doğal olarak böyle
# başlayabilir.
# ============================================================

SUPHELI_BASLANGICLAR = [
    "ve ",
    "veya ",
    "ancak ",
    "ayrıca ",
    "tarafından ",
    "suretiyle ",
    "oranında ",
    "itibarıyla ",
    "nedeniyle ",
    "dolayısıyla ",
    "halinde ",
    "durumunda ",
    "kapsamında ",
    "istinaden ",
    "ilişkin ",
    "karşılığında ",
    "üzerinden ",
    "dahilinde ",
    "gibi ",
]


# ============================================================
# ŞÜPHELİ BİTİŞLER
#
# Metnin bu kelimelerle bitmesi devamının kesilmiş
# olabileceğini düşündürür.
# ============================================================

SUPHELI_BITISLER = [
    "ve",
    "veya",
    "ancak",
    "ile",
    "için",
    "tarafından",
    "halinde",
    "durumunda",
    "kapsamında",
    "ilişkin",
    "göre",
    "üzere",
    "olarak",
    "nedeniyle",
    "suretiyle",
    "itibarıyla",
    "karşılığında",
    "protokollere",
]


# ============================================================
# BANKACILIK DIŞI / PROJE KAPSAMINDA İKİNCİL KONULAR
#
# Tek kelime geçti diye metin atılmayacak.
# Birden fazla güçlü yatırım/sermaye piyasası sinyali varsa
# B_KONTROL'e gönderilecek.
# ============================================================

YATIRIM_TERIMLERI = [
    "sermaye piyasası",
    "yatırım danışmanlığı",
    "portföy yöneticiliği",
    "portföy aracılığı",
    "emir iletimine aracılık",
    "yatırım fonu",
    "yatırım kuruluşu",
    "borsa istanbul",
    "takasbank",
    "merkezi kayıt kuruluşu",
    "mkk",
    "sermaye piyasası kurulu",
    "spk",
    "pay senedi",
    "vadeli işlem",
    "opsiyon sözleşmesi",
]


# ============================================================
# TEK METİN İÇİN KALİTE ANALİZİ
# ============================================================

def kalite_analizi(orijinal_metin):
    metin = metni_normallestir(orijinal_metin)

    guclu_nedenler = []
    kontrol_nedenleri = []

    if not metin:
        return "C_CIKAR", "bos_metin"

    kelime_sayisi = len(metin.split())

    # --------------------------------------------------------
    # 1. Güçlü PDF / extraction bozuklukları
    # --------------------------------------------------------

    for neden, pattern in GUCLU_BOZUKLUKLAR.items():
        if regex_var_mi(pattern, metin):
            guclu_nedenler.append(neden)

    # --------------------------------------------------------
    # 2. Çok kısa metin
    # --------------------------------------------------------

    if kelime_sayisi < 25:
        kontrol_nedenleri.append("cok_kisa")

    # --------------------------------------------------------
    # 3. Form / sayfa artıkları
    # --------------------------------------------------------

    for neden, pattern in FORM_ARTIKLARI.items():
        if regex_var_mi(pattern, metin):
            kontrol_nedenleri.append(neden)

    # --------------------------------------------------------
    # 4. Şüpheli başlangıç
    # --------------------------------------------------------

    metin_kucuk = metin.casefold()

    for ifade in SUPHELI_BASLANGICLAR:
        if metin_kucuk.startswith(ifade.casefold()):
            kontrol_nedenleri.append(
                f"supheli_baslangic:{ifade.strip()}"
            )
            break

    # --------------------------------------------------------
    # 5. Şüpheli bitiş
    # --------------------------------------------------------

    bitis_kontrol = metin.rstrip(
        " \t\n\r.,;:!?\"'”’)]}"
    ).casefold()

    for ifade in SUPHELI_BITISLER:
        if re.search(
            rf"\b{re.escape(ifade.casefold())}$",
            bitis_kontrol
        ):
            kontrol_nedenleri.append(
                f"supheli_bitis:{ifade}"
            )
            break

    # --------------------------------------------------------
    # 6. Noktalama açısından şüpheli bitiş
    # --------------------------------------------------------

    if metin.endswith(","):
        kontrol_nedenleri.append("virgulle_bitiyor")

    elif metin.endswith(";"):
        kontrol_nedenleri.append("noktali_virgulle_bitiyor")

    elif metin.endswith(":"):
        kontrol_nedenleri.append("iki_noktayla_bitiyor")

    # --------------------------------------------------------
    # 7. Dengesiz parantez
    # --------------------------------------------------------

    if metin.count("(") != metin.count(")"):
        kontrol_nedenleri.append("dengesiz_parantez")

    # --------------------------------------------------------
    # 8. Yatırım / sermaye piyasası yoğunluğu
    # --------------------------------------------------------

    bulunan_yatirim_terimleri = []

    for terim in YATIRIM_TERIMLERI:
        if terim.casefold() in metin_kucuk:
            bulunan_yatirim_terimleri.append(terim)

    if len(bulunan_yatirim_terimleri) >= 2:
        kontrol_nedenleri.append(
            "yatirim_agirlikli:"
            + "|".join(bulunan_yatirim_terimleri)
        )

    # --------------------------------------------------------
    # 9. Son karar
    # --------------------------------------------------------

    # Çok güçlü bozukluk varsa otomatik çıkar.
    if guclu_nedenler:
        nedenler = guclu_nedenler + kontrol_nedenleri
        return "C_CIKAR", "; ".join(dict.fromkeys(nedenler))

    # Güçlü bozukluk yok ama şüphe varsa manuel kontrol.
    if kontrol_nedenleri:
        return (
            "B_KONTROL",
            "; ".join(dict.fromkeys(kontrol_nedenleri))
        )

    # Hiçbir önemli sorun sinyali yok.
    return "A_TEMIZ", "belirgin_sorun_yok"


# ============================================================
# ANA PROGRAM
# ============================================================

def main():
    print("=" * 70)
    print("ANA HAVUZ KALİTE SINIFLANDIRMA")
    print("=" * 70)

    if not GIRIS_DOSYASI.exists():
        raise FileNotFoundError(
            f"Giriş dosyası bulunamadı:\n{GIRIS_DOSYASI}"
        )

    df = pd.read_csv(GIRIS_DOSYASI)

    print(f"\nGiriş dosyası : {GIRIS_DOSYASI}")
    print(f"Toplam kayıt  : {len(df)}")

    if "metin" not in df.columns:
        raise ValueError(
            "Giriş dosyasında 'metin' sütunu bulunamadı.\n"
            f"Mevcut sütunlar: {list(df.columns)}"
        )

    # --------------------------------------------------------
    # Analiz
    # --------------------------------------------------------

    sonuclar = df["metin"].apply(kalite_analizi)

    df["kalite_sinifi"] = sonuclar.apply(lambda x: x[0])
    df["kalite_nedeni"] = sonuclar.apply(lambda x: x[1])

    df["kelime_sayisi_yeni"] = (
        df["metin"]
        .fillna("")
        .astype(str)
        .apply(lambda x: len(metni_normallestir(x).split()))
    )

    # --------------------------------------------------------
    # Sonuçları kaydet
    # --------------------------------------------------------

    CIKIS_DOSYASI.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        CIKIS_DOSYASI,
        index=False,
        encoding="utf-8-sig"
    )

    # --------------------------------------------------------
    # Rapor
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("KALİTE SINIFI DAĞILIMI")
    print("=" * 70)

    print(
        df["kalite_sinifi"]
        .value_counts()
        .to_string()
    )

    print("\n" + "=" * 70)
    print("BANKA x KALİTE")
    print("=" * 70)

    if "banka" in df.columns:
        print(
            pd.crosstab(
                df["banka"],
                df["kalite_sinifi"]
            ).to_string()
        )

    print("\n" + "=" * 70)
    print("KATEGORİ x KALİTE")
    print("=" * 70)

    if "kategori" in df.columns:
        print(
            pd.crosstab(
                df["kategori"],
                df["kalite_sinifi"]
            ).to_string()
        )

    print("\n" + "=" * 70)
    print("EN SIK KONTROL / ÇIKAR NEDENLERİ")
    print("=" * 70)

    nedenler = (
        df.loc[
            df["kalite_sinifi"] != "A_TEMIZ",
            "kalite_nedeni"
        ]
        .fillna("")
        .str.split("; ")
        .explode()
    )

    print(
        nedenler.value_counts()
        .head(30)
        .to_string()
    )

    print("\n" + "=" * 70)
    print("TAMAMLANDI")
    print("=" * 70)

    print(f"\nÇıktı:\n{CIKIS_DOSYASI}")

    print(
        "\nNOT: Bu aşamada hiçbir kayıt silinmedi. "
        "Sadece kalite sınıflandırması yapıldı."
    )


if __name__ == "__main__":
    main()