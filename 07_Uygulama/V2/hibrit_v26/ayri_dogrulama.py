from aday_secici_v2 import (
    bicim_kontrolu,
    bilgi_celiskileri
)

from sayi_normalizasyonu import sayisal_kontrol
from hukuki_kontrol import hukuki_kontrol
from olumsuzluk_kontrolu import olumsuzluk_kontrolu
from kategori_kontrolu import yapi_kontrolu, kategori_kontrolu
from anlamsal_kontrol import anlamsal_kontrol

VERSION = "2.7.0"

def yeni_rapor():
    return {
        "karar": "INCELEME",
        "red_nedenleri": [],
        "uyarilar": [],
        "kontroller": {}
    }

def tamamla(r):
    if r["red_nedenleri"]:
        r["karar"] = "RED"
    elif r["uyarilar"]:
        r["karar"] = "INCELEME"
    else:
        r["karar"] = "ONAY"

    return r

def teknik_hata(r, exc):
    r["uyarilar"].append("dogrulama_tamamlanamadi")
    r["kontroller"]["teknik_hata"] = {
        "tur": type(exc).__name__,
        "mesaj": str(exc)
    }
    return tamamla(r)

def metin_kontrol(kaynak, sade, nli_kullan=True):
    r = yeni_rapor()
    red = r["red_nedenleri"]
    uyari = r["uyarilar"]
    k = r["kontroller"]

    try:
        if not isinstance(sade, str) or not sade.strip():
            red.append("metin/gecersiz")
            return tamamla(r)

        sayi = sayisal_kontrol(kaynak, sade)
        k["sayisal"] = sayi

        for u in sayi["uyarilar"]:
            neden = "sayisal/" + u["tur"]

            if u["tur"] in {
                "gecersiz_kaynak",
                "celiskili_kaynak"
            }:
                uyari.append(neden)
            elif u["onem"] == "yuksek":
                red.append(neden)
            else:
                uyari.append(neden)

        if not sayi["basarili"] and not sayi["uyarilar"]:
            uyari.append("sayisal/belirsiz")

        hukuk = hukuki_kontrol(kaynak, sade)
        k["hukuki"] = hukuk

        if hukuk["celiskiler"]:
            red.append("hukuki/celiski")

        if not hukuk["taraf_eylem"]["basarili"]:
            red.append("hukuki/taraf_eylem")

        if not hukuk["mantiksal_baglac"]["basarili"]:
            red.append("hukuki/mantiksal_baglac")

        if hukuk["eksik"]:
            uyari.append("hukuki/eksik")

        if hukuk["yeni"]:
            uyari.append("hukuki/yeni")

        kisi = hukuk["kisi_uyumsuzluklari"]

        if kisi["kaynak"]:
            uyari.append("hukuki/kaynak_kisi")

        if kisi["tahmin"]:
            red.append("hukuki/tahmin_kisi")

        if not hukuk["basarili"]:
            uyari.append("hukuki/inceleme")

        olumsuz = olumsuzluk_kontrolu(
            kaynak, sade
        )["uyarilar"]

        k["olumsuzluk"] = olumsuz

        if any(u["onem"] == "yuksek" for u in olumsuz):
            red.append("olumsuzluk/yon_degisimi")
        elif olumsuz:
            uyari.append("olumsuzluk/suphe")

        if nli_kullan and not red:
            nli = anlamsal_kontrol(kaynak, sade)
            k["anlamsal"] = nli

            if nli["durum"] == "celiski_suphesi":
                red.append("anlamsal/celiski")
            elif not nli["basarili"]:
                uyari.append("anlamsal/inceleme")
        else:
            k["anlamsal"] = {"durum": "atlanmis"}

            if not red:
                uyari.append("anlamsal/kontrol_yapilmadi")

        r["kaynak_aynen_korundu"] = sade == kaynak

        r["kalite"] = {
            "sayisal_koruma": sayi["koruma_orani"],
            "hukuki_koruma": hukuk["koruma_orani"],
            "ileri_destek": k["anlamsal"].get(
                "ileri_destek", 0.0
            ),
            "geri_destek": k["anlamsal"].get(
                "geri_destek", 0.0
            ),
            "uzunluk_orani": len(sade) / len(kaynak)
        }

    except Exception as exc:
        return teknik_hata(r, exc)

    return tamamla(r)

