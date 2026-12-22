import unittest
from hukuki_kontrol import hukuki_kontrol


class HukukiBaglamV24Testleri(unittest.TestCase):

    def kontrol(self, kaynak, tahmin, beklenen):
        rapor = hukuki_kontrol(kaynak, tahmin)
        self.assertEqual(rapor["basarili"], beklenen, rapor)

    def test_01_olasilik(self):
        self.kontrol(
            "Mevcut olabilecek diger kefiller.",
            "Varsa diger kefiller.",
            True
        )

    def test_02_yonelme_hali(self):
        self.kontrol(
            "Banka\u2019ya olan borcunuz gecikirse s\u00f6zle\u015fmeyi sona erdirebiliriz.",
            "Bankaya olan borcunuz gecikirse banka s\u00f6zle\u015fmeyi sona erdirebilir.",
            True
        )

    def test_03_es_anlamli_hak(self):
        self.kontrol(
            "Bankan\u0131n ba\u015fvurma hakk\u0131n\u0131n mahfuz oldu\u011funu kabul eder.",
            "Bankan\u0131n ba\u015fvurma hakk\u0131 sakl\u0131d\u0131r.",
            True
        )

    def test_04_gercek_kip_kaybi(self):
        self.kontrol(
            "S\u00f6zle\u015fmenin ifas\u0131na ba\u015flanabilecektir.",
            "S\u00f6zle\u015fme uygulanmaya ba\u015flan\u0131r.",
            False
        )

    def test_05_gercek_kisi_hatasi(self):
        self.kontrol(
            "Banka talep edebiliriz.",
            "Banka talep edebilir.",
            False
        )

    def test_06_gercek_hak_kaybi(self):
        self.kontrol(
            "Bankan\u0131n ba\u015fvurma hakk\u0131 mahfuzdur.",
            "Banka ba\u015fvurur.",
            False
        )


if __name__ == "__main__":
    unittest.main()
