import unittest

from guvenli_sade import sade_kural

class GuvenliSadeTest(unittest.TestCase):

    def test_sehven(self):
        r = sade_kural("Banka sehven odeme yapti.")
        self.assertIn("yanl\u0131\u015fl\u0131kla", r["metin"])

    def test_muvafakat(self):
        r = sade_kural("Musterinin muvafakati gerekir.")
        self.assertIn("onay\u0131", r["metin"])

    def test_sure(self):
        r = sade_kural("14 gun icerisinde")
        self.assertIn("14", r["metin"])

    def test_turkce_sure(self):
        r = sade_kural("14 g\u00fcn i\u00e7erisinde")
        self.assertEqual(
            r["metin"],
            "14 g\u00fcn i\u00e7inde"
        )

    def test_sayi(self):
        s = "250 TL ve %15,00"
        self.assertEqual(sade_kural(s)["metin"], s)

    def test_hukuki_terim(self):
        s = "Rehin, takas ve mahsup hakki."
        self.assertEqual(sade_kural(s)["metin"], s)

    def test_olumsuzluk(self):
        s = "Banka ucret talep edemez."
        self.assertEqual(sade_kural(s)["metin"], s)

    def test_taraf(self):
        s = "Banka musteriden tahsil edebilir."
        self.assertEqual(sade_kural(s)["metin"], s)

    def test_istisna(self):
        s = "Vergiler haric tum ucretler."
        self.assertEqual(sade_kural(s)["metin"], s)

    def test_bos(self):
        self.assertEqual(sade_kural("")["metin"], "")

    def test_degisiklik_kaydi(self):
        r = sade_kural("sehven")
        self.assertEqual(len(r["degisiklikler"]), 1)

    def test_tekrar(self):
        r = sade_kural("sehven sehven")
        self.assertEqual(len(r["degisiklikler"]), 2)

    def test_idempotent(self):
        r = sade_kural("sehven")
        r2 = sade_kural(r["metin"])
        self.assertEqual(r["metin"], r2["metin"])

    def test_yanlis_tip(self):
        with self.assertRaises(TypeError):
            sade_kural(None)

    def test_kismi_kelime(self):
        s = "muvafakatname"
        self.assertEqual(sade_kural(s)["metin"], s)

if __name__ == "__main__":
    unittest.main(verbosity=2)
