
import unittest

from sayi_normalizasyonu import sayisal_kontrol


class SayiNormalizasyonTestleri(unittest.TestCase):

    def kontrol(self, kaynak, tahmin, beklenen):
        sonuc = sayisal_kontrol(kaynak, tahmin)

        self.assertEqual(
            sonuc["basarili"],
            beklenen,
            msg=str(sonuc)
        )

    def test_01_yazili_sayi(self):
        self.kontrol("On dört gün", "14 gün", True)

    def test_02_yuzde(self):
        self.kontrol("Yüzde beş", "%5", True)

    def test_03_binde(self):
        self.kontrol("Binde beş", "‰5", True)

    def test_04_para(self):
        self.kontrol("Bin beş yüz TL", "1.500 TL", True)

    def test_05_yanlis_sayi(self):
        self.kontrol("On dört gün", "15 gün", False)

    def test_06_is_gunu(self):
        self.kontrol("14 iş günü", "14 takvim günü", False)

    def test_07_oran_farki(self):
        self.kontrol("%5", "‰5", False)

    def test_08_para_birimi(self):
        self.kontrol("1500 TL", "1500 USD", False)

    def test_09_eksik_sayi(self):
        self.kontrol("14 gün", "Belirli bir süre", False)

    def test_10_eklenen_sayi(self):
        self.kontrol("Müşteri başvurabilir.", "5 gün içinde başvurabilir.", False)

    def test_11_ondalik_sayi(self):
        self.kontrol("%2,5", "%2.5", True)

    def test_12_buyuk_sayi(self):
        self.kontrol("İki milyon TL", "2.000.000 TL", True)

    def test_13_zaman_birimi(self):
        self.kontrol("14 gün", "14 ay", False)

    def test_14_bir_kelimesi(self):
        self.kontrol("Herhangi bir gerekçe", "Gerekçe", True)

    def test_15_birden_fazla_sayi(self):
        self.kontrol(
            "On dört gün içinde bin TL",
            "14 gün içinde 1.000 TL",
            True
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
