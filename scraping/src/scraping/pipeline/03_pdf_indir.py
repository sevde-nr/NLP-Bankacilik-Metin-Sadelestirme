import argparse
import re
import time
from pathlib import Path
from urllib.parse import urlparse, unquote

import pandas as pd
import requests

from config import (
    BANKALAR,
    CANDIDATES_DIR,
    banka_config,
    klasorleri_hazirla,
)


# ============================================================
# 1. ARGÜMAN
# ============================================================

parser = argparse.ArgumentParser(
    description="Seçilen banka PDF belgelerini indirir."
)

parser.add_argument(
    "--banka",
    required=True,
    choices=list(BANKALAR.keys())
)

args = parser.parse_args()

BANKA_KODU = args.banka.lower().strip()

config = banka_config(BANKA_KODU)

klasorleri_hazirla()


# ============================================================
# 2. DOSYA YOLLARI
# ============================================================

girdi_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_secili_pdf_linkleri.csv"
)

raw_klasoru = config["raw_klasoru"]

raw_klasoru.mkdir(
    parents=True,
    exist_ok=True
)

rapor_yolu = (
    CANDIDATES_DIR /
    f"{BANKA_KODU}_pdf_indirme_raporu.csv"
)


if not girdi_yolu.exists():

    raise FileNotFoundError(
        f"Seçili PDF listesi bulunamadı:\n{girdi_yolu}"
    )


# ============================================================
# 3. SEÇİLİ BELGE LİSTESİNİ OKU
# ============================================================

df = pd.read_csv(girdi_yolu)

zorunlu_sutunlar = {
    "belge_id",
    "belge_adi",
    "kaynak_url",
}

eksik = zorunlu_sutunlar - set(df.columns)

if eksik:

    raise ValueError(
        f"Eksik sütunlar: {eksik}"
    )


print("==========================================")
print("PDF İNDİRME")
print("==========================================")
print(f"Banka: {config['banka_adi']}")
print(f"İndirilecek belge: {len(df)}")
print(f"Hedef klasör: {raw_klasoru}")
print()


# ============================================================
# 4. DOSYA ADI TEMİZLEME
# ============================================================

def guvenli_dosya_adi(metin):

    metin = str(metin).strip()

    # Windows'ta kullanılamayan karakterler
    metin = re.sub(
        r'[<>:"/\\|?*]',
        "_",
        metin
    )

    metin = re.sub(
        r"\s+",
        " ",
        metin
    )

    # Dosya adını aşırı uzatmayalım
    metin = metin[:150].strip()

    # Windows nokta/boşluk problemi
    metin = metin.rstrip(". ")

    return metin


# ============================================================
# 5. HTTP OTURUMU
# ============================================================

session = requests.Session()

session.headers.update(
    {
        "User-Agent": (
            "Mozilla/5.0 "
            "(Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 "
            "(KHTML, like Gecko) "
            "Chrome/155.0 Safari/537.36"
        ),
        "Accept": (
            "application/pdf,"
            "application/octet-stream;q=0.9,"
            "*/*;q=0.8"
        ),
    }
)


# ============================================================
# 6. PDF KONTROLÜ
# ============================================================

def pdf_mi(response):

    content_type = (
        response.headers
        .get("Content-Type", "")
        .lower()
    )

    if "application/pdf" in content_type:
        return True

    # Bazı sunucular Content-Type bilgisini yanlış verebilir.
    # Bu nedenle PDF magic bytes da kontrol edilir.
    if response.content[:5] == b"%PDF-":
        return True

    return False


# ============================================================
# 7. İNDİRME
# ============================================================

rapor = []

toplam = len(df)


