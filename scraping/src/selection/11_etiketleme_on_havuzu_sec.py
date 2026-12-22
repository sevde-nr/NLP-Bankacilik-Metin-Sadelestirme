from pathlib import Path
import re
import pandas as pd


# ============================================================
# AYARLAR
# ============================================================

PROJE_KOK = Path(__file__).resolve().parents[2]
DATA_DIR = PROJE_KOK / "data" / "candidates"

AKBANK_DOSYA = DATA_DIR / "akbank_final_adaylar.csv"
GARANTI_DOSYA = DATA_DIR / "garanti_kaliteli_adaylar.csv"

CIKTI = DATA_DIR / "etiketleme_on_havuzu.csv"

# Garanti'de manuel kontrolde çıkarılmasına karar verilen
# kaliteli_aday_id değerleri
GARANTI_CIKAR = {
    8, 100, 235, 247, 266, 301, 302
}

# Final 350'den önce yedekli ön havuz.
# Taşıt Kredisi'nde mevcut temiz veri 26 olduğu için hedef 26.
# Toplam hedef = 396
KOTALAR = {
    "Bankacılık Hizmetleri": 70,
    "Hesap ve Mevduat": 70,
    "Kredi Kartı": 70,
    "Tüketici Kredisi": 55,
    "Konut Finansmanı": 55,
    "Kredili Mevduat": 50,
    "Taşıt Kredisi": 26,
}

RANDOM_STATE = 1613

# Aynı/anlamsal olarak çok benzer maddelerin havuzu doldurmasını azaltır.
BENZERLIK_ESIGI = 0.72


# ============================================================
# YARDIMCI FONKSİYONLAR
# ============================================================

def metin_sutununu_bul(df):
    adaylar = [
        "metin",
        "orijinal_metin",
        "Orijinal Metin",
        "aday_metin",
    ]

    for sutun in adaylar:
        if sutun in df.columns:
            return sutun

    raise ValueError(
        "Metin sütunu bulunamadı.\n"
        f"Mevcut sütunlar: {list(df.columns)}"
    )


def normalize_metin(metin):
    metin = str(metin).lower()
    metin = re.sub(r"\s+", " ", metin)
    metin = re.sub(r"[^\wçğıöşü ]", "", metin)
    return metin.strip()


def jaccard_benzerlik(a, b):
    a_set = set(a.split())
    b_set = set(b.split())

    if not a_set or not b_set:
        return 0.0

    return len(a_set & b_set) / len(a_set | b_set)


def fazla_benzer_mi(norm_metin, secilen_normlar):
    for onceki in secilen_normlar:
        if jaccard_benzerlik(norm_metin, onceki) >= BENZERLIK_ESIGI:
            return True

    return False


def cesitli_sec(grup, hedef, mevcut_normlar=None):
    """
    Bir grup içinden mümkün olduğunca birbirinden farklı
    metinler seçer.

    mevcut_normlar verilirse daha önce başka bankadan seçilen
    metinlerle de aşırı benzer olanları ilk turda almaz.
    """

    if mevcut_normlar is None:
        mevcut_normlar = []

    if hedef <= 0 or grup.empty:
        return grup.iloc[0:0].copy()

    grup = grup.sample(
        frac=1,
        random_state=RANDOM_STATE
    ).reset_index(drop=True)

    secilen_indexler = []
    secilen_normlar = list(mevcut_normlar)

    # --------------------------------------------------------
    # 1. TUR: Benzer olmayanları seç
    # --------------------------------------------------------

    for idx, row in grup.iterrows():

        norm = row["_norm_metin"]

        if fazla_benzer_mi(norm, secilen_normlar):
            continue

        secilen_indexler.append(idx)
        secilen_normlar.append(norm)

        if len(secilen_indexler) >= hedef:
            break

    # --------------------------------------------------------
    # 2. TUR: Kota dolmadıysa kalanlardan tamamla
    # --------------------------------------------------------

    if len(secilen_indexler) < hedef:

        kalan = grup[
            ~grup.index.isin(secilen_indexler)
        ]

        ihtiyac = hedef - len(secilen_indexler)

        ek_indexler = kalan.head(ihtiyac).index.tolist()

        secilen_indexler.extend(ek_indexler)

    return grup.loc[secilen_indexler].copy()


