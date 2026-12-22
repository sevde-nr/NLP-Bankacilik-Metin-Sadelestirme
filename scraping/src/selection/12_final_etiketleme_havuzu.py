from pathlib import Path
import re
import pandas as pd


# ============================================================
# AYARLAR
# ============================================================

PROJE_KOK = Path(__file__).resolve().parents[2]
DATA_DIR = PROJE_KOK / "data" / "candidates"

GIRDI = DATA_DIR / "etiketleme_on_havuzu.csv"
CIKTI = DATA_DIR / "final_etiketleme_havuzu.csv"


# Final hedef: 350
KOTALAR = {
    "Bankacılık Hizmetleri": 61,
    "Hesap ve Mevduat": 60,
    "Kredi Kartı": 60,
    "Tüketici Kredisi": 50,
    "Konut Finansmanı": 50,
    "Kredili Mevduat": 45,
    "Taşıt Kredisi": 24,
}


# Manuel kontrolde açık biçimde problemli bulunan kayıtlar.
#
# 184, 196 -> mevduat maddesi yanlış kategoride
# 249      -> KVKK metni yanlış kategoride
# 304      -> mevduat sigortası yanlış kategoride
# 245      -> ücret/form satırı
# 356      -> sonraki bölüm başlığı metne yapışmış
#
# Benzer çiftlerin tamamını burada elle silmiyoruz.
# Onları aşağıdaki benzerlik seçimi çözecek.
MANUEL_CIKAR = {
    184,
    196,
    245,
    249,
    304,
    356,
}


BENZERLIK_ESIGI = 0.72
RANDOM_STATE = 1613


# ============================================================
# METİN NORMALİZASYONU
# ============================================================

def normalize_metin(metin):
    metin = str(metin).lower()

    metin = re.sub(
        r"\s+",
        " ",
        metin
    )

    metin = re.sub(
        r"[^\wçğıöşü ]",
        "",
        metin
    )

    return metin.strip()


# ============================================================
# JACCARD BENZERLİĞİ
# ============================================================

def jaccard_benzerlik(a, b):

    a_set = set(a.split())
    b_set = set(b.split())

    if not a_set or not b_set:
        return 0.0

    ortak = len(a_set & b_set)
    birlesim = len(a_set | b_set)

    return ortak / birlesim


def fazla_benzer_mi(metin, secilen_metinler):

    for onceki in secilen_metinler:

        if (
            jaccard_benzerlik(
                metin,
                onceki
            )
            >= BENZERLIK_ESIGI
        ):
            return True

    return False


# ============================================================
# BANKA DENGELİ VE BENZERLİK KONTROLLÜ SEÇİM
# ============================================================

