import unittest

from mantiksal_baglac_kontrolu import (
    mantiksal_baglac_kontrolu
)


class MantiksalBaglacTestleri(unittest.TestCase):

    def kontrol(self, kaynak, tahmin, beklenen):
        sonuc = mantiksal_baglac_kontrolu(
            kaynak, tahmin
        )

        self.assertEqual(
            sonuc["basarili"],
            beklenen,
            msg=str(sonuc)
        )

    def test_01_ve_veya(self):
        self.kontrol(
            "Başvuru için kimlik ve gelir belgesi gereklidir.",
            "Başvuru için kimlik veya gelir belgesi gereklidir.",
            False
        )

    def test_02_veya_ve(self):
        self.kontrol(
            "Müşteri kimlik veya pasaport sunabilir.",
            "Müşteri kimlik ve pasaport sunabilir.",
            False
        )

    def test_03_ya_da_esdeger(self):
        self.kontrol(
            "Müşteri kimlik ya da pasaport sunabilir.",
            "Müşteri kimlik veya pasaport sunabilir.",
            True
        )

    def test_04_yahut_esdeger(self):
        self.kontrol(
            "Müşteri kimlik yahut pasaport sunabilir.",
            "Müşteri kimlik veya pasaport sunabilir.",
            True
        )

    def test_05_ayni_baglac(self):
        self.kontrol(
            "Kimlik ve gelir belgesi gereklidir.",
            "Kimlik ve gelir belgesi gereklidir.",
            True
        )

    def test_06_baglacsiz_metin(self):
        self.kontrol(
            "Ödeme süresi on dört gündür.",
            "Ödeme süresi 14 gündür.",
            True
        )

    def test_07_farkli_bankacilik_ornegi(self):
        self.kontrol(
            "İşlem için imza ve müşteri onayı gereklidir.",
            "İşlem için imza veya müşteri onayı gereklidir.",
            False
        )

    def test_08_cumle_sirasi(self):
        self.kontrol(
            "Kimlik ve pasaport gereklidir. "
            "Başvuru ücretsizdir.",
            "Başvuru ücretsizdir. "
            "Kimlik ve pasaport gereklidir.",
            True
        )

    def test_09_birden_fazla_baglac(self):
        self.kontrol(
            "Kimlik ve pasaport gereklidir. "
            "Ödeme nakit veya kart ile yapılabilir.",
            "Kimlik veya pasaport gereklidir. "
            "Ödeme nakit veya kart ile yapılabilir.",
            False
        )

    def test_10_ogelerin_sira_degismesi(self):
        self.kontrol(
            "Kimlik ve pasaport gereklidir.",
            "Pasaport ve kimlik gereklidir.",
            True
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
