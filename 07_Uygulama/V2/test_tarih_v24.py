import unittest

from sayi_normalizasyonu import (
    kritik_sayilari_cikar,
    metni_hazirla,
    normalize_metin,
    sayisal_kontrol
)


AYLAR = (
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"
)


def ogeler(metin):
    return [o["oge"] for o in metni_hazirla(metin)["ogeler"]]


class TarihTemel(unittest.TestCase):

    def gecer(self, kaynak, tahmin):
        sonuc = sayisal_kontrol(kaynak, tahmin)
        self.assertTrue(
            sonuc["basarili"], msg=f"{kaynak} | {tahmin}: {sonuc}"
        )

    def uyarir(self, kaynak, tahmin, tur=None):
        sonuc = sayisal_kontrol(kaynak, tahmin)
        self.assertFalse(
            sonuc["basarili"], msg=f"{kaynak} | {tahmin}: {sonuc}"
        )
        self.assertEqual(sonuc["onem"], "yuksek")
        if tur:
            self.assertIn(
                tur, [u["tur"] for u in sonuc["uyarilar"]],
                msg=str(sonuc)
            )


class AyAdiTestleri(TarihTemel):

    def test_01_on_iki_ay_rakamla_esdeger(self):
        for no, ay in enumerate(AYLAR, 1):
            with self.subTest(ay=ay):
                self.gecer(
                    f"Vade 21 {ay} 2026 tarihinde dolar.",
                    f"Vade 21.{no:02}.2026 tarihinde dolar."
                )

    def test_02_her_ay_degisikligi_hata(self):
        for eski in AYLAR:
            for yeni in AYLAR:
                if eski != yeni:
                    with self.subTest(eski=eski, yeni=yeni):
                        self.uyarir(
                            f"Ödeme 21 {eski} günü yapılır.",
                            f"Ödeme 21 {yeni} günü yapılır."
                        )

    def test_03_aralik_ocak(self):
        self.uyarir("21 Aralık", "21 Ocak", "sayi_kaybi")
        self.uyarir("21 Aralık 2021 tarihli", "21 Ocak 2021 tarihli")
        self.uyarir("21 Aralık 2026", "21.01.2026")

    def test_04_gun_degisikligi(self):
        self.uyarir("21 Aralık", "22 Aralık")
        self.uyarir("21 Aralık 2026", "22.12.2026")

    def test_05_yil_degisikligi(self):
        self.uyarir("21 Aralık 2026", "21 Aralık 2027")
        self.uyarir("21 Aralık 2026", "21.12.2027")


class YazimTestleri(TarihTemel):

    def test_06_buyuk_kucuk_harf(self):
        for tahmin in (
            "21 aralık 2026", "21 ARALIK 2026", "21 Aralık 2026"
        ):
            with self.subTest(tahmin=tahmin):
                self.gecer("21 Aralık 2026", tahmin)
        self.gecer("Vade 21 Aralık.", "Vade 21 aralık.")
        self.gecer("Vade 21 Aralık.", "VADE 21 ARALIK.")

    def test_07_turkce_karakterler(self):
        for kaynak, tahmin in (
            ("5 ŞUBAT 2026", "5 şubat 2026"),
            ("5 AĞUSTOS 2026", "5 ağustos 2026"),
            ("5 EYLÜL 2026", "5 eylül 2026"),
            ("5 KASIM 2026", "5 kasım 2026"),
            ("5 NİSAN 2026", "5 nisan 2026"),
            ("5 HAZİRAN 2026", "5 haziran 2026"),
            ("5 Şubat 2026", "5 Şubat 2026")
        ):
            with self.subTest(kaynak=kaynak):
                self.gecer(kaynak, tahmin)

    def test_08_cekim_ekleri(self):
        for metin in (
            "21 Aralık 2026'da", "21 Aralık 2026’dan itibaren",
            "21 Aralık 2026'ya kadar", "21 Aralık 2026'dır",
            "21 Aralık 2026 tarihinde", "21 Aralık 2026 günü",
            "21.12.2026'da"
        ):
            with self.subTest(metin=metin):
                self.assertEqual(
                    ogeler(metin), [("2026-12-21", "tarih")]
                )
        for metin in (
            "21 Aralık'ta", "21 Aralık’tan itibaren", "21 Aralıkta",
            "21 Aralığa kadar", "21 Aralık'a kadar"
        ):
            with self.subTest(metin=metin):
                self.assertEqual(
                    ogeler(metin), [("--12-21", "yilsiz_tarih")]
                )

    def test_09_yazili_ve_parantezli_gun(self):
        self.gecer("yirmi bir Aralık 2026", "21 Aralık 2026")
        self.gecer("21 (yirmi bir) Aralık 2026", "21 Aralık 2026")
        self.uyarir(
            "21 (yirmi iki) Aralık 2026", "21 Aralık 2026",
            "celiskili_kaynak"
        )


