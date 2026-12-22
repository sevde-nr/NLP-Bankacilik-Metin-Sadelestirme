from pathlib import Path
import re
import pandas as pd


# ============================================================
# 1. DOSYA YOLLARI
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CANDIDATES_DIR = PROJECT_ROOT / "data" / "candidates"

GIRDI = CANDIDATES_DIR / "tum_bankalar_final_aday_havuzu.csv"

CIKTI = (
    CANDIDATES_DIR /
    "etiketleme_on_secim_400.csv"
)


# ============================================================
# 2. AYARLAR
# ============================================================

KATEGORI_KOTALARI = {
    "Bankacılık Hizmetleri": 70,
    "Hesap ve Mevduat": 65,
    "Kredi Kartı": 65,
    "Tüketici Kredisi": 55,
    "Kredili Mevduat": 50,
    "Konut Finansmanı": 50,
    "Taşıt Kredisi": 45,
}

RANDOM_STATE = 1613


# ============================================================
# 3. VERİYİ OKU
# ============================================================

if not GIRDI.exists():
    raise FileNotFoundError(
        f"Birleşik aday havuzu bulunamadı:\n{GIRDI}"
    )

df = pd.read_csv(GIRDI)

zorunlu = {
    "genel_aday_id",
    "banka",
    "kategori",
    "metin",
    "kelime_sayisi",
}

eksik = zorunlu - set(df.columns)

if eksik:
    raise ValueError(
        f"Eksik sütunlar: {eksik}"
    )


print("==========================================")
print("ETİKETLEME ADAYI ÖN SEÇİMİ")
print("==========================================")
print(f"Başlangıç aday sayısı: {len(df)}")


# ============================================================
# 4. %95+ BENZERLİK BİLGİSİ
# ============================================================

def yuksek_benzerlik_var_mi(deger):

    if pd.isna(deger):
        return False

    deger = str(deger).strip()

    return deger != ""


if "yuksek_benzer_eslesmeler" in df.columns:

    df["yuksek_benzerlik_var"] = (
        df["yuksek_benzer_eslesmeler"]
        .apply(yuksek_benzerlik_var_mi)
    )

else:

    df["yuksek_benzerlik_var"] = False


# ============================================================
# 5. METİN KALİTE PUANI
# ============================================================

def kalite_puani(satir):

    puan = 0

    metin = str(satir["metin"])
    kelime = int(satir["kelime_sayisi"])

    # Orta-uzun metinler sadeleştirme için daha değerlidir.
    if 70 <= kelime <= 180:
        puan += 4

    elif 50 <= kelime < 70:
        puan += 2

    elif 180 < kelime <= 220:
        puan += 2

    # Birden fazla cümle içeren metinlere küçük avantaj.
    cumle_sayisi = len(
        re.findall(r"[.!?;]", metin)
    )

    if cumle_sayisi >= 2:
        puan += 2

    # Kritik bilgi çıkarımı açısından yararlı olabilecek yapılar.
    kritik_ifadeler = [
        "zorundadır",
        "yükümlüdür",
        "hakkı",
        "yetkili",
        "süre",
        "gün",
        "ay",
        "yıl",
        "faiz",
        "ücret",
        "oran",
        "tutar",
        "borç",
        "ödeme",
        "iptal",
        "fesih",
        "bildirim",
        "sorumlu",
    ]

    lower = metin.casefold()

    kritik_sayi = sum(
        ifade in lower
        for ifade in kritik_ifadeler
    )

    puan += min(kritik_sayi, 4)

    # %95+ benzerliği bulunan adayları geri plana at.
    if satir["yuksek_benzerlik_var"]:
        puan -= 3

    return puan


df["secim_puani"] = df.apply(
    kalite_puani,
    axis=1
)


# ============================================================
# 6. KATEGORİ İÇİN BANKA DENGELİ SEÇİM
# ============================================================

