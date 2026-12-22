from pathlib import Path
import pandas as pd


# ============================================================
# 1. DOSYA YOLLARI
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CANDIDATES_DIR = PROJECT_ROOT / "data" / "candidates"

GIRDI = (
    CANDIDATES_DIR /
    "etiketleme_on_secim_400_kalite_kontrol.csv"
)

CIKTI_FINAL = (
    CANDIDATES_DIR /
    "etiketleme_final_adaylari_395.csv"
)

CIKTI_CIKARILAN = (
    CANDIDATES_DIR /
    "etiketleme_manuel_cikarilanlar.csv"
)


# ============================================================
# 2. MANUEL KARARLAR
# ============================================================

CIKARILACAK_IDLER = {
    100: "PDF çıkarım artığı / adres ve kurum bilgileri metne yapışmış",
    218: "Metin cümlenin ortasından başlıyor",
    219: "Metin cümlenin ortasında kesiliyor ve kapsam dışı içerik ağırlıklı",
    377: "Metin sonunda müşteri bilgileri / form alanları bulunuyor",
    395: "Boşluk doldurma / form yapısı içeriyor",
}


# ============================================================
# 3. VERİYİ OKU
# ============================================================

if not GIRDI.exists():
    raise FileNotFoundError(
        f"Girdi dosyası bulunamadı:\n{GIRDI}"
    )

df = pd.read_csv(GIRDI)

if "on_secim_id" not in df.columns:
    raise ValueError(
        "'on_secim_id' sütunu bulunamadı."
    )

print("==========================================")
print("MANUEL KALİTE KARARLARI")
print("==========================================")
print(f"Başlangıç aday sayısı: {len(df)}")


# ============================================================
# 4. ID KONTROLÜ
# ============================================================

mevcut_idler = set(df["on_secim_id"].tolist())
istenen_idler = set(CIKARILACAK_IDLER.keys())

bulunamayan = istenen_idler - mevcut_idler

if bulunamayan:
    raise ValueError(
        f"Dosyada bulunamayan on_secim_id değerleri: "
        f"{sorted(bulunamayan)}"
    )


# ============================================================
# 5. ÇIKARILANLARI AYIR
# ============================================================

cikarilanlar = df[
    df["on_secim_id"].isin(CIKARILACAK_IDLER)
].copy()

cikarilanlar["manuel_cikarma_nedeni"] = (
    cikarilanlar["on_secim_id"]
    .map(CIKARILACAK_IDLER)
)


# ============================================================
# 6. KALAN ADAYLARI OLUŞTUR
# ============================================================

final_df = df[
    ~df["on_secim_id"].isin(CIKARILACAK_IDLER)
].copy()

final_df = final_df.reset_index(drop=True)

# Eski on_secim_id korunuyor.
# Ayrıca yeni final ID oluşturuyoruz.
# final_aday_id daha önce varsa yeniden oluştur
if "final_aday_id" in final_df.columns:
    final_df = final_df.drop(columns=["final_aday_id"])

final_df.insert(
    0,
    "final_aday_id",
    range(1, len(final_df) + 1)
)


# ============================================================
# 7. DOSYALARI KAYDET
# ============================================================

final_df.to_csv(
    CIKTI_FINAL,
    index=False,
    encoding="utf-8-sig"
)

cikarilanlar.to_csv(
    CIKTI_CIKARILAN,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 8. RAPOR
# ============================================================

print(f"Manuel çıkarılan: {len(cikarilanlar)}")
print(f"Kalan aday: {len(final_df)}")

print("\nÇIKARILAN ID'LER")
print("------------------------------------------")

for aday_id, neden in CIKARILACAK_IDLER.items():
    print(f"{aday_id}: {neden}")


print("\nKALAN KATEGORİ DAĞILIMI")
print("------------------------------------------")

print(
    final_df["kategori"]
    .value_counts()
    .to_string()
)


print("\nKALAN BANKA DAĞILIMI")
print("------------------------------------------")

print(
    final_df["banka"]
    .value_counts()
    .to_string()
)


print("\nFinal aday dosyası:")
print(CIKTI_FINAL)

print("\nÇıkarılan kayıtların raporu:")
print(CIKTI_CIKARILAN)