class YilsizTarihTestleri(TarihTemel):

    def test_10_yil_eklenmez(self):
        self.assertEqual(
            ogeler("21 Aralık"), [("--12-21", "yilsiz_tarih")]
        )
        self.uyarir("21 Aralık", "21 Aralık 2026")
        self.uyarir("21 Aralık", "21.12.2026")

    def test_11_yil_kaybi(self):
        self.uyarir("21 Aralık 2026", "21 Aralık")

    def test_12_tutar_yil_sayilmaz(self):
        for tutar in ("1500", "2000"):
            with self.subTest(tutar=tutar):
                self.assertEqual(
                    ogeler(f"5 Mart {tutar} TL ödenir."),
                    [("--03-05", "yilsiz_tarih"), (tutar, "tl")]
                )


class GecerlilikTestleri(TarihTemel):

    def test_13_gecersiz_tarihler(self):
        for metin in (
            "31 Nisan 2026", "31 Nisan", "30 Şubat",
            "32 Aralık 2026", "31 Şubat 2026", "0 Mart 2026"
        ):
            with self.subTest(metin=metin):
                self.assertEqual(ogeler(metin)[0][1], "gecersiz_tarih")
                self.uyarir(metin, metin, "gecersiz_kaynak")

    def test_14_artik_yil(self):
        self.gecer("29 Şubat 2028", "29.02.2028")
        self.uyarir("29 Şubat 2027", "29 Şubat 2027", "gecersiz_kaynak")
        self.uyarir("29 Şubat 2100", "29 Şubat 2100")

    def test_15_yilsiz_29_subat(self):
        self.gecer("29 Şubat günü", "29 Şubat tarihinde")


class CokluTarihTestleri(TarihTemel):

    KAYNAK = (
        "Başvuru 5 Ocak 2026 tarihinde başlar, "
        "ödeme 20 Mart 2026 tarihinde yapılır."
    )

    def test_16_birden_fazla_tarih(self):
        self.assertEqual(
            ogeler(self.KAYNAK),
            [("2026-01-05", "tarih"), ("2026-03-20", "tarih")]
        )
        self.gecer(
            self.KAYNAK,
            "Başvuru 05.01.2026'da başlar, ödeme 20.03.2026'da yapılır."
        )
        self.uyarir(
            self.KAYNAK,
            "Başvuru 5 Ocak 2026 tarihinde başlar, "
            "ödeme 20 Nisan 2026 tarihinde yapılır."
        )

    def test_17_yer_degistiren_tarihler(self):
        self.uyarir(
            self.KAYNAK,
            "Başvuru 20 Mart 2026 tarihinde başlar, "
            "ödeme 5 Ocak 2026 tarihinde yapılır.",
            "sayi_yer_degisikligi"
        )

    def test_18_tarih_araliklari(self):
        beklenen = [("2026-12-15", "tarih"), ("2026-12-20", "tarih")]
        for metin in (
            "15-20 Aralık 2026 arasında", "15 – 20 Aralık 2026",
            "15 ile 20 Aralık 2026", "15 ila 20 Aralık 2026",
            "15 Aralık 2026 - 20 Aralık 2026",
            "15.12.2026-20.12.2026", "15 ve 20 Aralık 2026"
        ):
            with self.subTest(metin=metin):
                self.assertEqual(ogeler(metin), beklenen)

    def test_19_aralik_degisikligi(self):
        for tahmin in (
            "15-21 Aralık 2026", "14-20 Aralık 2026",
            "15-20 Ocak 2026", "20 Aralık 2026"
        ):
            with self.subTest(tahmin=tahmin):
                self.uyarir("15-20 Aralık 2026", tahmin)

    def test_20_iki_yilli_aralik(self):
        self.gecer(
            "21 Aralık 2026 - 5 Ocak 2027",
            "21.12.2026 - 05.01.2027"
        )
        self.assertEqual(
            ogeler("21 Aralık - 5 Ocak 2027"),
            [("--12-21", "yilsiz_tarih"), ("2027-01-05", "tarih")]
        )


class KayipVeEklemeTestleri(TarihTemel):

    def test_21_tarihin_kaldirilmasi(self):
        self.uyarir(
            "Ödeme 21 Aralık 2026 tarihinde yapılır.",
            "Ödeme zamanında yapılır.", "sayi_kaybi"
        )
        self.uyarir(
            "Ödeme 21 Mart günü yapılır.",
            "Ödeme zamanında yapılır.", "sayi_kaybi"
        )

    def test_22_yeni_tarih(self):
        self.uyarir(
            "Ödeme zamanında yapılır.",
            "Ödeme 21 Aralık 2026 tarihinde yapılır.", "yeni_sayi"
        )


