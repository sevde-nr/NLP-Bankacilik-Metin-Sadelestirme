import json
from hibrit_v26.hibrit_motor import (
    hibrit_karar as onceki_motor,
    teknik_hata_var
)

VERSION = "2.8.0"


def hibrit_karar(kaynak, ham, nli_kullan=True):

    sonuc = onceki_motor(
        kaynak,
        ham,
        nli_kullan=nli_kullan
    )

    sonuc["motor_surumu"] = VERSION
    sonuc["onceki_yontem"] = sonuc["yontem"]
    sonuc["onceki_karar"] = sonuc["karar"]

    sonuc["cikti"] = None
    sonuc["inceleme_taslagi"] = None
    sonuc["otomatik_onay"] = False
    sonuc["insan_kontrolu_gerekli"] = True
    sonuc["sadelestirme_basarisi"] = False
    sonuc["kaynak_metin"] = kaynak
    sonuc["guvenlik_nedeni"] = None

    kural = next(
        a for a in sonuc["raporlar"]
        if a["yontem"] == "KURAL"
    )

    secilen = None

    for aday in sonuc["raporlar"]:

        r = aday["rapor"]

        if (
            nli_kullan
            and not teknik_hata_var(r)
            and r.get("karar") == "ONAY"
            and r.get("otomatik_onay") is True
            and r.get("metin_karari") == "ONAY"
            and r.get("kritik_karari") == "ONAY"
        ):
            secilen = aday
            break

    if secilen is not None:

        cikti = json.loads(secilen["ham"])

        if cikti["sadelestirilmis_metin"] != kaynak:

            sonuc["karar"] = "ONAY"
            sonuc["otomatik_onay"] = True
            sonuc["insan_kontrolu_gerekli"] = False
            sonuc["cikti"] = cikti
            sonuc["yontem"] = secilen["yontem"]
            sonuc["metin_karari"] = "ONAY"
            sonuc["kritik_karari"] = "ONAY"

            sonuc["guvenlik_nedeni"] = (
                "iki_dogrulama_da_onayli"
            )

            sonuc["sadelestirme_basarisi"] = None

            return sonuc

    r = kural["rapor"]
    cikti = json.loads(kural["ham"])

    sonuc["yontem"] = "KURAL"
    sonuc["metin_karari"] = r.get("metin_karari")
    sonuc["kritik_karari"] = r.get("kritik_karari")

    if teknik_hata_var(r):

        sonuc["karar"] = "INCELEME"
        sonuc["guvenlik_nedeni"] = (
            "dogrulama_tamamlanamadi"
        )

        return sonuc

    if (
        r.get("karar") == "RED"
        or r.get("metin_karari") == "RED"
        or r.get("kritik_karari") == "RED"
    ):

        sonuc["karar"] = "RED"
        sonuc["guvenlik_nedeni"] = (
            "guvenli_birlesik_cikti_yok"
        )

        return sonuc

    sonuc["karar"] = "INCELEME"

    if cikti["sadelestirilmis_metin"] == kaynak:

        sonuc["guvenlik_nedeni"] = (
            "kaynak_aynen_korundu"
        )

        sonuc["kritik_bilgi_taslagi"] = (
            cikti["kritik_bilgiler"]
        )

        return sonuc

    sonuc["inceleme_taslagi"] = cikti
    sonuc["sadelestirme_basarisi"] = None

    sonuc["guvenlik_nedeni"] = (
        "kural_tabani_insan_incelemesi"
    )

    return sonuc