def banka_dengeli_sec(grup, hedef):
    """
    Kategori içindeki iki bankadan mümkün olduğunca dengeli
    seçim yapar.

    Bir bankada yeterli veri yoksa eksik kota diğer bankadan
    tamamlanır.
    """

    akbank = grup[
        grup["banka"] == "Akbank"
    ].copy()

    garanti = grup[
        grup["banka"] == "Garanti BBVA"
    ].copy()

    # İlk hedef mümkün olduğunca yarı yarıya.
    akbank_hedef = hedef // 2
    garanti_hedef = hedef - akbank_hedef

    # --------------------------------------------------------
    # Bir bankada yeterli aday yoksa diğerine aktar
    # --------------------------------------------------------

    if len(akbank) < akbank_hedef:
        eksik = akbank_hedef - len(akbank)
        akbank_hedef = len(akbank)
        garanti_hedef += eksik

    if len(garanti) < garanti_hedef:
        eksik = garanti_hedef - len(garanti)
        garanti_hedef = len(garanti)
        akbank_hedef += eksik

    # Güvenlik: diğer bankanın da kapasitesini aşmayalım.
    akbank_hedef = min(akbank_hedef, len(akbank))
    garanti_hedef = min(garanti_hedef, len(garanti))

    # --------------------------------------------------------
    # İlk bankadan seçim
    # --------------------------------------------------------

    akbank_sec = cesitli_sec(
        akbank,
        akbank_hedef
    )

    akbank_normlar = akbank_sec[
        "_norm_metin"
    ].tolist()

    # --------------------------------------------------------
    # Garanti seçerken Akbank'ta seçilenlere de bak
    # --------------------------------------------------------

    garanti_sec = cesitli_sec(
        garanti,
        garanti_hedef,
        mevcut_normlar=akbank_normlar
    )

    secilen = pd.concat(
        [akbank_sec, garanti_sec],
        ignore_index=True
    )

    # --------------------------------------------------------
    # Hâlâ kota eksikse tüm kalan havuzdan tamamla
    # --------------------------------------------------------

    if len(secilen) < hedef:

        secilen_anahtarlar = set(
            zip(
                secilen["banka"],
                secilen["kaynak_aday_id"]
            )
        )

        kalan = grup[
            ~grup.apply(
                lambda r: (
                    r["banka"],
                    r["kaynak_aday_id"]
                ) in secilen_anahtarlar,
                axis=1
            )
        ].copy()

        ihtiyac = hedef - len(secilen)

        mevcut_normlar = secilen[
            "_norm_metin"
        ].tolist()

        ek = cesitli_sec(
            kalan,
            ihtiyac,
            mevcut_normlar=mevcut_normlar
        )

        secilen = pd.concat(
            [secilen, ek],
            ignore_index=True
        )

    return secilen.head(hedef).copy()


# ============================================================
# ANA İŞLEM
# ============================================================

