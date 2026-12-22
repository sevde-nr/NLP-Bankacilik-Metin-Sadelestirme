from pathlib import Path


# ============================================================
# PROJE ANA KLASÖRÜ
# ============================================================

# config.py konumu:
# BANKACILIK_NLP/src/scraping/pipeline/config.py

PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = PROJECT_ROOT / "data"

RAW_DIR = DATA_DIR / "raw"
CANDIDATES_DIR = DATA_DIR / "candidates"
LABELED_DIR = DATA_DIR / "labeled"


# ============================================================
# DESTEKLENEN KAYNAKLAR
# ============================================================

BANKALAR = {

    "garanti": {
        "banka_adi": "Garanti BBVA",
        "raw_klasoru": RAW_DIR / "garanti",

        # Daha önce oluşturduğumuz final havuz
        "mevcut_final_havuz":
            CANDIDATES_DIR / "garanti_final_aday_havuzu.csv",
    },

    "isbankasi": {
        "banka_adi": "Türkiye İş Bankası",
        "raw_klasoru": RAW_DIR / "isbankasi",

        # 07_isbankasi_veri_toplama.py ile oluşturduk
        "tum_pdf_listesi":
            CANDIDATES_DIR / "isbankasi_tum_pdf_linkleri.csv",

        "secili_pdf_listesi":
            CANDIDATES_DIR / "isbankasi_secili_pdf_linkleri.csv",

        "aday_metinler":
            CANDIDATES_DIR / "isbankasi_aday_metinler.csv",

        "temiz_adaylar":
            CANDIDATES_DIR / "isbankasi_aday_metinler_temiz.csv",

        "benzerlik_raporu":
            CANDIDATES_DIR / "isbankasi_benzer_metinler.csv",

        "kalite_gecenler":
            CANDIDATES_DIR / "isbankasi_kalite_kontrol_gecenler.csv",

        "supheli_adaylar":
            CANDIDATES_DIR / "isbankasi_supheli_adaylar.csv",

        "final_havuz":
            CANDIDATES_DIR / "isbankasi_final_aday_havuzu.csv",
    },

    "akbank": {
        "banka_adi": "Akbank",
        "raw_klasoru": RAW_DIR / "akbank",
    },

    "tcmb": {
        "banka_adi": "Türkiye Cumhuriyet Merkez Bankası",
        "raw_klasoru": RAW_DIR / "tcmb",
    },
}


# ============================================================
# ORTAK ADAY METİN AYARLARI
# ============================================================

MIN_KELIME = 30
MAX_KELIME = 220

BENZERLIK_ESIGI = 0.85


# ============================================================
# ORTAK KATEGORİLER
# ============================================================

KATEGORILER = [
    "Tüketici Kredisi",
    "Taşıt Kredisi",
    "Konut Finansmanı",
    "Kredi Kartı",
    "Kredili Mevduat",
    "Hesap ve Mevduat",
    "Para Transferleri",
    "Ödeme ve Fatura",
    "Bankacılık Hizmetleri",
    "Diğer",
]


# ============================================================
# KLASÖRLERİ HAZIRLA
# ============================================================

def klasorleri_hazirla():

    CANDIDATES_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    LABELED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    for banka in BANKALAR.values():

        banka["raw_klasoru"].mkdir(
            parents=True,
            exist_ok=True
        )


# ============================================================
# BANKA BİLGİSİ GETİR
# ============================================================

def banka_config(banka_kodu):

    banka_kodu = banka_kodu.lower().strip()

    if banka_kodu not in BANKALAR:

        mevcut = ", ".join(BANKALAR.keys())

        raise ValueError(
            f"Geçersiz banka: {banka_kodu}\n"
            f"Desteklenen kaynaklar: {mevcut}"
        )

    return BANKALAR[banka_kodu]


# ============================================================
# ÇALIŞTIRILDIĞINDA TEST
# ============================================================

if __name__ == "__main__":

    klasorleri_hazirla()

    print("==========================================")
    print("PIPELINE CONFIG TEST")
    print("==========================================")

    print(f"\nProje klasörü:")
    print(PROJECT_ROOT)

    print("\nKaynaklar:")

    for kod, bilgi in BANKALAR.items():

        print(
            f"- {kod}: "
            f"{bilgi['banka_adi']}"
        )

        print(
            f"  RAW: "
            f"{bilgi['raw_klasoru']}"
        )

    print("\nOrtak ayarlar:")

    print(
        f"- Minimum kelime: {MIN_KELIME}"
    )

    print(
        f"- Maksimum kelime: {MAX_KELIME}"
    )

    print(
        f"- Benzerlik eşiği: {BENZERLIK_ESIGI}"
    )

    print("\nConfig başarıyla çalıştı.")