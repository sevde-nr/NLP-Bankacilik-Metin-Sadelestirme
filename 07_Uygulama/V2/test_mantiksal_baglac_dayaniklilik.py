import unittest

from mantiksal_baglac_kontrolu import (
    mantiksal_baglac_kontrolu
)


class BaglacDayaniklilikTestleri(unittest.TestCase):

    def kontrol(self, kaynak, tahmin, beklenen):
        sonuc = mantiksal_baglac_kontrolu(
            kaynak, tahmin
        )

        self.assertEqual(
            sonuc["basarili"],
            beklenen,
            msg=str(sonuc)
        )

    def test_01_baglac_kaybi(self):
        self.kontrol(
            "Başvuru için kimlik ve gelir belgesi gereklidir.",
            "Başvuru için kimlik gereklidir.",
            False
        )

    def test_02_ve_ile_esdegerligi(self):
        self.kontrol(
            "Kimlik ve gelir belgesi gereklidir.",
            "Kimlik ile gelir belgesi gereklidir.",
            True
        )

    def test_03_ile_veya_farki(self):
        self.kontrol(
            "Kimlik ile gelir belgesi gereklidir.",
            "Kimlik veya gelir belgesi gereklidir.",
            False
        )

    def test_04_arac_bildiren_ile(self):
        self.kontrol(
            "Müşteri kart ile ödeme yapabilir.",
            "Müşteri kart kullanarak ödeme yapabilir.",
            True
        )

    def test_05_ters_sirali_baglac_hatasi(self):
        self.kontrol(
            "Kimlik ve pasaport gereklidir.",
            "Pasaport veya kimlik gereklidir.",
            False
        )

    def test_06_ayri_cumle_esdegerligi(self):
        self.kontrol(
            "Kimlik ve pasaport gereklidir.",
            "Kimlik gereklidir. Pasaport gereklidir.",
            True
        )

    def test_07_alternatif_kaybi(self):
        self.kontrol(
            "Ödeme nakit veya kart ile yapılabilir.",
            "Ödeme nakit yapılabilir.",
            False
        )

    def test_08_iki_kosul_degismesi(self):
        self.kontrol(
            "Kimlik ve pasaport gereklidir. "
            "Ödeme nakit veya kart ile yapılabilir.",
            "Kimlik veya pasaport gereklidir. "
            "Ödeme nakit ve kart ile yapılabilir.",
            False
        )

    def test_09_hem_hem_esdegerligi(self):
        self.kontrol(
            "Kimlik ve pasaport gereklidir.",
            "Hem kimlik hem de pasaport gereklidir.",
            True
        )

    def test_10_hem_hem_veya_farki(self):
        self.kontrol(
            "Hem kimlik hem de pasaport gereklidir.",
            "Kimlik veya pasaport gereklidir.",
            False
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