def kategori_sec(kategori_df, hedef):

    kategori_df = kategori_df.copy()

    bankalar = sorted(
        kategori_df["banka"]
        .dropna()
        .unique()
        .tolist()
    )

    if not bankalar:
        return kategori_df.head(0)

    # Önce her bankaya mümkün olduğunca eşit kota.
    taban = hedef // len(bankalar)
    kalan = hedef % len(bankalar)

    secilenler = []
    kullanilan_idler = set()

    for sira, banka in enumerate(bankalar):

        banka_df = kategori_df[
            kategori_df["banka"] == banka
        ].copy()

        banka_hedef = (
            taban +
            (1 if sira < kalan else 0)
        )

        banka_df = banka_df.sort_values(
            by=[
                "secim_puani",
                "kelime_sayisi",
            ],
            ascending=[
                False,
                False,
            ]
        )

        sec = banka_df.head(
            banka_hedef
        ).copy()

        secilenler.append(sec)

        kullanilan_idler.update(
            sec["genel_aday_id"].tolist()
        )

    if secilenler:

        sonuc = pd.concat(
            secilenler,
            ignore_index=True
        )

    else:

        sonuc = kategori_df.head(0)

    # Bir bankada yeterli aday yoksa eksik kotayı
    # kategorideki diğer kaliteli adaylarla tamamla.
    eksik = hedef - len(sonuc)

    if eksik > 0:

        kalan_df = kategori_df[
            ~kategori_df["genel_aday_id"]
            .isin(kullanilan_idler)
        ].copy()

        kalan_df = kalan_df.sort_values(
            by=[
                "secim_puani",
                "kelime_sayisi",
            ],
            ascending=[
                False,
                False,
            ]
        )

        ek = kalan_df.head(
            eksik
        ).copy()

        sonuc = pd.concat(
            [sonuc, ek],
            ignore_index=True
        )

    return sonuc.head(hedef)


# ============================================================
# 7. TÜM KATEGORİLERDEN SEÇ
# ============================================================

secilenler = []

for kategori, hedef in KATEGORI_KOTALARI.items():

    kategori_df = df[
        df["kategori"] == kategori
    ].copy()

    if len(kategori_df) < hedef:

        print(
            f"UYARI: {kategori}: "
            f"{hedef} istendi, "
            f"{len(kategori_df)} mevcut."
        )

        hedef = len(kategori_df)

    sec = kategori_sec(
        kategori_df,
        hedef
    )

    secilenler.append(sec)

    print(
        f"{kategori}: "
        f"{len(sec)} aday seçildi."
    )


# ============================================================
# 8. BİRLEŞTİR
# ============================================================

on_secim = pd.concat(
    secilenler,
    ignore_index=True
)

# Aynı genel aday yanlışlıkla iki kez gelmesin.
on_secim = on_secim.drop_duplicates(
    subset=["genel_aday_id"]
).reset_index(drop=True)

on_secim.insert(
    0,
    "on_secim_id",
    range(1, len(on_secim) + 1)
)


# ============================================================
# 9. KAYDET
# ============================================================

on_secim.to_csv(
    CIKTI,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 10. RAPOR
# ============================================================

print()
print("==========================================")
print("ÖN SEÇİM TAMAMLANDI")
print("==========================================")

print(
    f"Seçilen toplam aday: "
    f"{len(on_secim)}"
)

print("\nKATEGORİ DAĞILIMI")
print("------------------------------------------")

print(
    on_secim["kategori"]
    .value_counts()
    .to_string()
)

print("\nBANKA DAĞILIMI")
print("------------------------------------------")

print(
    on_secim["banka"]
    .value_counts()
    .to_string()
)

print("\nBANKA x KATEGORİ")
print("------------------------------------------")

print(
    pd.crosstab(
        on_secim["banka"],
        on_secim["kategori"]
    ).to_string()
)

print("\nKELİME İSTATİSTİĞİ")
print("------------------------------------------")

print(
    f"Ortalama: "
    f"{on_secim['kelime_sayisi'].mean():.1f}"
)

print(
    f"Minimum: "
    f"{on_secim['kelime_sayisi'].min()}"
)

print(
    f"Maksimum: "
    f"{on_secim['kelime_sayisi'].max()}"
)

print(
    "\n%95+ benzerliği bulunan seçilmiş aday: "
    f"{on_secim['yuksek_benzerlik_var'].sum()}"
)

print("\nÇıktı:")
print(CIKTI)