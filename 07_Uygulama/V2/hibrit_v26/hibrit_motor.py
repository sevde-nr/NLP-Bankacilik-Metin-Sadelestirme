import json
from copy import deepcopy

from hibrit_v26.guvenli_sade import sade_kural
from hibrit_v26.kritik_cikar import kritik_cikar

VERSION = "2.7.0"


def paketle(sade, kritik):
    return json.dumps({
        "sadelestirilmis_metin": sade,
        "kritik_bilgiler": kritik
    }, ensure_ascii=False)


def model_ayristir(ham):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate key")
            result[key] = value
        return result

    try:
        obj = json.loads(
            ham, object_pairs_hook=unique
        )
        sade = obj["sadelestirilmis_metin"]
        kritik = obj["kritik_bilgiler"]

        if not isinstance(sade, str):
            return None

        if not sade.strip():
            return None

        if not isinstance(kritik, dict):
            return None

        return sade, kritik

    except (ValueError, TypeError, KeyError):
        return None


def hibrit_adaylar(kaynak, ham):
    if not isinstance(kaynak, str):
        raise TypeError("Kaynak str olmali")

    if not kaynak.strip():
        raise ValueError("Bos kaynak")

    kural = sade_kural(kaynak)
    bilgi = kritik_cikar(kaynak)

    adaylar = []
    model = model_ayristir(ham)

    if model is not None:
        adaylar.append({
            "yontem": "MODEL",
            "ham": ham
        })

        adaylar.append({
            "yontem": "HIBRIT",
            "ham": paketle(
                model[0],
                bilgi["kritik_bilgiler"]
            )
        })

    adaylar.append({
        "yontem": "KURAL",
        "ham": paketle(
            kural["metin"],
            bilgi["kritik_bilgiler"]
        )
    })

    return {
        "adaylar": adaylar,
        "degisiklikler": kural["degisiklikler"],
        "kanitlar": bilgi["kanitlar"],
        "kural_geri_donus": kural["geri_donus"],
        "kaynak_aynen_korundu": (
            kural["metin"] == kaynak
        ),
        "eslesmeyen_cumleler": bilgi.get(
            "eslesmeyen_cumleler", []
        )
    }


def teknik_hata_var(rapor):
    def ara(obj):
        if isinstance(obj, dict):
            if obj.get("teknik_hata"):
                return True
            return any(ara(v) for v in obj.values())

        if isinstance(obj, list):
            return any(ara(v) for v in obj)

        return False

    return ara(rapor)


def cikti_al(aday):
    return json.loads(aday["ham"])


def inceleme_puani(aday, kaynak):
    r = aday["rapor"]

    metin = r.get("metin_karari", "INCELEME")
    kritik = r.get("kritik_karari", "INCELEME")

    puan = {
        "ONAY": 2,
        "INCELEME": 1,
        "RED": 0
    }

    kontroller = r.get("kontroller", {})
    kalite = kontroller.get(
        "metin", {}
    ).get("kalite", {})

    ileri = kalite.get("ileri_destek") or 0
    geri = kalite.get("geri_destek") or 0

    sade = cikti_al(aday)["sadelestirilmis_metin"]

    return (
        puan.get(metin, 0),
        puan.get(kritik, 0),
        min(ileri, geri),
        -len(set(r.get("uyarilar", []))),
        sade != kaynak,
        aday["yontem"] == "KURAL"
    )


def hibrit_karar(
    kaynak,
    ham,
    nli_kullan=True,
    dogrulayici=None
):
    paket = hibrit_adaylar(kaynak, ham)

    varsayilan = dogrulayici is None
    metin_onbellek = {}

    if varsayilan:
        from hibrit_v26.ayri_dogrulama import (
            ayri_degerlendir
        )
        dogrulayici = ayri_degerlendir

    onbellek = {}
    raporlar = []

    for aday in paket["adaylar"]:
        raw = aday["ham"]

        if raw not in onbellek:
            try:
                kwargs = {
                    "nli_kullan": nli_kullan
                }

                if varsayilan:
                    kwargs["metin_onbellek"] = (
                        metin_onbellek
                    )

                rapor = dogrulayici(
                    kaynak, raw, **kwargs
                )

                if rapor.get("karar") not in (
                    "ONAY", "INCELEME", "RED"
                ):
                    raise ValueError(
                        "Gecersiz dogrulama karari"
                    )

                onbellek[raw] = rapor

            except Exception as exc:
                onbellek[raw] = {
                    "karar": "INCELEME",
                    "otomatik_onay": False,
                    "insan_kontrolu_gerekli": True,
                    "metin_karari": "INCELEME",
                    "kritik_karari": "INCELEME",
                    "red_nedenleri": [],
                    "uyarilar": [
                        "dogrulama_tamamlanamadi"
                    ],
                    "kontroller": {
                        "teknik_hata": str(exc)
                    }
                }

        raporlar.append({
            **aday,
            "rapor": deepcopy(onbellek[raw])
        })

    onayli = [
        a for a in raporlar
        if nli_kullan
        and a["rapor"]["karar"] == "ONAY"
        and a["rapor"].get("otomatik_onay") is True
        and not teknik_hata_var(a["rapor"])
        and a["rapor"].get("metin_karari") != "RED"
        and a["rapor"].get("kritik_karari") != "RED"
    ]

    kural = next(
        a for a in raporlar
        if a["yontem"] == "KURAL"
    )

    secilen = kural
    cikti = None
    taslak = None

    if onayli:
        secilen = onayli[0]
        karar = "ONAY"
        cikti = cikti_al(secilen)

    else:
        uygun = [
            a for a in raporlar
            if a["rapor"]["karar"] != "RED"
            and not teknik_hata_var(a["rapor"])
            and a["rapor"].get("metin_karari") != "RED"
            and a["rapor"].get("kritik_karari") != "RED"
        ]

        if not varsayilan:
            uygun = [
                a for a in uygun
                if a["yontem"] == "KURAL"
            ]

        if uygun:
            secilen = max(
                uygun,
                key=lambda a: inceleme_puani(
                    a, kaynak
                )
            )

            karar = "INCELEME"
            taslak = cikti_al(secilen)

        elif any(
            a["rapor"]["karar"] != "RED"
            for a in raporlar
        ):
            karar = "INCELEME"

        else:
            karar = "RED"

    return {
        "karar": karar,
        "otomatik_onay": karar == "ONAY",
        "insan_kontrolu_gerekli": karar != "ONAY",
        "yontem": secilen["yontem"],
        "metin_karari": secilen["rapor"].get(
            "metin_karari"
        ),
        "kritik_karari": secilen["rapor"].get(
            "kritik_karari"
        ),
        "cikti": cikti,
        "inceleme_taslagi": taslak,
        "kaynak_metin": kaynak,
        "raporlar": raporlar,
        "izlenebilirlik": {
            k: v for k, v in paket.items()
            if k != "adaylar"
        }
    }