class TarihDisiKullanimTestleri(TarihTemel):

    def test_23_siradan_kelimeler(self):
        for metin in (
            "Satırlar arasında 5 aralık bırakılır.",
            "Satırlar arasında 5 Aralık bırakılır.",
            "Mutfakta 2 ocak bulunur.", "2 ocaklı mutfak",
            "2 ekim makinesi alınır.", "2 Ekim makinesi alınır.",
            "Faiz %5 - %10 aralığında belirlenir.",
            "100 - 500 TL aralığında ücret alınır.",
            "Ocak başında yemek pişirilir.",
            "Fiyat aralık sonunda gösterilir."
        ):
            with self.subTest(metin=metin):
                for _, birim in ogeler(metin):
                    self.assertNotIn(birim, (
                        "tarih", "yilsiz_tarih", "gecersiz_tarih",
                        "ay_adi", "ay_ve_yil"
                    ))

    def test_24_siradan_kelime_sadelestirme(self):
        self.gecer(
            "Satırlar arasında 5 aralık bırakılır.",
            "Satırlar arasında 5 boşluk bırakılır."
        )

    def test_25_belirsiz_ay_adi_sessiz_gecmez(self):
        # Kucuk harf ve ipucu yok: tarih kabul edilmez ama
        # ay adinin degismesi uyari uretir.
        self.assertEqual(ogeler("ödeme 21 aralık"), [("21", "")])
        self.uyarir(
            "ödeme 21 aralık", "ödeme 21 ocak",
            "belirsiz_ay_adi_farki"
        )
        self.gecer("ödeme 21 aralık", "ödeme 21 aralık olur")

    def test_26_madde_ve_gun_karismaz(self):
        self.assertEqual(
            ogeler("Madde 3 ve 21 Aralık tarihinde"),
            [("3", ""), ("--12-21", "yilsiz_tarih")]
        )

    def test_27_tarih_madde_no_degil(self):
        s = metni_hazirla("21. Aralık 2026 tarihinde ödenir.")
        self.assertIsNone(s["madde_no"])
        s = metni_hazirla("4.2. Ocak 2026 döneminde ödenir.")
        self.assertIn(("2026-01", "ay_ve_yil"),
                      [o["oge"] for o in s["ogeler"]])


class YalnizAyTestleri(TarihTemel):

    def test_28_ay_adi(self):
        self.gecer(
            "Haziran ayı sonuna kadar öder.",
            "haziran ayının sonuna kadar öder."
        )
        self.gecer(
            "Haziran ayı sonuna kadar öder.",
            "Haziran sonuna kadar öder."
        )
        self.uyarir(
            "Haziran ayı sonuna kadar öder.",
            "Temmuz ayı sonuna kadar öder."
        )
        self.uyarir(
            "Ocak ayı sonuna kadar öder.", "Ay sonuna kadar öder."
        )

    def test_29_ay_ve_yil(self):
        self.gecer("Aralık 2026 dönemi", "aralık 2026 dönemi")
        self.uyarir("Aralık 2026 dönemi", "Ocak 2026 dönemi")
        self.uyarir("Aralık 2026 dönemi", "Aralık 2027 dönemi")


    def test_31_ay_listesi(self):
        self.assertEqual(
            ogeler("Ocak, Şubat ve Mart aylarında ödenir."),
            [("--01", "ay_adi"), ("--02", "ay_adi"),
             ("--03", "ay_adi")]
        )
        self.gecer("Ocak ve Şubat aylarında", "ocak ve şubat aylarında")
        self.uyarir("Ocak ve Şubat aylarında", "Ocak ve Mart aylarında")
        self.uyarir("Ocak ve Şubat aylarında", "Mart ve Şubat aylarında")

    def test_32_ayin_sirali_gunu(self):
        kaynak = "Haziran ayının on beşinci gününe kadar"
        self.assertEqual(ogeler(kaynak), [("--06-15", "yilsiz_tarih")])
        self.gecer(kaynak, "haziran ayının 15. gününe kadar")
        self.gecer(kaynak, "15 Haziran gününe kadar")
        self.uyarir(kaynak, "Haziran ayının on altıncı gününe kadar")
        self.uyarir(kaynak, "Temmuz ayının on beşinci gününe kadar")
        self.assertEqual(
            ogeler("Mart ayının yedinci günü"),
            [("--03-07", "yilsiz_tarih")]
        )


class ArayuzTestleri(unittest.TestCase):

    def test_30_diger_modullerin_islevleri_degismedi(self):
        self.assertEqual(
            normalize_metin("21 Aralık 2026"), "21 aralık 2026"
        )
        self.assertEqual(
            kritik_sayilari_cikar("21 Aralık 2026"),
            [("21", ""), ("2026", "")]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