def kategori_sec(grup, hedef):

    if len(grup) <= hedef:
        return grup.copy()

    grup = grup.copy()

    # --------------------------------------------------------
    # Banka havuzları
    # --------------------------------------------------------

    akbank = grup[
        grup["banka"] == "Akbank"
    ].copy()

    garanti = grup[
        grup["banka"] == "Garanti BBVA"
    ].copy()

    # --------------------------------------------------------
    # Mümkün olduğunca yarı yarıya banka hedefi
    # --------------------------------------------------------

    akbank_hedef = hedef // 2
    garanti_hedef = hedef - akbank_hedef

    # Bir bankada yeterli örnek yoksa eksik kısmı
    # diğer bankaya aktar.
    if len(akbank) < akbank_hedef:

        eksik = akbank_hedef - len(akbank)

        akbank_hedef = len(akbank)
        garanti_hedef += eksik

    if len(garanti) < garanti_hedef:

        eksik = garanti_hedef - len(garanti)

        garanti_hedef = len(garanti)
        akbank_hedef += eksik

    akbank_hedef = min(
        akbank_hedef,
        len(akbank)
    )

    garanti_hedef = min(
        garanti_hedef,
        len(garanti)
    )

    # --------------------------------------------------------
    # Sabit şekilde karıştır
    # --------------------------------------------------------

    akbank = akbank.sample(
        frac=1,
        random_state=RANDOM_STATE
    ).reset_index(drop=True)

    garanti = garanti.sample(
        frac=1,
        random_state=RANDOM_STATE
    ).reset_index(drop=True)

    secilen_satirlar = []
    secilen_normlar = []

    secilen_akbank = 0
    secilen_garanti = 0

    # --------------------------------------------------------
    # 1. TUR: AKBANK
    # --------------------------------------------------------

    for _, row in akbank.iterrows():

        if secilen_akbank >= akbank_hedef:
            break

        norm = row["_norm_metin"]

        if fazla_benzer_mi(
            norm,
            secilen_normlar
        ):
            continue

        secilen_satirlar.append(row)
        secilen_normlar.append(norm)

        secilen_akbank += 1

    # --------------------------------------------------------
    # 2. TUR: GARANTİ
    #
    # Akbank'ta seçilmiş metinlerle de karşılaştırılır.
    # --------------------------------------------------------

    for _, row in garanti.iterrows():

        if secilen_garanti >= garanti_hedef:
            break

        norm = row["_norm_metin"]

        if fazla_benzer_mi(
            norm,
            secilen_normlar
        ):
            continue

        secilen_satirlar.append(row)
        secilen_normlar.append(norm)

        secilen_garanti += 1

    # --------------------------------------------------------
    # 3. TUR:
    # Benzerlik filtresi nedeniyle kota dolmadıysa kalan
    # adaylardan mümkün olduğunca farklı olanlarla tamamla.
    # --------------------------------------------------------

    if len(secilen_satirlar) < hedef:

        secilen_idler = {
            int(row["on_havuz_id"])
            for row in secilen_satirlar
        }

        kalan = grup[
            ~grup["on_havuz_id"].isin(
                secilen_idler
            )
        ].copy()

        kalan = kalan.sample(
            frac=1,
            random_state=RANDOM_STATE
        )

        # Önce yine benzer olmayanları dene.
        for _, row in kalan.iterrows():

            if len(secilen_satirlar) >= hedef:
                break

            norm = row["_norm_metin"]

            if fazla_benzer_mi(
                norm,
                secilen_normlar
            ):
                continue

            secilen_satirlar.append(row)
            secilen_normlar.append(norm)

    # --------------------------------------------------------
    # 4. TUR:
    # Çok benzer örnekler yüzünden hâlâ kota eksikse
    # mecburen kalanlardan tamamla.
    #
    # Böylece kategori kotası kaybolmaz.
    # --------------------------------------------------------

    if len(secilen_satirlar) < hedef:

        secilen_idler = {
            int(row["on_havuz_id"])
            for row in secilen_satirlar
        }

        kalan = grup[
            ~grup["on_havuz_id"].isin(
                secilen_idler
            )
        ].copy()

        kalan = kalan.sample(
            frac=1,
            random_state=RANDOM_STATE
        )

        ihtiyac = (
            hedef
            - len(secilen_satirlar)
        )

        for _, row in kalan.head(ihtiyac).iterrows():
            secilen_satirlar.append(row)

    # --------------------------------------------------------
    # DataFrame'e dönüştür
    # --------------------------------------------------------

    if not secilen_satirlar:
        return grup.iloc[0:0].copy()

    sonuc = pd.DataFrame(
        secilen_satirlar
    )

    return sonuc.head(hedef).copy()


# ============================================================
# ANA PROGRAM
# ============================================================

