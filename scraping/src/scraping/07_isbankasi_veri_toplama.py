import re
import requests
import pandas as pd

from bs4 import BeautifulSoup
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote


# ============================================================
# 1. PROJE KLASÖRLERİ
# ============================================================

proje = Path(__file__).resolve().parents[2]

candidates = proje / "data" / "candidates"
candidates.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. İŞ BANKASI RESMÎ SAYFASI
# ============================================================

URL = "https://www.isbank.com.tr/sozlesme-ve-formlar"

headers = {
    "User-Agent": "BANKACILIK_NLP_AkademikArastirma/1.0"
}


# ============================================================
# 3. SAYFAYI İNDİR
# ============================================================

print("İş Bankası sözleşme sayfası okunuyor...")

response = requests.get(
    URL,
    headers=headers,
    timeout=60
)

response.raise_for_status()

soup = BeautifulSoup(
    response.text,
    "html.parser"
)


# ============================================================
# 4. PDF BAĞLANTILARINI BUL
# ============================================================

pdf_listesi = []

gorulen_linkler = set()

for a in soup.find_all("a", href=True):

    href = a["href"].strip()

    tam_link = urljoin(URL, href)

    parsed = urlparse(tam_link)

    # Yalnızca PDF bağlantıları
    if not unquote(parsed.path).lower().endswith(".pdf"):
        continue

    # Yalnızca İş Bankası'nın resmî alan adı
    domain = parsed.hostname or ""

    if not (
        domain == "isbank.com.tr"
        or domain.endswith(".isbank.com.tr")
    ):
        continue

    if tam_link in gorulen_linkler:
        continue

    gorulen_linkler.add(tam_link)

    belge_adi = a.get_text(
        " ",
        strip=True
    )

    # Bağlantı metni boşsa dosya adını kullan
    if not belge_adi:

        belge_adi = unquote(
            Path(parsed.path).name
        )

    belge_adi = re.sub(
        r"\s+",
        " ",
        belge_adi
    ).strip()

    pdf_listesi.append({
        "banka": "Türkiye İş Bankası",
        "belge_adi": belge_adi,
        "kaynak_url": tam_link
    })


# ============================================================
# 5. CSV OLUŞTUR
# ============================================================

df = pd.DataFrame(
    pdf_listesi,
    columns=[
        "banka",
        "belge_adi",
        "kaynak_url"
    ]
)

cikti = (
    candidates /
    "isbankasi_tum_pdf_linkleri.csv"
)

df.to_csv(
    cikti,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 6. SONUÇ
# ============================================================

print("\n==========================================")
print("İŞ BANKASI PDF TARAMASI TAMAMLANDI")
print("==========================================")

print(f"Bulunan PDF sayısı: {len(df)}")

print("\nİlk 20 belge:")

for _, satir in df.head(20).iterrows():

    print("-", satir["belge_adi"])

print("\nCSV dosyası:")
print(cikti)

print("\nNOT: Hiçbir PDF indirilmedi.")