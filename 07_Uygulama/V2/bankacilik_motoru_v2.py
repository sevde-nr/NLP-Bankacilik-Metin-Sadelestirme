import time

from dataclasses import replace

from uretim_motoru_v2 import (
    UretimAyari,
    aday_uret,
    motora_cevir,
    toplu_uret
)
from aday_secici_v2 import aday_sec, ONAY


SURUM = "V2.5_gelistirme"

# Toplu boyut 2: 6 GB bellek icin baslangic degeri; hiz olcumuyle
# kesinlestirilecek. Tekrar cezasi None: modelin varsayilani (V1 davranisi).
VARSAYILAN_AYAR = UretimAyari(toplu_boyut=2)


def sadelestir_v2(model, metin, deneme=4, ayar=VARSAYILAN_AYAR):
    """model: None (ortak motor), Motor veya V1 yukle() ciktisi."""

    if not isinstance(metin, str) or not metin.strip():
        raise ValueError("Kaynak metin bos olamaz.")

    if not isinstance(deneme, int) or not 0 <= deneme <= 4:
        raise ValueError("Deneme sayisi 0-4 arasinda olmali.")

    motor = motora_cevir(model)

    baslangic = time.perf_counter()
    uretim_suresi = 0.0
    dogrulama_suresi = 0.0

    # Ayni istek icindeki ayni adaylar bir kez dogrulanir.
    onbellek = {}

    def dogrula(uretimler):
        nonlocal dogrulama_suresi
        t = time.perf_counter()
        r = aday_sec(
            metin,
            [u["ham"] for u in uretimler],
            nli_kullan=True,
            onbellek=onbellek
        )
        dogrulama_suresi += time.perf_counter() - t
        return r

    t = time.perf_counter()
    uretimler = toplu_uret(
        motor, [metin], replace(ayar, ornekleme=False)
    )
    uretim_suresi += time.perf_counter() - t

    ilk_sonuc = sonuc = dogrula(uretimler)

    if ilk_sonuc["karar"] != ONAY and deneme > 0:
        t = time.perf_counter()
        uretimler += aday_uret(motor, metin, deneme, ayar)
        uretim_suresi += time.perf_counter() - t

        sonuc = dogrula(uretimler)

    secilen = sonuc["secilen"]

    return {
        "surum": SURUM,
        "orijinal_metin": metin,
        "karar": sonuc["karar"],
        "otomatik_onay": sonuc["otomatik_onay"],
        "insan_kontrolu_gerekli": sonuc["insan_kontrolu_gerekli"],

        "sadelestirilmis_metin":
            secilen["sadelestirilmis_metin"] if secilen else None,

        "kritik_bilgiler":
            secilen["kritik_bilgiler"] if secilen else None,

        "inceleme_taslagi": sonuc["inceleme_taslagi"],

        "ilk_karar": ilk_sonuc["karar"],
        "aday_sayisi": sonuc["aday_sayisi"],
        "onay_sayisi": sonuc["onay_sayisi"],
        "inceleme_sayisi": sonuc["inceleme_sayisi"],
        "red_sayisi": sonuc["red_sayisi"],
        "teknik_hata_sayisi": sonuc["teknik_hata_sayisi"],

        "ham_adaylar": [u["ham"] for u in uretimler],
        "uretim_kayitlari": [
            {k: v for k, v in u.items() if k != "ham"}
            for u in uretimler
        ],
        "aday_raporlari": sonuc["aday_raporlari"],

        "sureler": {
            "uretim_sn": round(uretim_suresi, 3),
            "dogrulama_sn": round(dogrulama_suresi, 3),
            "toplam_sn": round(time.perf_counter() - baslangic, 3)
        }
    }
