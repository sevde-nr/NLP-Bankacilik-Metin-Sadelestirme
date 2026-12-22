import unittest

from taraf_eylem_kontrolu import taraf_eylem_kontrolu


class TarafEylemDayaniklilikTestleri(unittest.TestCase):

    def kontrol(self, kaynak, tahmin, beklenen):
        sonuc = taraf_eylem_kontrolu(kaynak, tahmin)
        self.assertEqual(
            sonuc["basarili"],
            beklenen,
            msg=str(sonuc)
        )

    def test_01_kosul_sonrasi_taraf(self):
        self.kontrol(
            "Başvurunun reddedilmesi halinde banka bilgi vermelidir.",
            "Başvurunun reddedilmesi halinde müşteri bilgi vermelidir.",
            False
        )

    def test_02_alici_degismesi(self):
        self.kontrol(
            "Banka müşteriye bilgi vermek zorundadır.",
            "Banka kefile bilgi vermek zorundadır.",
            False
        )

    def test_03_edilgen_sorumluluk(self):
        self.kontrol(
            "Belgeler banka tarafından hazırlanmalıdır.",
            "Belgeler müşteri tarafından hazırlanmalıdır.",
            False
        )

    def test_04_esdeger_edilgen(self):
        self.kontrol(
            "Banka belgeleri hazırlamak zorundadır.",
            "Belgeler banka tarafından hazırlanmalıdır.",
            True
        )

    def test_05_birden_fazla_eylem(self):
        self.kontrol(
            "Banka bilgi vermelidir ve müşteri borcunu ödemelidir.",
            "Müşteri bilgi vermelidir ve banka borcunu ödemelidir.",
            False
        )

    def test_06_ayni_eylem_farkli_taraflar(self):
        self.kontrol(
            "Banka belge sunmalıdır. Müşteri belge sunmalıdır.",
            "Müşteri belge sunmalıdır. Banka belge sunmalıdır.",
            True
        )

    def test_07_kosullu_esdegerlik(self):
        self.kontrol(
            "Gerekli durumlarda banka bilgi vermelidir.",
            "Banka gerekli durumlarda bilgi vermelidir.",
            True
        )

    def test_08_ortak_yukumluluk_kaybi(self):
        self.kontrol(
            "Banka belge sunmalıdır. Müşteri belge sunmalıdır.",
            "Banka belge sunmalıdır.",
            False
        )

    def test_09_kefil_sorumlulugu(self):
        self.kontrol(
            "Kefil borcu ödemek zorundadır.",
            "Müşteri borcu ödemek zorundadır.",
            False
        )

    def test_10_esdeger_eylem(self):
        self.kontrol(
            "Banka müşteriyi bilgilendirmek zorundadır.",
            "Banka müşteriyi bilgilendirmelidir.",
            True
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
