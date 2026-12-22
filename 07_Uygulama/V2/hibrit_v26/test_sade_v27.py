import unittest
from hibrit_v26.guvenli_sade import sade_kural

class SadeV27Test(unittest.TestCase):

    def kontrol(self, kaynak, beklenen):
        sonuc = sade_kural(kaynak)
        self.assertEqual(sonuc["metin"], beklenen)
        self.assertFalse(sonuc["geri_donus"])

    def test_isbu(self):
        self.kontrol("İşbu sözleşme.", "Bu sözleşme.")

    def test_buyuk_harf(self):
        self.kontrol("İŞBU SÖZLEŞME.", "BU SÖZLEŞME.")

    def test_sehven(self):
        self.kontrol("Sehven gönderildi.",
                     "Yanlışlıkla gönderildi.")

    def test_muvafakat_eki(self):
        self.kontrol("Muvafakatine gerek yoktur.",
                     "Onayına gerek yoktur.")

    def test_luzum(self):
        self.kontrol("Lüzum olmaksızın",
                     "Gerek olmadan")

    def test_tadil(self):
        self.kontrol("tadil edilmesi",
                     "değiştirilmesi")

    def test_azami(self):
        self.kontrol("Azami 14 gün.",
                     "En fazla 14 gün.")

    def test_asgari(self):
        self.kontrol("Asgari olarak 7 gün.",
                     "En az 7 gün.")

    def test_url(self):
        self.kontrol("https://ornek.com/işbu",
                     "https://ornek.com/işbu")

    def test_email(self):
        self.kontrol("işbu@ornek.com",
                     "işbu@ornek.com")

    def test_alinti(self):
        self.kontrol('"işbu" ifadesi.',
                     '"işbu" ifadesi.')

    def test_parantez(self):
        self.kontrol("İşbu metin (işbu belge).",
                     "Bu metin (işbu belge).")

    def test_hukuki_terim(self):
        self.kontrol("Akdi faiz içerisinde",
                     "Akdi faiz içinde")

    def test_olumsuzluk(self):
        self.kontrol("Sehven işlem yapılamaz.",
                     "Yanlışlıkla işlem yapılamaz.")

    def test_taraf(self):
        self.kontrol(
            "Banka, müşterinin muvafakatine gerek duymaz.",
            "Banka, müşterinin onayına gerek duymaz."
        )

    def test_kosul(self):
        self.kontrol(
            "Sözleşmenin sona ermesi halinde",
            "Sözleşmenin sona ermesi halinde"
        )

    def test_dolayisiyla(self):
        self.kontrol("Dolayısıyla ödeme yapılmaz.",
                     "Dolayısıyla ödeme yapılmaz.")

    def test_idempotent(self):
        ilk = sade_kural(
            "İşbu sözleşme içerisinde azami 14 gün."
        )["metin"]
        ikinci = sade_kural(ilk)["metin"]
        self.assertEqual(ilk, ikinci)

if __name__ == "__main__":
    unittest.main()
