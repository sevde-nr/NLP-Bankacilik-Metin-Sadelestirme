from pathlib import Path
from urllib.parse import urlparse
import pandas as pd


# ============================================================
# DOSYA YOLLARI
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CANDIDATES_DIR = PROJECT_ROOT / "data" / "candidates"
LABELED_DIR = PROJECT_ROOT / "data" / "labeled"

GIRDI = CANDIDATES_DIR / "etiketleme_final_adaylari_395.csv"
CIKTI = LABELED_DIR / "etiketleme_calisma_dosyasi.csv"

LABELED_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# VERİYİ OKU
# ============================================================

if not GIRDI.exists():
    raise FileNotFoundError(f"Girdi bulunamadı:\n{GIRDI}")

df = pd.read_csv(GIRDI)

zorunlu = {
    "final_aday_id",
    "banka",
    "kategori",
    "belge_adi",
    "metin",
    "kaynak_url",
}

eksik = zorunlu - set(df.columns)

if eksik:
    raise ValueError(f"Eksik sütunlar: {sorted(eksik)}")


# ============================================================
# KAYNAK LİNKLERİNİ DOĞRULA
# ============================================================

izinli_domainler = {
    "akbank": {"akbank.com", "www.akbank.com"},
    "garanti": {"garantibbva.com.tr", "www.garantibbva.com.tr"},
    "isbankasi": {"isbank.com.tr", "www.isbank.com.tr"},
}

hatalar = []

for index, satir in df.iterrows():

    banka = str(satir["banka"]).strip().casefold()
    url = str(satir["kaynak_url"]).strip()

    if not url or url.lower() == "nan":
        hatalar.append(
            f"Satır {index + 2}: Kaynak URL boş."
        )
        continue

    parsed = urlparse(url)

    if parsed.scheme not in {"http", "https"}:
        hatalar.append(
            f"Satır {index + 2}: Geçersiz URL biçimi -> {url}"
        )
        continue

    domain = parsed.netloc.casefold()

    if banka not in izinli_domainler:
        hatalar.append(
            f"Satır {index + 2}: Bilinmeyen banka -> {banka}"
        )
        continue

    if domain not in izinli_domainler[banka]:
        hatalar.append(
            f"Satır {index + 2}: "
            f"Banka-domain uyuşmazlığı -> {banka} / {domain}"
        )


if hatalar:
    print("\nKAYNAK KONTROLÜ BAŞARISIZ")
    print("------------------------------------------")

    for hata in hatalar:
        print(hata)

    raise ValueError(
        "Kaynak linklerinde sorun bulundu. "
        "Etiketleme dosyası oluşturulmadı."
    )


# ============================================================
# ETİKETLEME DOSYASINI OLUŞTUR
# ============================================================

etiketleme = pd.DataFrame({
    "ID": df["final_aday_id"],
    "Orijinal Metin": df["metin"],
    "Sadeleştirilmiş Metin": "",
    "Kritik Bilgiler": "",
    "Kategori": df["kategori"],
    "Kaynak": df["belge_adi"],
    "Kaynak Linki": df["kaynak_url"],
})


# ============================================================
# KAYDET
# ============================================================

etiketleme.to_csv(
    CIKTI,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# RAPOR
# ============================================================

print("==========================================")
print("ETİKETLEME ÇALIŞMA DOSYASI HAZIR")
print("==========================================")

print(f"Toplam örnek: {len(etiketleme)}")
print(f"Kaynak linki bulunan: {etiketleme['Kaynak Linki'].notna().sum()}")
print(f"Kaynak linki boş: {etiketleme['Kaynak Linki'].isna().sum()}")

print("\nBANKA / DOMAIN KONTROLÜ")
print("------------------------------------------")

for banka, grup in df.groupby("banka"):

    domainler = sorted({
        urlparse(str(url)).netloc
        for url in grup["kaynak_url"]
    })

    print(f"{banka}: {', '.join(domainler)}")

print("\nÇıktı:")
print(CIKTI)

print(
    "\nNOT: Kaynak ve URL değerleri girdi dosyasından "
    "aynen aktarılmıştır. Yeni kaynak veya URL üretilmemiştir."
)