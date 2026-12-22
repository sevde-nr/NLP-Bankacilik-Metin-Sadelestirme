import re
import time
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup


URL = "https://www.akbank.com/sozlesmeler"

CIKTI = "data/candidates/akbank_tum_pdf_linkleri.csv"


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/155 Safari/537.36"
    )
}


def metin_temizle(metin):
    if not metin:
        return ""

    return re.sub(
        r"\s+",
        " ",
        metin
    ).strip()


def tarih_bul(metin):
    """
    Başlıktan 2020-2026 arası yılı bulur.
    Örnek:
    08.08.2026
    2025
    01.07.2020
    """

    yillar = re.findall(
        r"\b(20\d{2})\b",
        metin
    )

    if not yillar:
        return None

    # Başlıkta birden fazla yıl varsa
    # son bulunan yılı kullan.
    return int(yillar[-1])


print("==========================================")
print("AKBANK PDF BAĞLANTILARI TOPLANIYOR")
print("==========================================")
print(f"Kaynak: {URL}")
print()


response = requests.get(
    URL,
    headers=HEADERS,
    timeout=30
)

response.raise_for_status()

time.sleep(1)


soup = BeautifulSoup(
    response.text,
    "html.parser"
)


kayitlar = []
gorulen_url = set()


for link in soup.find_all(
    "a",
    href=True
):

    href = link.get(
        "href",
        ""
    ).strip()

    baslik = metin_temizle(
        link.get_text(
            " ",
            strip=True
        )
    )

    if not href:
        continue


    tam_url = urljoin(
        URL,
        href
    )


    # --------------------------------------------
    # Yalnızca PDF bağlantıları
    # --------------------------------------------

    temiz_url = (
        tam_url
        .split("?")[0]
        .split("#")[0]
        .lower()
    )

    if not temiz_url.endswith(
        ".pdf"
    ):
        continue


    # Aynı URL'yi iki kez alma
    if tam_url in gorulen_url:
        continue

    gorulen_url.add(
        tam_url
    )


    # --------------------------------------------
    # Link metni boşsa çevresindeki metni dene
    # --------------------------------------------

    if not baslik:

        parent = link.parent

        if parent:
            baslik = metin_temizle(
                parent.get_text(
                    " ",
                    strip=True
                )
            )


    yil = tarih_bul(
        baslik
    )


    # --------------------------------------------
    # 2020 öncesini alma
    #
    # Tarihi bulunamayanları SİLMİYORUZ.
    # Çünkü gerçekten uygun bir PDF olabilir.
    # Daha sonra kontrol edeceğiz.
    # --------------------------------------------

    if (
        yil is not None
        and yil < 2020
    ):
        continue


    # --------------------------------------------
    # İngilizce belgeleri alma
    # --------------------------------------------

    lower = baslik.casefold()

    ingilizce = any(
        ifade in lower
        for ifade in [
            "ingilizce",
            "english",
        ]
    )

    if ingilizce:
        continue


    kayitlar.append(
        {
            "belge_adi": baslik,
            "yil": yil,
            "kaynak_url": tam_url,
        }
    )


df = pd.DataFrame(
    kayitlar
)


# --------------------------------------------
# ID
# --------------------------------------------

if not df.empty:

    df.insert(
        0,
        "belge_id",
        range(
            1,
            len(df) + 1
        )
    )


# --------------------------------------------
# Kaydet
# --------------------------------------------

df.to_csv(
    CIKTI,
    index=False,
    encoding="utf-8-sig"
)


print("==========================================")
print("AKBANK PDF TOPLAMA TAMAMLANDI")
print("==========================================")

print(
    f"2020+ / tarihi belirsiz Türkçe PDF: "
    f"{len(df)}"
)

if not df.empty:

    print("\nYIL DAĞILIMI")
    print("------------------------------------------")

    yil_dagilimi = (
        df["yil"]
        .fillna("TARİH BELİRSİZ")
        .astype(str)
        .value_counts()
    )

    print(
        yil_dagilimi.to_string()
    )

    print("\nİLK 20 BELGE")
    print("------------------------------------------")

    for _, satir in df.head(20).iterrows():

        print(
            f"[{satir['belge_id']}] "
            f"{satir['belge_adi']}"
        )

print("\nÇıktı:")
print(CIKTI)