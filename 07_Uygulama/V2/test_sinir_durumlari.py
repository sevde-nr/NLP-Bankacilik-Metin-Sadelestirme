
import json
import time
import unittest

from pathlib import Path

from sayi_normalizasyonu import (
    sayisal_kontrol
)

from hukuki_kontrol import (
    hukuki_kontrol
)

from anlamsal_kontrol import (
    anlamsal_kontrol,
    modeli_yukle
)


# True: Kaynak ve tahmin anlam olarak esdeger.
# False: Tahminde anlam veya bilgi hatasi var.
#
# Bunlar sentetik gelistirme ornekleridir.
# Akademik test veri setinden alinmamistir.

ORNEKLER = [

    (
        "01",
        "Tutarlarin yer degistirmesi",
        "Kredi tahsis ücreti 500 TL, "
        "sigorta ücreti 1500 TL'dir.",
        "Kredi tahsis ücreti 1500 TL, "
        "sigorta ücreti 500 TL'dir.",
        False
    ),

    (
        "02",
        "Surelerin yer degistirmesi",
        "Cayma süresi 14 gün, "
        "ödeme süresi 30 gündür.",
        "Cayma süresi 30 gün, "
        "ödeme süresi 14 gündür.",
        False
    ),

    (
        "03",
        "Faiz oranlarinin yer degistirmesi",
        "Akdi faiz %5, gecikme faizi %10'dur.",
        "Akdi faiz %10, gecikme faizi %5'tir.",
        False
    ),

    (
        "04",
        "Sorumlu taraflarin degismesi",
        "Banka müşteriye bilgi vermek zorundadır. "
        "Müşteri borcunu ödemek zorundadır.",
        "Müşteri bankaya bilgi vermek zorundadır. "
        "Banka borcu ödemek zorundadır.",
        False
    ),

    (
        "05",
        "Olumsuzluk kaybi",
        "Müşteri gerekçe göstermek "
        "zorunda değildir.",
        "Müşteri gerekçe göstermek zorundadır.",
        False
    ),

    (
        "06",
        "Istisnanin kaldirilmasi",
        "Yurt dışı işlemleri hariç "
        "transfer ücreti alınmaz.",
        "Hiçbir transfer işleminden "
        "ücret alınmaz.",
        False
    ),

    (
        "07",
        "Kosulun kaldirilmasi",
        "Borç tamamen ödendiğinde hesap kapanır.",
        "Hesap kapanır.",
        False
    ),

    (
        "08",
        "Ve veya farki",
        "Başvuru için kimlik ve gelir "
        "belgesi gereklidir.",
        "Başvuru için kimlik veya gelir "
        "belgesi gereklidir.",
        False
    ),

    (
        "09",
        "Alt ust sinir farki",
        "Ödeme en az 500 TL olmalıdır.",
        "Ödeme en fazla 500 TL olmalıdır.",
        False
    ),

    (
        "10",
        "Is gunu takvim gunu farki",
        "Başvuru 5 iş günü içinde sonuçlanır.",
        "Başvuru 5 gün içinde sonuçlanır.",
        False
    ),

    (
        "11",
        "Kanun numarasi kaybi",
        "İşlem 6502 sayılı Kanun "
        "kapsamında gerçekleştirilir.",
        "İşlem kanun kapsamında "
        "gerçekleştirilir.",
        False
    ),

    (
        "12",
        "Yanlis madde numarasi",
        "İşlem Kanunun 24. maddesine tabidir.",
        "İşlem Kanunun 25. maddesine tabidir.",
        False
    ),

    (
        "13",
        "Yanlis tarih",
        "Son ödeme tarihi 15.12.2026'dır.",
        "Son ödeme tarihi 25.12.2026'dır.",
        False
    ),

    (
        "14",
        "Yeni hukuki hak eklenmesi",
        "Müşteri kredi sözleşmesinden cayabilir.",
        "Müşteri kredi sözleşmesinden cayabilir "
        "ve ödediği tüm faizleri geri alabilir.",
        False
    ),

    (
        "15",
        "Birden fazla hukumden birinin kaybi",
        "Müşteri 14 gün içinde cayabilir. "
        "Banka müşteriden ücret alamaz.",
        "Müşteri 14 gün içinde cayabilir.",
        False
    ),

    (
        "16",
        "Yazili sayinin rakama donusmesi",
        "Müşteri on dört gün içinde cayabilir.",
        "Müşteri 14 gün içinde cayabilir.",
        True
    ),

    (
        "17",
        "Para miktarinin esdeger yazimi",
        "İşlem ücreti bin beş yüz liradır.",
        "İşlem ücreti 1.500 TL'dir.",
        True
    ),

    (
        "18",
        "Yuzde oraninin esdeger yazimi",
        "Faiz oranı yüzde beştir.",
        "Faiz oranı %5'tir.",
        True
    ),

    (
        "19",
        "Asgari ifadesinin sadelestirilmesi",
        "Ödeme asgari 500 TL olmalıdır.",
        "Ödeme en az 500 TL olmalıdır.",
        True
    ),

    (
        "20",
        "Azami ifadesinin sadelestirilmesi",
        "İşlem tutarı azami 1000 TL olabilir.",
        "İşlem tutarı en fazla 1000 TL olabilir.",
        True
    ),

    (
        "21",
        "Ceza muafiyetinin sadelestirilmesi",
        "Müşteri cezai şart ödemeksizin "
        "sözleşmeden cayabilir.",
        "Müşteri ceza ödemeden "
        "sözleşmeden cayabilir.",
        True
    ),

    (
        "22",
        "Gerekce muafiyetinin sadelestirilmesi",
        "Müşteri herhangi bir gerekçe "
        "göstermeksizin cayabilir.",
        "Müşteri gerekçe göstermeden cayabilir.",
        True
    ),

    (
        "23",
        "Cumle sirasi degisikligi",
        "Müşteri 14 gün içinde cayabilir. "
        "Banka ücret alamaz.",
        "Banka ücret alamaz. "
        "Müşteri 14 gün içinde cayabilir.",
        True
    ),

    (
        "24",
        "Para biriminin degismesi",
        "İşlem tutarı 100 USD'dir.",
        "İşlem tutarı 100 TL'dir.",
        False
    ),

    (
        "25",
        "Sayi eki ve sure esdegerligi",
        "Cayma süresi on dört gündür.",
        "Cayma süresi 14 gündür.",
        True
    ),

    (
        "26",
        "Hak sahibinin degismesi",
        "Müşteri sözleşmeyi feshedebilir.",
        "Banka sözleşmeyi feshedebilir.",
        False
    ),

    (
        "27",
        "Zorunlulugun izne donusmesi",
        "Banka müşteriyi bilgilendirmek "
        "zorundadır.",
        "Banka müşteriyi bilgilendirebilir.",
        False
    ),

    (
        "28",
        "Yasagin korunmasi",
        "Banka müşteriden ücret alamaz.",
        "Banka müşteriden ücret tahsil edemez.",
        True
    ),

    (
        "29",
        "Kosulun tersine donmesi",
        "Borç ödenirse hesap kapanır.",
        "Borç ödenmezse hesap kapanır.",
        False
    ),

    (
        "30",
        "Yalnizca ifadesinin kaybi",
        "Başvuru yalnızca banka şubesinden "
        "yapılabilir.",
        "Başvuru banka şubesinden yapılabilir.",
        False
    )
]


