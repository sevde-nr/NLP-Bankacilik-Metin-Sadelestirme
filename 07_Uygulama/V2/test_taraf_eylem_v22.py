import unittest

from taraf_eylem_kontrolu import taraf_eylem_kontrolu


class TarafEylemV22Testleri(unittest.TestCase):

    def kontrol(self, kaynak, tahmin, beklenen):
        sonuc = taraf_eylem_kontrolu(kaynak, tahmin)
        self.assertEqual(
            sonuc["basarili"],
            beklenen,
            msg=str(sonuc)
        )

    def test_01_odeme_sorumlulugu(self):
        self.kontrol(
            "Müşteri taksitleri ödemek zorundadır.",
            "Banka taksitleri ödemek zorundadır.",
            False
        )

    def test_02_belge_sorumlulugu(self):
        self.kontrol(
            "Banka belge düzenlemek zorundadır.",
            "Müşteri belge düzenlemek zorundadır.",
            False
        )

    def test_03_basvuru_hakki(self):
        self.kontrol(
            "Tüketici yeniden başvurabilir.",
            "Banka yeniden başvurabilir.",
            False
        )

    def test_04_ayni_taraf_farkli_ifade(self):
        self.kontrol(
            "Banka müşteriyi bilgilendirmek zorundadır.",
            "Banka müşteriyi bilgilendirmelidir.",
            True
        )

    def test_05_yasak_esdegerligi(self):
        self.kontrol(
            "Banka müşteriden ücret alamaz.",
            "Banka müşteriden ücret tahsil edemez.",
            True
        )

    def test_06_hak_esdegerligi(self):
        self.kontrol(
            "Müşteri cayma hakkına sahiptir.",
            "Müşteri cayabilir.",
            True
        )

    def test_07_iki_farkli_yukumluluk(self):
        self.kontrol(
            "Banka belge düzenlemek zorundadır. "
            "Müşteri ödeme yapmak zorundadır.",
            "Müşteri belge düzenlemek zorundadır. "
            "Banka ödeme yapmak zorundadır.",
            False
        )

    def test_08_farkli_eylem_bicimi(self):
        self.kontrol(
            "Banka müşteriyi bilgilendirmek zorundadır.",
            "Müşteri bankayı bilgilendirmelidir.",
            False
        )

    def test_09_cumle_basinda_kosul(self):
        self.kontrol(
            "Gerekli durumlarda banka bilgi vermelidir.",
            "Gerekli durumlarda müşteri bilgi vermelidir.",
            False
        )

    def test_10_taraf_icermeyen_metin(self):
        self.kontrol(
            "Ödeme süresi 14 gündür.",
            "Ödeme süresi on dört gündür.",
            True
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
