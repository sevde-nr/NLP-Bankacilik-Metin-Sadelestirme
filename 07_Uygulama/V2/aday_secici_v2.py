import json
import re

from copy import deepcopy

from sayi_normalizasyonu import sayisal_kontrol
from hukuki_kontrol import hukuki_kontrol
from olumsuzluk_kontrolu import olumsuzluk_kontrolu
from kategori_kontrolu import yapi_kontrolu, kategori_kontrolu
from anlamsal_kontrol import anlamsal_kontrol

ONAY = "ONAY"
INCELEME = "INCELEME"
RED = "RED"

# kategori_kontrolu ve anlamsal_kontrol ile ayni gecici esik.
# Referans metinlerde yanlis alarm orani olculmeden RED nedeni yapilmaz.
BILGI_CELISKI_ESIGI = 0.80

UST_ANAHTARLAR = {"sadelestirilmis_metin", "kritik_bilgiler"}

KOD_BLOGU = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.S)


def bicim_kontrolu(ham):
    """Ham ciktinin JSON guvenligini inceler.

    json.loads yinelenen anahtarlarda sessizce son degeri tutar; boylece
    modelin urettigi bir bilgi kontrol edilmeden kaybolabilir.
    Cozumlenemeyen cikti burada degil yapi_kontrolu icinde reddedilir.
    """

    sonuc = {
        "yinelenen_anahtarlar": [],
        "json_disi_metin": "",
        "beklenmeyen_anahtarlar": []
    }

    if isinstance(ham, dict):
        sonuc["beklenmeyen_anahtarlar"] = sorted(
            str(k) for k in set(ham) - UST_ANAHTARLAR
        )
        return sonuc

    if not isinstance(ham, str):
        return sonuc

    metin = ham.strip()
    blok = KOD_BLOGU.match(metin)

    if blok:
        metin = blok.group(1)

    bas, son = metin.find("{"), metin.rfind("}")

    if bas == -1 or son <= bas:
        return sonuc

    yinelenen = []

    def cift_oku(ciftler):
        gorulen = {}

        for anahtar, deger in ciftler:
            if anahtar in gorulen:
                yinelenen.append(anahtar)
            gorulen[anahtar] = deger

        return gorulen

    try:
        veri = json.loads(
            metin[bas:son + 1],
            object_pairs_hook=cift_oku
        )
    except json.JSONDecodeError:
        return sonuc

    sonuc["yinelenen_anahtarlar"] = sorted(set(yinelenen))
    sonuc["json_disi_metin"] = (
        metin[:bas] + " " + metin[son + 1:]
    ).strip()

    if isinstance(veri, dict):
        sonuc["beklenmeyen_anahtarlar"] = sorted(
            set(veri) - UST_ANAHTARLAR
        )

    return sonuc


def bilgi_celiskileri(kategori):
    """NLI'nin kaynakla celisik buldugu kritik bilgiler."""

    return [
        s for s in kategori.get("nli_supheleri", [])
        if (s.get("skorlar") or {}).get("contradiction", 0.0)
        >= BILGI_CELISKI_ESIGI
    ]