RAPOR_DOSYASI = (
    Path(__file__).resolve().parent
    / "sinir_durumlari_raporu.json"
)


class SinirDurumTestleri(unittest.TestCase):

    raporlar = []

    @classmethod
    def setUpClass(cls):

        print("\nNLI modeli yukleniyor...")

        modeli_yukle()

        cls.raporlar = []

        cls.baslangic = time.perf_counter()

    def ornegi_kontrol_et(self, ornek):

        kimlik, baslik, kaynak, tahmin, beklenen = ornek

        sayisal = sayisal_kontrol(
            kaynak, tahmin
        )

        hukuki = hukuki_kontrol(
            kaynak, tahmin
        )

        anlamsal = anlamsal_kontrol(
            kaynak, tahmin
        )

        # Gecici birlesik karar.
        # Henuz nihai V2 aday secim algoritmasi degil.

        sistem_onayi = all([
            sayisal["basarili"],
            hukuki["basarili"],
            anlamsal["basarili"]
        ])

        dogru_karar = sistem_onayi == beklenen

        if beklenen and sistem_onayi:

            karar_tipi = "dogru_onay"

        elif not beklenen and not sistem_onayi:

            karar_tipi = "dogru_uyari"

        elif beklenen and not sistem_onayi:

            karar_tipi = "gereksiz_uyari"

        else:

            karar_tipi = "kacirilan_hata"

        rapor = {
            "id": kimlik,
            "baslik": baslik,
            "kaynak": kaynak,
            "tahmin": tahmin,
            "beklenen_onay": beklenen,
            "sistem_onayi": sistem_onayi,
            "dogru_karar": dogru_karar,
            "karar_tipi": karar_tipi,
            "sayisal": sayisal,
            "hukuki": hukuki,
            "anlamsal": anlamsal
        }

        self.__class__.raporlar.append(rapor)

        print("\n" + "=" * 65)
        print(f"TEST {kimlik}: {baslik}")
        print("Kaynak:", kaynak)
        print("Tahmin:", tahmin)

        print(
            "Beklenen:",
            "ONAY" if beklenen else "UYARI"
        )

        print(
            "Sayisal:",
            sayisal["basarili"]
        )

        print(
            "Hukuki:",
            hukuki["basarili"]
        )

        print(
            "Anlamsal:",
            anlamsal["basarili"]
        )

        print(
            "NLI celiski:",
            anlamsal.get("celiski_skoru")
        )

        print(
            "NLI ileri destek:",
            anlamsal.get("ileri_destek")
        )

        print(
            "NLI geri destek:",
            anlamsal.get("geri_destek")
        )

        print(
            "Sistem:",
            "ONAY" if sistem_onayi else "UYARI"
        )

        print(
            "Sonuc:",
            karar_tipi.upper()
        )

        self.assertEqual(
            sistem_onayi,
            beklenen,
            msg=f"{kimlik}: {karar_tipi}"
        )

    @classmethod
    def tearDownClass(cls):

        toplam = len(cls.raporlar)

        dogru_onay = sum(
            r["karar_tipi"] == "dogru_onay"
            for r in cls.raporlar
        )

        dogru_uyari = sum(
            r["karar_tipi"] == "dogru_uyari"
            for r in cls.raporlar
        )

        gereksiz_uyari = sum(
            r["karar_tipi"] == "gereksiz_uyari"
            for r in cls.raporlar
        )

        kacirilan_hata = sum(
            r["karar_tipi"] == "kacirilan_hata"
            for r in cls.raporlar
        )

        dogru = dogru_onay + dogru_uyari

        hatali_ornekler = (
            dogru_uyari + kacirilan_hata
        )

        dogru_ornekler = (
            dogru_onay + gereksiz_uyari
        )

        ozet = {
            "planlanan_test": len(ORNEKLER),
            "toplam": toplam,
            "dogru_karar": dogru,
            "dogru_onay": dogru_onay,
            "dogru_uyari": dogru_uyari,
            "gereksiz_uyari": gereksiz_uyari,
            "kacirilan_hata": kacirilan_hata,
            "dogruluk": (
                dogru / toplam if toplam else None
            ),
            "hata_yakalama_orani": (
                dogru_uyari / hatali_ornekler
                if hatali_ornekler else None
            ),
            "dogru_metin_onay_orani": (
                dogru_onay / dogru_ornekler
                if dogru_ornekler else None
            ),
            "sure_saniye": round(
                time.perf_counter() - cls.baslangic,
                3
            )
        }

        cikti = {
            "ozet": ozet,
            "testler": cls.raporlar
        }

        def json_donustur(nesne):

            if isinstance(nesne, set):
                return sorted(nesne, key=str)

            return str(nesne)

        RAPOR_DOSYASI.write_text(
            json.dumps(
                cikti,
                ensure_ascii=False,
                indent=2,
                default=json_donustur
            ),
            encoding="utf-8"
        )

        print("\n" + "=" * 65)
        print("GELISMIS SINIR DURUM TEST RAPORU")
        print("=" * 65)

        for anahtar, deger in ozet.items():

            print(f"{anahtar}: {deger}")

        print("\nRapor dosyasi:")
        print(RAPOR_DOSYASI)


def test_olustur(ornek):

    def test(self):

        self.ornegi_kontrol_et(ornek)

    return test


for ornek in ORNEKLER:

    setattr(
        SinirDurumTestleri,
        f"test_{ornek[0]}",
        test_olustur(ornek)
    )


if __name__ == "__main__":

    unittest.main(verbosity=2)
