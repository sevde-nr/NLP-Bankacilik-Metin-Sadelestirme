import unittest

from sayi_normalizasyonu import (
    sayisal_ogeler,
    kritik_sayilari_cikar,
)


class AltiBaglamTestleri(unittest.TestCase):

    def test_alti_baglamlari(self):

        ornekler = [
            ("8.300 TL ve alt\u0131", ["8300"]),
            ("18 ya\u015f ve alt\u0131", ["18"]),
            ("alt\u0131 ay", ["6"]),
            ("alt\u0131 taksit", ["6"]),
            ("yirmi alt\u0131 g\u00fcn", ["26"]),
            ("alt\u0131 y\u00fcz TL", ["600"]),
            ("imza alt\u0131", []),
            ("kay\u0131t alt\u0131", []),
            ("3 veya alt\u0131 ay", ["3", "6"]),
            ("be\u015f ve alt\u0131 taksit", ["5", "6"]),
            ("y\u00fczde alt\u0131", ["6"]),
            ("alt\u0131 bin TL", ["6000"]),
            ("be\u015f veya alt\u0131 adet", ["5", "6"]),
            ("100 TL veya alt\u0131", ["100"]),
            ("be\u015f ve alt\u0131 ki\u015fi", ["5", "6"]),
        ]

        for metin, beklenen in ornekler:

            with self.subTest(metin=metin):

                sonuc = [
                    str(o["oge"][0])
                    for o in sayisal_ogeler(metin)
                ]

                self.assertEqual(sonuc, beklenen)

                kritik = [
                    str(o[0])
                    for o in kritik_sayilari_cikar(metin)
                ]

                self.assertEqual(kritik, beklenen)


if __name__ == "__main__":
    unittest.main()