def aday_degerlendir(kaynak, ham, nli_kullan=True):
    rapor = {}
    redler = []
    uyarilar = []

    sonuc = {
        "karar": INCELEME,
        "otomatik_onay": False,
        "insan_kontrolu_gerekli": True,
        "sadelestirilmis_metin": None,
        "kritik_bilgiler": None,
        "red_nedenleri": redler,
        "uyarilar": uyarilar,
        "kontroller": rapor,
        "kalite": {}
    }

    if not isinstance(kaynak, str) or not kaynak.strip():
        raise ValueError("Kaynak metin bos veya gecersiz.")

    try:
        bicim = bicim_kontrolu(ham)
        rapor["bicim"] = bicim

        if bicim["yinelenen_anahtarlar"]:
            redler.append("bicim/yinelenen_anahtar")

        if bicim["json_disi_metin"]:
            uyarilar.append("bicim/json_disi_metin")

        if bicim["beklenmeyen_anahtarlar"]:
            uyarilar.append("bicim/beklenmeyen_anahtar")

        yapi = yapi_kontrolu(ham)
        rapor["yapi"] = yapi

        if not yapi["basarili"]:
            redler.append("gecersiz_cikti_yapisi")
            sonuc["karar"] = RED
            return sonuc

        sade = yapi["sadelestirilmis_metin"]
        kritik = yapi["kritik_bilgiler"]

        sonuc["sadelestirilmis_metin"] = sade
        sonuc["kritik_bilgiler"] = kritik

        if yapi["uyarilar"]:
            uyarilar.append("yapisal_uyari")

        sayi = sayisal_kontrol(kaynak, sade)
        rapor["sayisal"] = sayi

        kaynak_sorunlari = {
            "gecersiz_kaynak",
            "celiskili_kaynak"
        }

        for u in sayi["uyarilar"]:
            neden = "sayisal/" + u["tur"]

            if u["tur"] in kaynak_sorunlari:
                uyarilar.append(neden)
            elif u["onem"] == "yuksek":
                redler.append(neden)
            else:
                uyarilar.append(neden)

        if not sayi["basarili"] and not sayi["uyarilar"]:
            uyarilar.append("sayisal/belirsiz")

        hukuk = hukuki_kontrol(kaynak, sade)
        rapor["hukuki"] = hukuk

        if hukuk["celiskiler"]:
            redler.append("hukuki/celiski")

        if not hukuk["taraf_eylem"]["basarili"]:
            redler.append("hukuki/taraf_eylem")

        if not hukuk["mantiksal_baglac"]["basarili"]:
            redler.append("hukuki/mantiksal_baglac")

        if hukuk["eksik"]:
            uyarilar.append("hukuki/eksik")

        if hukuk["yeni"]:
            uyarilar.append("hukuki/yeni")

        kisi = hukuk["kisi_uyumsuzluklari"]

        if kisi["kaynak"]:
            uyarilar.append("hukuki/kaynak_kisi")

        if kisi["tahmin"]:
            redler.append("hukuki/tahmin_kisi")

        if not hukuk["basarili"]:
            uyarilar.append("hukuki/inceleme")

        olumsuzluk = olumsuzluk_kontrolu(kaynak, sade)["uyarilar"]
        bilgi_olumsuzluk = [
            {"kategori": k, "bilgi": b, **u}
            for k, bilgiler in kritik.items()
            for b in bilgiler
            for u in olumsuzluk_kontrolu(kaynak, b)["uyarilar"]
            if u["onem"] == "yuksek"
        ]
        rapor["olumsuzluk"] = {
            "sade_metin": olumsuzluk,
            "kritik_bilgiler": bilgi_olumsuzluk
        }

        if any(u["onem"] == "yuksek" for u in olumsuzluk):
            redler.append("olumsuzluk/yon_degisimi")
        elif olumsuzluk:
            uyarilar.append("olumsuzluk/suphe")

        # Kritik bilgiler kisa parcalardir; baglam az oldugu icin RED degil.
        if bilgi_olumsuzluk:
            uyarilar.append("olumsuzluk/bilgi_suphesi")

        kategori = kategori_kontrolu(
            kaynak,
            {
                "sadelestirilmis_metin": sade,
                "kritik_bilgiler": kritik
            },
            nli_kullan=nli_kullan and not redler
        )

        rapor["kategori"] = kategori

        if kategori["karar"] == "HATALI":
            redler.append("kategori/hata")

        if kategori["karar"] == "BELIRSIZ":
            uyarilar.append("kategori/belirsiz")

        if kategori["sayisal_supheler"]:
            uyarilar.append("kategori/sayisal_suphe")

        if bilgi_celiskileri(kategori):
            uyarilar.append("kategori/nli_celiski")

        if kategori["insan_kontrolu_gerekli"]:
            uyarilar.append("kategori/inceleme")

        if nli_kullan and not redler:
            nli = anlamsal_kontrol(kaynak, sade)
            rapor["anlamsal"] = nli

            if nli["durum"] == "celiski_suphesi":
                redler.append("anlamsal/celiski")
            elif not nli["basarili"]:
                uyarilar.append("anlamsal/inceleme")

        else:
            rapor["anlamsal"] = {
                "durum": "atlanmis"
            }

            if not redler:
                uyarilar.append("anlamsal/kontrol_yapilmadi")

        nli = rapor["anlamsal"]

        sonuc["kalite"] = {
            "sayisal_koruma": sayi["koruma_orani"],
            "hukuki_koruma": hukuk["koruma_orani"],
            "kategori_uyumu": kategori["kategori_uyum_orani"],
            "ileri_destek": nli.get("ileri_destek", 0.0),
            "geri_destek": nli.get("geri_destek", 0.0),
            "uzunluk_orani": len(sade) / len(kaynak)
        }

    except Exception as hata:
        uyarilar.append("dogrulama_tamamlanamadi")
        rapor["teknik_hata"] = {
            "tur": type(hata).__name__,
            "mesaj": str(hata)
        }

    if redler:
        sonuc["karar"] = RED
    elif uyarilar:
        sonuc["karar"] = INCELEME
    else:
        sonuc["karar"] = ONAY

    sonuc["otomatik_onay"] = sonuc["karar"] == ONAY
    sonuc["insan_kontrolu_gerekli"] = sonuc["karar"] != ONAY

    return sonuc