def bilgi_kontrol(kaynak, sade, kritik, nli_kullan=True):
    r = yeni_rapor()
    red = r["red_nedenleri"]
    uyari = r["uyarilar"]
    k = r["kontroller"]

    try:
        if not isinstance(kritik, dict):
            red.append("kritik/gecersiz_yapi")
            return tamamla(r)

        if not kritik:
            uyari.append("kritik/bos")

        olumsuzluklar = []

        for kategori, maddeler in kritik.items():
            if not isinstance(maddeler, list):
                red.append("kritik/gecersiz_madde")
                return tamamla(r)

            for madde in maddeler:
                if not isinstance(madde, str):
                    red.append("kritik/gecersiz_madde")
                    return tamamla(r)

                for u in olumsuzluk_kontrolu(
                    kaynak, madde
                )["uyarilar"]:
                    if u["onem"] == "yuksek":
                        olumsuzluklar.append({
                            "kategori": kategori,
                            "bilgi": madde,
                            **u
                        })

        k["olumsuzluk"] = olumsuzluklar

        if olumsuzluklar:
            uyari.append("olumsuzluk/bilgi_suphesi")

        kategori = kategori_kontrolu(
            kaynak,
            {
                "sadelestirilmis_metin": sade,
                "kritik_bilgiler": kritik
            },
            nli_kullan=nli_kullan
        )

        k["kategori"] = kategori

        if kategori["karar"] == "HATALI":
            red.append("kategori/hata")

        if kategori["karar"] == "BELIRSIZ":
            uyari.append("kategori/belirsiz")

        if kategori["sayisal_supheler"]:
            uyari.append("kategori/sayisal_suphe")

        if bilgi_celiskileri(kategori):
            uyari.append("kategori/nli_celiski")

        if kategori["insan_kontrolu_gerekli"]:
            uyari.append("kategori/inceleme")

        if not nli_kullan:
            uyari.append("kritik/nli_atlandi")

        r["kalite"] = {
            "kategori_uyumu": kategori["kategori_uyum_orani"]
        }

        r["kaynakta_aynen_bulunan"] = sum(
            madde in kaynak
            for maddeler in kritik.values()
            for madde in maddeler
        )

        r["toplam_madde"] = sum(
            len(v) for v in kritik.values()
        )

        # Category checks do not prove complete coverage.
        uyari.append("kritik/kapsam_insan_incelemesi")

    except Exception as exc:
        return teknik_hata(r, exc)

    return tamamla(r)

def ayri_degerlendir(
    kaynak,
    ham,
    nli_kullan=True,
    metin_onbellek=None
):
    if not isinstance(kaynak, str) or not kaynak.strip():
        raise ValueError("Kaynak gecersiz")

    bicim = yeni_rapor()

    try:
        b = bicim_kontrolu(ham)
        y = yapi_kontrolu(ham)

        bicim["kontroller"] = {
            "bicim": b,
            "yapi": y
        }

        if b["yinelenen_anahtarlar"]:
            bicim["red_nedenleri"].append(
                "bicim/yinelenen_anahtar"
            )

        if b["json_disi_metin"]:
            bicim["uyarilar"].append(
                "bicim/json_disi_metin"
            )

        if b["beklenmeyen_anahtarlar"]:
            bicim["uyarilar"].append(
                "bicim/beklenmeyen_anahtar"
            )

        if not y["basarili"]:
            bicim["red_nedenleri"].append(
                "gecersiz_cikti_yapisi"
            )

        if y.get("uyarilar"):
            bicim["uyarilar"].append("yapisal_uyari")

    except Exception as exc:
        teknik_hata(bicim, exc)
        y = None

    tamamla(bicim)

    sade = None
    kritik = None
    metin = None
    bilgi = None

    if (
        y is not None
        and y["basarili"]
        and not bicim["red_nedenleri"]
        and "teknik_hata" not in bicim["kontroller"]
    ):
        sade = y["sadelestirilmis_metin"]
        kritik = y["kritik_bilgiler"]

        key = (kaynak, sade, nli_kullan)

        if metin_onbellek is not None and key in metin_onbellek:
            metin = metin_onbellek[key]
        else:
            metin = metin_kontrol(
                kaynak, sade, nli_kullan
            )

            if (
                metin_onbellek is not None
                and "teknik_hata" not in metin["kontroller"]
            ):
                metin_onbellek[key] = metin

        bilgi = bilgi_kontrol(
            kaynak, sade, kritik, nli_kullan
        )

    raporlar = {
        "bicim": bicim,
        "metin": metin,
        "kritik": bilgi
    }

    redler = []
    uyarilar = []

    for r in raporlar.values():
        if r is not None:
            redler.extend(r["red_nedenleri"])
            uyarilar.extend(r["uyarilar"])

    if redler:
        karar = "RED"
    elif (
        metin is None
        or bilgi is None
        or uyarilar
    ):
        karar = "INCELEME"
    else:
        karar = "ONAY"

    return {
        "karar": karar,
        "otomatik_onay": karar == "ONAY",
        "insan_kontrolu_gerekli": karar != "ONAY",
        "metin_karari": (
            metin["karar"] if metin else "ATLANDI"
        ),
        "kritik_karari": (
            bilgi["karar"] if bilgi else "ATLANDI"
        ),
        "sadelestirilmis_metin": sade,
        "kritik_bilgiler": kritik,
        "red_nedenleri": sorted(set(redler)),
        "uyarilar": sorted(set(uyarilar)),
        "kontroller": raporlar
    }
