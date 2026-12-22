import unittest

from kritik_cikar import kritik_cikar

class KritikCikarTest(unittest.TestCase):

    def test_sure(self):
        r = kritik_cikar(
            "Musteri 14 gun icinde basvurabilir."
        )
        self.assertIn("sure", r["kritik_bilgiler"])

    def test_turkce_sure(self):
        r = kritik_cikar(
            "M\u00fc\u015fteri 14 g\u00fcn i\u00e7inde ba\u015fvurabilir."
        )
        self.assertIn("sure", r["kritik_bilgiler"])

    def test_tutar(self):
        r = kritik_cikar("Ucret 250 TL olarak belirlenir.")
        self.assertIn("tutar_oran", r["kritik_bilgiler"])

    def test_oran(self):
        r = kritik_cikar("Faiz orani %15,00 olarak uygulanir.")
        self.assertIn("tutar_oran", r["kritik_bilgiler"])

    def test_kosul(self):
        r = kritik_cikar("Odeme yapilmasi halinde kredi kapanir.")
        self.assertIn("kosul", r["kritik_bilgiler"])

    def test_yukumluluk(self):
        r = kritik_cikar("Musteri borcu odemekle yukumludur.")
        self.assertIn("yukumluluk", r["kritik_bilgiler"])

    def test_yetki(self):
        r = kritik_cikar("Banka ucretleri tahsil edebilir.")
        self.assertIn("hak_yetki", r["kritik_bilgiler"])

    def test_istisna(self):
        r = kritik_cikar("Vergiler haric tum ucretler iade edilir.")
        self.assertIn("kisitlama_yasak", r["kritik_bilgiler"])

    def test_yasak(self):
        r = kritik_cikar("Kart kullanilamaz.")
        self.assertIn("kisitlama_yasak", r["kritik_bilgiler"])

    def test_islem(self):
        r = kritik_cikar("Havale islemi tamamlandi.")
        self.assertIn("islem", r["kritik_bilgiler"])

    def test_sonuc(self):
        r = kritik_cikar("Ucret iade edilecektir.")
        self.assertIn("sonuc", r["kritik_bilgiler"])

    def test_kaynak_koruma(self):
        s = "Banka 250 TL tahsil edebilir."
        r = kritik_cikar(s)

        for k in r["kanitlar"]:
            self.assertEqual(
                s[k["baslangic"]:k["bitis"]],
                k["metin"]
            )

    def test_bos(self):
        r = kritik_cikar("")
        self.assertEqual(r["madde_sayisi"], 0)

    def test_tekrar(self):
        r = kritik_cikar("250 TL. 250 TL.")
        self.assertEqual(
            len(r["kritik_bilgiler"]["tutar_oran"]),
            1
        )

    def test_inceleme(self):
        r = kritik_cikar("Banka tahsil edebilir.")
        self.assertTrue(r["inceleme_gerekli"])

    def test_uydurma_bilgi_yok(self):
        s = "Banka 7 gun icinde 250 TL iade eder."
        r = kritik_cikar(s)

        for maddeler in r["kritik_bilgiler"].values():
            for madde in maddeler:
                self.assertIn(madde, s)

    def test_yanlis_tip(self):
        with self.assertRaises(TypeError):
            kritik_cikar(None)

if __name__ == "__main__":
    unittest.main(verbosity=2)