def uyari_ozeti(uyarilar):
    """(sorunlu modul sayisi, ozgun uyari sayisi)

    "hukuki/eksik" ile onun yol actigi "hukuki/inceleme" tek sorundur.
    Genel "inceleme" uyarisi yalnizca modulun baska uyarisi yoksa sayilir.
    Uyari listesi degismez; bu ozet yalnizca siralamada kullanilir.
    """

    moduller = {}

    for u in set(uyarilar):
        modul, _, tur = u.partition("/")
        moduller.setdefault(modul, set()).add(tur)

    return len(moduller), sum(
        len(turler - {"inceleme"}) or 1
        for turler in moduller.values()
    )


def siralama_anahtari(aday):
    k = aday["kalite"]
    modul_sayisi, uyari_sayisi = uyari_ozeti(aday["uyarilar"])

    return (
        int("teknik_hata" not in aday["kontroller"]),
        int("kategori/nli_celiski" not in aday["uyarilar"]),
        -modul_sayisi,
        -uyari_sayisi,
        k.get("sayisal_koruma", 0.0),
        k.get("hukuki_koruma", 0.0),
        min(
            k.get("ileri_destek", 0.0),
            k.get("geri_destek", 0.0)
        ),
        k.get("kategori_uyumu", 0.0),
        -k.get("uzunluk_orani", float("inf"))
    )


def aday_sec(kaynak, adaylar, nli_kullan=True, onbellek=None):
    """Adaylari degerlendirir ve en uygununu secer.

    onbellek: Istege bagli sozluk. Ayni kaynak, ayni ham metin ve ayni NLI
    ayari icin onceki rapor kullanilir; ayni aday ikinci kez dogrulanmaz.
    Teknik hata alan degerlendirme saklanmaz, yeniden denenir.
    """

    raporlar = []

    for i, ham in enumerate(adaylar):
        anahtar = (
            (kaynak, ham, nli_kullan)
            if onbellek is not None and isinstance(ham, str)
            else None
        )

        if anahtar is not None and anahtar in onbellek:
            r = deepcopy(onbellek[anahtar])
            r["onbellekten"] = True
        else:
            r = aday_degerlendir(
                kaynak,
                ham,
                nli_kullan=nli_kullan
            )

            if (
                anahtar is not None
                and "teknik_hata" not in r["kontroller"]
            ):
                onbellek[anahtar] = deepcopy(r)

        r["aday_id"] = i + 1
        raporlar.append(r)

    onaylananlar = [
        r for r in raporlar
        if r["karar"] == ONAY
    ]

    # Dogrulamasi tamamlanamayan aday taslak olarak sunulmaz.
    incelenecekler = [
        r for r in raporlar
        if r["karar"] == INCELEME
        and r["sadelestirilmis_metin"]
        and "teknik_hata" not in r["kontroller"]
    ]

    teknik_hatalar = [
        r for r in raporlar
        if "teknik_hata" in r["kontroller"]
    ]

    secilen = None
    taslak = None

    if onaylananlar:
        secilen = max(
            onaylananlar,
            key=siralama_anahtari
        )
        karar = ONAY

    elif incelenecekler:
        taslak = max(
            incelenecekler,
            key=siralama_anahtari
        )
        karar = INCELEME

    elif any(r["karar"] == INCELEME for r in teknik_hatalar):
        # Kritik hata kanitlanmadi ama dogrulama da bitmedi:
        # taslak verilmez, insan incelemesi istenir.
        karar = INCELEME

    else:
        karar = RED

    return {
        "karar": karar,
        "otomatik_onay": karar == ONAY,
        "insan_kontrolu_gerekli": karar != ONAY,
        "secilen": secilen,
        "inceleme_taslagi": taslak,
        "aday_sayisi": len(raporlar),
        "onay_sayisi": len(onaylananlar),
        "inceleme_sayisi": sum(
            r["karar"] == INCELEME
            for r in raporlar
        ),
        "red_sayisi": sum(
            r["karar"] == RED
            for r in raporlar
        ),
        "teknik_hata_sayisi": len(teknik_hatalar),
        "aday_raporlari": raporlar
    }
