import unittest

from taraf_eylem_kontrolu import taraflari_cikar


class TarafEylemCikarimTestleri(unittest.TestCase):

    def test_01_etken_taraf(self):
        sonuc = taraflari_cikar(
            "Banka müşteriye bilgi vermelidir."
        )

        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["taraf"], "banka")
        self.assertEqual(sonuc[0]["tur"], "zorunluluk")
        self.assertEqual(sonuc[0]["yapi"], "etken")
        self.assertEqual(sonuc[0]["alicilar"], ["müşteri"])

    def test_02_edilgen_taraf(self):
        sonuc = taraflari_cikar(
            "Belgeler banka tarafından hazırlanmalıdır."
        )

        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["taraf"], "banka")
        self.assertEqual(sonuc[0]["yapi"], "edilgen")
        self.assertEqual(sonuc[0]["tur"], "zorunluluk")

    def test_03_kosul_sonrasi_taraf(self):
        sonuc = taraflari_cikar(
            "Başvurunun reddedilmesi halinde banka bilgi vermelidir."
        )

        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["taraf"], "banka")

    def test_04_kefil(self):
        sonuc = taraflari_cikar(
            "Kefil borcu ödemek zorundadır."
        )

        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["taraf"], "kefil")
        self.assertEqual(sonuc[0]["tur"], "zorunluluk")

    def test_05_alici(self):
        sonuc = taraflari_cikar(
            "Banka kefile bilgi vermelidir."
        )

        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["alicilar"], ["kefil"])

    def test_06_birlesik_yukumluluk(self):
        sonuc = taraflari_cikar(
            "Banka bilgi vermelidir ve müşteri borcunu ödemelidir."
        )

        self.assertEqual(len(sonuc), 2)
        self.assertEqual(sonuc[0]["taraf"], "banka")
        self.assertEqual(sonuc[1]["taraf"], "müşteri")

    def test_07_hak_turu(self):
        sonuc = taraflari_cikar(
            "Tüketici sözleşmeden cayabilir."
        )

        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["taraf"], "müşteri")
        self.assertEqual(sonuc[0]["tur"], "hak_izin")

    def test_08_yasak_turu(self):
        sonuc = taraflari_cikar(
            "Banka müşteriden ücret alamaz."
        )

        self.assertEqual(len(sonuc), 1)
        self.assertEqual(sonuc[0]["tur"], "yasak")

    def test_09_birden_fazla_alici(self):
        sonuc = taraflari_cikar(
            "Banka müşteriye ve kefile bilgi vermelidir."
        )

        self.assertEqual(len(sonuc), 1)
        self.assertEqual(
            set(sonuc[0]["alicilar"]),
            {"müşteri", "kefil"}
        )

    def test_10_taraf_icermeyen_metin(self):
        sonuc = taraflari_cikar(
            "Ödeme süresi 14 gündür."
        )

        self.assertEqual(sonuc, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
