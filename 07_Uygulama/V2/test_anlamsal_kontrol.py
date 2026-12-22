
import unittest

from anlamsal_kontrol import (
    anlamsal_kontrol,
    modeli_yukle,
    nli_tahmin
)


class AnlamsalKontrolTestleri(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        print("\nNLI modeli yukleniyor...")
        modeli_yukle()

    def test_01_ayni_metin(self):

        metin = "Tüketici 14 gün içinde cayabilir."

        sonuc = anlamsal_kontrol(metin, metin)

        self.assertTrue(
            sonuc["basarili"], str(sonuc)
        )

    def test_02_ceza_celiskisi(self):

        sonuc = anlamsal_kontrol(
            "Tüketici ceza ödemeden cayabilir.",
            "Tüketici caymak için ceza ödemek zorundadır."
        )

        self.assertTrue(
            sonuc["celiski_var"], str(sonuc)
        )

    def test_03_yanlis_sure(self):

        sonuc = anlamsal_kontrol(
            "Tüketici on dört gün içinde cayabilir.",
            "Tüketici 30 gün içinde cayabilir."
        )

        self.assertTrue(
            sonuc["celiski_var"], str(sonuc)
        )

    def test_04_yanlis_faiz(self):

        sonuc = anlamsal_kontrol(
            "Banka yüzde beş faiz uygular.",
            "Banka %10 faiz uygular."
        )

        self.assertTrue(
            sonuc["celiski_var"], str(sonuc)
        )

    def test_05_belirsiz_bilgi(self):

        sonuc = anlamsal_kontrol(
            "Müşteri sözleşmeden cayabilir.",
            "Müşteri internet üzerinden cayabilir."
        )

        self.assertTrue(
            sonuc["insan_kontrolu_gerekli"],
            str(sonuc)
        )

    def test_06_bos_metin(self):

        sonuc = anlamsal_kontrol(
            "Müşteri başvurabilir.",
            ""
        )

        self.assertFalse(sonuc["basarili"])

        self.assertTrue(
            sonuc["insan_kontrolu_gerekli"]
        )

    def test_07_uzun_metin(self):

        uzun_metin = (
            "Müşteri kredi sözleşmesinden cayabilir. "
            * 150
        )

        sonuc = nli_tahmin(
            uzun_metin,
            "Müşteri cayabilir."
        )

        self.assertEqual(
            sonuc["durum"],
            "uzun_metin"
        )

    def test_08_model_tekrar_yuklenmiyor(self):

        tokenizer1, model1 = modeli_yukle()
        tokenizer2, model2 = modeli_yukle()

        self.assertIs(model1, model2)
        self.assertIs(tokenizer1, tokenizer2)

    def test_09_bilgi_kaybi(self):

        sonuc = anlamsal_kontrol(
            "Müşteri 14 gün içinde cayabilir. "
            "Banka müşteriden ücret alamaz.",
            "Müşteri 14 gün içinde cayabilir."
        )

        self.assertTrue(
            sonuc["bilgi_kaybi_riski"],
            str(sonuc)
        )

    def test_10_cift_yonlu_kontrol(self):

        sonuc = anlamsal_kontrol(
            "Banka %5 faiz uygular.",
            "Banka %5 faiz uygular."
        )

        for tur in ["orijinal", "normalize"]:

            self.assertIn("ileri", sonuc[tur])
            self.assertIn("geri", sonuc[tur])

            for yon in ["ileri", "geri"]:

                skorlar = sonuc[tur][yon]["skorlar"]

                self.assertAlmostEqual(
                    sum(skorlar.values()),
                    1.0,
                    places=5
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
