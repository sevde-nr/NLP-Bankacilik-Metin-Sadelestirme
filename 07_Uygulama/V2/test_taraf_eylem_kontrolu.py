import unittest

from taraf_eylem_kontrolu import taraf_eylem_kontrolu


class TarafEylemTestleri(unittest.TestCase):

    def kontrol(self, kaynak, tahmin, beklenen):
        sonuc = taraf_eylem_kontrolu(kaynak, tahmin)

        self.assertEqual(
            sonuc["basarili"],
            beklenen,
            msg=str(sonuc)
        )

    def test_01_sorumlu_taraflarin_degismesi(self):
        self.kontrol(
            "Banka müşteriye bilgi vermek zorundadır. "
            "Müşteri borcunu ödemek zorundadır.",
            "Müşteri bankaya bilgi vermek zorundadır. "
            "Banka borcu ödemek zorundadır.",
            False
        )

    def test_02_hak_sahibinin_degismesi(self):
        self.kontrol(
            "Müşteri sözleşmeyi feshedebilir.",
            "Banka sözleşmeyi feshedebilir.",
            False
        )

    def test_03_cumle_sirasi(self):
        self.kontrol(
            "Banka bilgi vermek zorundadır. "
            "Müşteri ödeme yapmak zorundadır.",
            "Müşteri ödeme yapmak zorundadır. "
            "Banka bilgi vermek zorundadır.",
            True
        )

    def test_04_tuketici_musteri(self):
        self.kontrol(
            "Tüketici sözleşmeden cayabilir.",
            "Müşteri sözleşmeden cayabilir.",
            True
        )

    def test_05_yasagin_taraf_degismesi(self):
        self.kontrol(
            "Banka ücret alamaz.",
            "Müşteri ücret alamaz.",
            False
        )

    def test_06_ayni_ifade(self):
        self.kontrol(
            "Banka bilgi vermek zorundadır.",
            "Banka bilgi vermek zorundadır.",
            True
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
