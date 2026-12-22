
import unittest

from sayi_normalizasyonu import (
    normalize_metin,
    kritik_sayilari_cikar,
    sayisal_kontrol
)


class SayiNormalizasyonV21Testleri(
    unittest.TestCase
):

    def test_01_yanlis_tarih(self):

        sonuc = sayisal_kontrol(
            "Son ödeme tarihi 15.12.2026'dır.",
            "Son ödeme tarihi 25.12.2026'dır."
        )

        self.assertFalse(sonuc["basarili"])

    def test_02_esdeger_tarih(self):

        sonuc = sayisal_kontrol(
            "Son ödeme tarihi 15.12.2026.",
            "Son ödeme tarihi 15/12/2026."
        )

        self.assertTrue(sonuc["basarili"])

    def test_03_gecersiz_tarih(self):

        sonuc = sayisal_kontrol(
            "Son tarih 31.02.2026.",
            "Son tarih 31.02.2026."
        )

        self.assertFalse(sonuc["basarili"])

        self.assertTrue(
            sonuc["gecersiz_kaynak"]
        )

    def test_04_artik_yil(self):

        sonuc = kritik_sayilari_cikar(
            "Son tarih 29.02.2028."
        )

        self.assertIn(
            ("2028-02-29", "tarih"),
            sonuc
        )

    def test_05_liradir(self):

        sonuc = sayisal_kontrol(
            "İşlem ücreti bin beş yüz liradır.",
            "İşlem ücreti 1.500 TL'dir."
        )

        self.assertTrue(sonuc["basarili"])

    def test_06_yuzde_bestir(self):

        sonuc = sayisal_kontrol(
            "Faiz oranı yüzde beştir.",
            "Faiz oranı %5'tir."
        )

        self.assertTrue(sonuc["basarili"])

    def test_07_binde_uctur(self):

        sonuc = sayisal_kontrol(
            "Ücret oranı binde üçtür.",
            "Ücret oranı ‰3'tür."
        )

        self.assertTrue(sonuc["basarili"])

    def test_08_yuzde_on_bestir(self):

        sonuc = sayisal_kontrol(
            "Faiz oranı yüzde on beştir.",
            "Faiz oranı %15'tir."
        )

        self.assertTrue(sonuc["basarili"])

    def test_09_gun_eki(self):

        sonuc = sayisal_kontrol(
            "Cayma süresi on dört gündür.",
            "Cayma süresi 14 gündür."
        )

        self.assertTrue(sonuc["basarili"])

    def test_10_ay_eki(self):

        sonuc = sayisal_kontrol(
            "Vade süresi altı aydır.",
            "Vade süresi 6 aydır."
        )

        self.assertTrue(sonuc["basarili"])

    def test_11_dolar_usd(self):

        sonuc = sayisal_kontrol(
            "İşlem tutarı 100 dolardır.",
            "İşlem tutarı 100 USD'dir."
        )

        self.assertTrue(sonuc["basarili"])

    def test_12_para_birimi_farki(self):

        sonuc = sayisal_kontrol(
            "İşlem tutarı 100 USD.",
            "İşlem tutarı 100 TL."
        )

        self.assertFalse(sonuc["basarili"])

    def test_13_gecersiz_sayi(self):

        sonuc = sayisal_kontrol(
            "Tutar 12.34.56 TL.",
            "Tutar 12.34.56 TL."
        )

        self.assertFalse(sonuc["basarili"])

        self.assertTrue(
            sonuc["gecersiz_kaynak"]
        )

    def test_14_tarih_ve_tutar(self):

        sonuc = kritik_sayilari_cikar(
            "15.12.2026 tarihinde "
            "1.500 TL ödenir."
        )

        self.assertIn(
            ("2026-12-15", "tarih"),
            sonuc
        )

        self.assertIn(
            ("1500", "tl"),
            sonuc
        )

        self.assertEqual(len(sonuc), 2)

    def test_15_yuzde_binde_farki(self):

        sonuc = sayisal_kontrol(
            "Faiz oranı yüzde beştir.",
            "Faiz oranı binde beştir."
        )

        self.assertFalse(sonuc["basarili"])

    def test_16_bir_kelimesi(self):

        sonuc = normalize_metin(
            "Müşteri bir başvuru yapabilir."
        )

        self.assertIn("bir başvuru", sonuc)

    def test_17_kanun_numarasi(self):

        sonuc = sayisal_kontrol(
            "6502 sayılı Kanun uygulanır.",
            "Kanun uygulanır."
        )

        self.assertFalse(sonuc["basarili"])

    def test_18_ondalik_tutar(self):

        sonuc = sayisal_kontrol(
            "Ücret 1.500,50 TL.",
            "Ücret 1500,50 TL."
        )

        self.assertTrue(sonuc["basarili"])

    def test_19_liraydı(self):

        sonuc = sayisal_kontrol(
            "Ücret beş yüz liraydı.",
            "Ücret 500 TL idi."
        )

        self.assertTrue(sonuc["basarili"])

    def test_20_bir_gun(self):

        sonuc = sayisal_kontrol(
            "İşlem süresi bir gündür.",
            "İşlem süresi 1 gündür."
        )

        self.assertTrue(sonuc["basarili"])


if __name__ == "__main__":

    unittest.main(verbosity=2)