def main():

    # --------------------------------------------------------
    # Dosya kontrolü
    # --------------------------------------------------------

    if not GIRDI.exists():

        raise FileNotFoundError(
            f"Girdi dosyası bulunamadı:\n{GIRDI}"
        )

    # --------------------------------------------------------
    # Oku
    # --------------------------------------------------------

    df = pd.read_csv(GIRDI)

    gerekli_sutunlar = {
        "on_havuz_id",
        "kaynak_aday_id",
        "banka",
        "kategori",
        "kelime_sayisi",
        "orijinal_metin",
    }

    eksik = (
        gerekli_sutunlar
        - set(df.columns)
    )

    if eksik:

        raise ValueError(
            "Eksik sütunlar:\n"
            + str(sorted(eksik))
        )

    print("=" * 70)
    print("FİNAL ETİKETLEME HAVUZU")
    print("=" * 70)

    print(
        f"Başlangıç ön havuzu : {len(df)}"
    )

    # --------------------------------------------------------
    # Manuel sorunlu kayıtları çıkar
    # --------------------------------------------------------

    bulunan_manuel = set(
        df.loc[
            df["on_havuz_id"].isin(
                MANUEL_CIKAR
            ),
            "on_havuz_id"
        ].astype(int)
    )

    bulunamayan = (
        MANUEL_CIKAR
        - bulunan_manuel
    )

    df = df[
        ~df["on_havuz_id"].isin(
            MANUEL_CIKAR
        )
    ].copy()

    print(
        f"Manuel çıkarılan       : "
        f"{len(bulunan_manuel)}"
    )

    if bulunamayan:

        print(
            "UYARI - Bulunamayan manuel ID:"
        )

        print(
            sorted(bulunamayan)
        )

    # --------------------------------------------------------
    # Normalize
    # --------------------------------------------------------

    df["_norm_metin"] = (
        df["orijinal_metin"]
        .apply(normalize_metin)
    )

    # --------------------------------------------------------
    # Exact duplicate güvenliği
    # --------------------------------------------------------

    once = len(df)

    df = df.drop_duplicates(
        subset="_norm_metin",
        keep="first"
    ).copy()

    print(
        f"Exact duplicate        : "
        f"{once - len(df)}"
    )

    # --------------------------------------------------------
    # Kategori bazlı final seçim
    # --------------------------------------------------------

    final_listesi = []

    print("\nKATEGORİ SEÇİMLERİ")
    print("-" * 70)

    for kategori, hedef in KOTALAR.items():

        grup = df[
            df["kategori"] == kategori
        ].copy()

        print(
            f"\n{kategori}"
        )

        print(
            f"Mevcut : {len(grup)}"
        )

        print(
            f"Hedef  : {hedef}"
        )

        if len(grup) < hedef:

            raise ValueError(
                f"{kategori} kategorisinde "
                f"yeterli kayıt yok. "
                f"Mevcut={len(grup)}, "
                f"Hedef={hedef}"
            )

        secilen = kategori_sec(
            grup,
            hedef
        )

        if len(secilen) != hedef:

            raise RuntimeError(
                f"{kategori}: "
                f"{hedef} yerine "
                f"{len(secilen)} kayıt seçildi."
            )

        final_listesi.append(
            secilen
        )

        print(
            f"Seçilen: {len(secilen)}"
        )

        print(
            secilen["banka"]
            .value_counts()
            .to_string()
        )

    # --------------------------------------------------------
    # Birleştir
    # --------------------------------------------------------

    final = pd.concat(
        final_listesi,
        ignore_index=True
    )

    # --------------------------------------------------------
    # Kritik güvenlik kontrolleri
    # --------------------------------------------------------

    if len(final) != 350:

        raise RuntimeError(
            f"Final havuz 350 olmalı, "
            f"ancak {len(final)} kayıt oluştu."
        )

    if final["on_havuz_id"].duplicated().any():

        raise RuntimeError(
            "Final havuzda tekrar eden "
            "on_havuz_id bulundu."
        )

    # --------------------------------------------------------
    # Final sıra
    # --------------------------------------------------------

    final = final.sample(
        frac=1,
        random_state=RANDOM_STATE
    ).reset_index(drop=True)

    final.insert(
        0,
        "final_id",
        range(1, len(final) + 1)
    )

    # --------------------------------------------------------
    # Etiketleme için boş sütunlar
    # --------------------------------------------------------

    final["sadelestirilmis_metin"] = ""
    final["kritik_bilgiler"] = ""

    # --------------------------------------------------------
    # Çıktı düzeni
    # --------------------------------------------------------

    final = final[
        [
            "final_id",
            "on_havuz_id",
            "kaynak_aday_id",
            "banka",
            "kategori",
            "kelime_sayisi",
            "orijinal_metin",
            "sadelestirilmis_metin",
            "kritik_bilgiler",
        ]
    ]

    # --------------------------------------------------------
    # Kaydet
    # --------------------------------------------------------

    final.to_csv(
        CIKTI,
        index=False,
        encoding="utf-8-sig"
    )

    # --------------------------------------------------------
    # RAPOR
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("FİNAL HAVUZ HAZIR")
    print("=" * 70)

    print(
        f"Toplam final kayıt : {len(final)}"
    )

    print("\nKATEGORİ DAĞILIMI")
    print("-" * 70)

    print(
        final["kategori"]
        .value_counts()
        .to_string()
    )

    print("\nBANKA DAĞILIMI")
    print("-" * 70)

    print(
        final["banka"]
        .value_counts()
        .to_string()
    )

    print("\nBANKA x KATEGORİ")
    print("-" * 70)

    print(
        pd.crosstab(
            final["kategori"],
            final["banka"]
        ).to_string()
    )

    print("\nKELİME İSTATİSTİĞİ")
    print("-" * 70)

    print(
        f"Minimum : "
        f"{final['kelime_sayisi'].min()}"
    )

    print(
        f"Ortalama: "
        f"{final['kelime_sayisi'].mean():.1f}"
    )

    print(
        f"Maksimum: "
        f"{final['kelime_sayisi'].max()}"
    )

    print("\nÇıktı:")
    print(CIKTI)


if __name__ == "__main__":
    main()