for sira, (_, satir) in enumerate(
    df.iterrows(),
    start=1
):

    belge_id = int(satir["belge_id"])
    belge_adi = str(satir["belge_adi"])
    url = str(satir["kaynak_url"]).strip()

    guvenli_ad = guvenli_dosya_adi(
        belge_adi
    )

    dosya_adi = (
        f"{belge_id:03d}_{guvenli_ad}.pdf"
    )

    hedef = raw_klasoru / dosya_adi


    print(
        f"[{sira}/{toplam}] "
        f"{belge_adi}"
    )


    # --------------------------------------------------------
    # DOSYA ZATEN VARSA
    # --------------------------------------------------------

    if hedef.exists() and hedef.stat().st_size > 0:

        print("   -> Zaten var, atlandı.")

        rapor.append(
            {
                "belge_id": belge_id,
                "belge_adi": belge_adi,
                "kaynak_url": url,
                "dosya_adi": dosya_adi,
                "durum": "ZATEN_VAR",
                "http_status": "",
                "boyut_byte": hedef.stat().st_size,
                "hata": "",
            }
        )

        continue


    # --------------------------------------------------------
    # İNDİR
    # --------------------------------------------------------

    try:

        response = session.get(
            url,
            timeout=60,
            allow_redirects=True
        )

        status = response.status_code

        response.raise_for_status()


        # ----------------------------------------------------
        # GERÇEKTEN PDF Mİ?
        # ----------------------------------------------------

        if not pdf_mi(response):

            content_type = response.headers.get(
                "Content-Type",
                ""
            )

            print(
                "   -> PDF değil! "
                f"Content-Type: {content_type}"
            )

            rapor.append(
                {
                    "belge_id": belge_id,
                    "belge_adi": belge_adi,
                    "kaynak_url": url,
                    "dosya_adi": dosya_adi,
                    "durum": "PDF_DEGIL",
                    "http_status": status,
                    "boyut_byte": len(response.content),
                    "hata": (
                        f"Content-Type: {content_type}"
                    ),
                }
            )

            continue


        # ----------------------------------------------------
        # DOSYAYI KAYDET
        # ----------------------------------------------------

        hedef.write_bytes(
            response.content
        )


        # Çok küçük PDF şüpheli olabilir.
        boyut = hedef.stat().st_size

        if boyut < 1000:

            hedef.unlink(missing_ok=True)

            print(
                "   -> Dosya çok küçük, "
                "geçersiz kabul edildi."
            )

            rapor.append(
                {
                    "belge_id": belge_id,
                    "belge_adi": belge_adi,
                    "kaynak_url": url,
                    "dosya_adi": dosya_adi,
                    "durum": "GECERSIZ_PDF",
                    "http_status": status,
                    "boyut_byte": boyut,
                    "hata": "PDF 1000 byte altında",
                }
            )

            continue


        print(
            f"   -> İndirildi "
            f"({boyut / 1024:.1f} KB)"
        )


        rapor.append(
            {
                "belge_id": belge_id,
                "belge_adi": belge_adi,
                "kaynak_url": url,
                "dosya_adi": dosya_adi,
                "durum": "BASARILI",
                "http_status": status,
                "boyut_byte": boyut,
                "hata": "",
            }
        )


    except requests.RequestException as e:

        print(
            f"   -> HATA: {e}"
        )

        rapor.append(
            {
                "belge_id": belge_id,
                "belge_adi": belge_adi,
                "kaynak_url": url,
                "dosya_adi": dosya_adi,
                "durum": "HATA",
                "http_status": "",
                "boyut_byte": 0,
                "hata": str(e),
            }
        )


    except Exception as e:

        print(
            f"   -> BEKLENMEYEN HATA: {e}"
        )

        rapor.append(
            {
                "belge_id": belge_id,
                "belge_adi": belge_adi,
                "kaynak_url": url,
                "dosya_adi": dosya_adi,
                "durum": "HATA",
                "http_status": "",
                "boyut_byte": 0,
                "hata": str(e),
            }
        )


    # Siteye arka arkaya çok hızlı istek göndermiyoruz.
    time.sleep(1)


# ============================================================
# 8. RAPORU KAYDET
# ============================================================

rapor_df = pd.DataFrame(
    rapor
)

rapor_df.to_csv(
    rapor_yolu,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 9. SONUÇ
# ============================================================

print()
print("==========================================")
print("PDF İNDİRME TAMAMLANDI")
print("==========================================")

print(
    rapor_df["durum"]
    .value_counts()
    .to_string()
)

print(
    "\nToplam:",
    len(rapor_df)
)

basarili_sayisi = (
    rapor_df["durum"]
    .isin(["BASARILI", "ZATEN_VAR"])
    .sum()
)

print(
    "Bilgisayarda bulunan PDF:",
    basarili_sayisi
)

print(
    "\nPDF klasörü:"
)
print(raw_klasoru)

print(
    "\nİndirme raporu:"
)
print(rapor_yolu)