def main():

    # --------------------------------------------------------
    # DOSYALARI KONTROL ET
    # --------------------------------------------------------

    if not AKBANK_DOSYA.exists():
        raise FileNotFoundError(
            f"Akbank dosyası bulunamadı:\n{AKBANK_DOSYA}"
        )

    if not GARANTI_DOSYA.exists():
        raise FileNotFoundError(
            f"Garanti dosyası bulunamadı:\n{GARANTI_DOSYA}"
        )

    # --------------------------------------------------------
    # DOSYALARI OKU
    # --------------------------------------------------------

    akbank = pd.read_csv(AKBANK_DOSYA)
    garanti = pd.read_csv(GARANTI_DOSYA)

    akbank_metin_sutunu = metin_sutununu_bul(akbank)
    garanti_metin_sutunu = metin_sutununu_bul(garanti)

    # --------------------------------------------------------
    # ZORUNLU SÜTUN KONTROLLERİ
    # --------------------------------------------------------

    for sutun in ["aday_id", "kategori"]:
        if sutun not in akbank.columns:
            raise ValueError(
                f"Akbank dosyasında '{sutun}' sütunu bulunamadı."
            )

    for sutun in ["aday_id", "kaliteli_aday_id", "kategori"]:
        if sutun not in garanti.columns:
            raise ValueError(
                f"Garanti dosyasında '{sutun}' sütunu bulunamadı."
            )

    # --------------------------------------------------------
    # GARANTİ MANUEL ÇIKARMALAR
    # --------------------------------------------------------

    bulunan_garanti_idler = set(
        garanti.loc[
            garanti["kaliteli_aday_id"].isin(GARANTI_CIKAR),
            "kaliteli_aday_id"
        ].astype(int)
    )

    bulunamayan_garanti_idler = (
        GARANTI_CIKAR - bulunan_garanti_idler
    )

    garanti = garanti[
        ~garanti["kaliteli_aday_id"].isin(GARANTI_CIKAR)
    ].copy()

    # Burada 302 - 7 = 295 bekliyoruz.
    if len(garanti) != 295:
        print(
            f"UYARI: Garanti temiz havuzu 295 yerine "
            f"{len(garanti)} kayıt."
        )

    # --------------------------------------------------------
    # ORTAK SÜTUN YAPISI
    # --------------------------------------------------------

    akbank_ortak = pd.DataFrame({
        "kaynak_aday_id": akbank["aday_id"],
        "banka": "Akbank",
        "kategori": akbank["kategori"],
        "orijinal_metin": akbank[akbank_metin_sutunu].astype(str),
    })

    garanti_ortak = pd.DataFrame({
        # Garanti'de manuel kalite kararlarının referansı bu ID.
        "kaynak_aday_id": garanti["kaliteli_aday_id"],
        "banka": "Garanti BBVA",
        "kategori": garanti["kategori"],
        "orijinal_metin": garanti[
            garanti_metin_sutunu
        ].astype(str),
    })

    # --------------------------------------------------------
    # BİRLEŞTİR
    # --------------------------------------------------------

    tum = pd.concat(
        [akbank_ortak, garanti_ortak],
        ignore_index=True
    )

    print("=" * 70)
    print("ETİKETLEME ÖN HAVUZU SEÇİMİ")
    print("=" * 70)

    print(f"Akbank temiz aday : {len(akbank_ortak)}")
    print(f"Garanti temiz aday: {len(garanti_ortak)}")
    print(f"Toplam ana havuz  : {len(tum)}")

    print(
        f"Garanti manuel çıkarılan: "
        f"{len(bulunan_garanti_idler)}"
    )

    if bulunamayan_garanti_idler:
        print(
            "UYARI - Garanti'de bulunamayan kaliteli_aday_id:"
        )
        print(sorted(bulunamayan_garanti_idler))

    # --------------------------------------------------------
    # BOŞ METİNLER
    # --------------------------------------------------------

    tum = tum[
        tum["orijinal_metin"]
        .str.strip()
        .ne("")
    ].copy()

    # --------------------------------------------------------
    # NORMALİZASYON
    # --------------------------------------------------------

    tum["_norm_metin"] = tum[
        "orijinal_metin"
    ].apply(normalize_metin)

    # --------------------------------------------------------
    # EXACT DUPLICATE
    # --------------------------------------------------------

    once = len(tum)

    # Aynı metin iki bankada veya aynı banka içinde bulunuyorsa
    # tek örnek bırakılır.
    tum = tum.drop_duplicates(
        subset="_norm_metin",
        keep="first"
    ).copy()

    duplicate_sayisi = once - len(tum)

    print(
        f"Exact duplicate çıkarıldı: {duplicate_sayisi}"
    )

    # --------------------------------------------------------
    # KELİME SAYISI
    # --------------------------------------------------------

    tum["kelime_sayisi"] = (
        tum["orijinal_metin"]
        .str.split()
        .str.len()
    )

    # --------------------------------------------------------
    # KATEGORİ BAZLI BANKA DENGELİ SEÇİM
    # --------------------------------------------------------

    secilenler = []

    for kategori, hedef in KOTALAR.items():

        grup = tum[
            tum["kategori"] == kategori
        ].copy()

        print("\n" + "-" * 70)
        print(kategori)
        print(f"Mevcut toplam : {len(grup)}")
        print(f"Hedef         : {hedef}")

        if grup.empty:
            print("UYARI: Bu kategoride aday yok.")
            continue

        print("Mevcut banka dağılımı:")
        print(
            grup["banka"]
            .value_counts()
            .to_string()
        )

        gercek_hedef = min(
            hedef,
            len(grup)
        )

        secilen = banka_dengeli_sec(
            grup,
            gercek_hedef
        )

        secilenler.append(secilen)

        print(f"Seçilen       : {len(secilen)}")

        print("Seçilen banka dağılımı:")
        print(
            secilen["banka"]
            .value_counts()
            .to_string()
        )

    if not secilenler:
        raise RuntimeError(
            "Hiçbir kategori için seçim yapılamadı."
        )

    # --------------------------------------------------------
    # TÜM SEÇİMLERİ BİRLEŞTİR
    # --------------------------------------------------------

    final = pd.concat(
        secilenler,
        ignore_index=True
    )

    # --------------------------------------------------------
    # SON EXACT DUPLICATE GÜVENLİĞİ
    # --------------------------------------------------------

    final = final.drop_duplicates(
        subset="_norm_metin",
        keep="first"
    ).copy()

    # --------------------------------------------------------
    # KARIŞTIR
    # --------------------------------------------------------

    final = final.sample(
        frac=1,
        random_state=RANDOM_STATE
    ).reset_index(drop=True)

    # --------------------------------------------------------
    # ÖN HAVUZ ID
    # --------------------------------------------------------

    final.insert(
        0,
        "on_havuz_id",
        range(1, len(final) + 1)
    )

    # --------------------------------------------------------
    # ÇIKTI SÜTUNLARI
    # --------------------------------------------------------

    final = final[
        [
            "on_havuz_id",
            "kaynak_aday_id",
            "banka",
            "kategori",
            "kelime_sayisi",
            "orijinal_metin",
        ]
    ]

    # --------------------------------------------------------
    # KAYDET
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
    print("ÖN HAVUZ HAZIRLANDI")
    print("=" * 70)

    print(f"Toplam seçilen: {len(final)}")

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

    print("\nKELİME SAYISI")
    print("-" * 70)

    print(
        f"Minimum : {final['kelime_sayisi'].min()}"
    )

    print(
        f"Ortalama: {final['kelime_sayisi'].mean():.1f}"
    )

    print(
        f"Maksimum: {final['kelime_sayisi'].max()}"
    )

    print("\nÇıktı:")
    print(CIKTI)


if __name__ == "__main__":
    main()