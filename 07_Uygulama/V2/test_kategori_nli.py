
import unittest

from kategori_kontrolu import kategori_kontrolu
from anlamsal_kontrol import modeli_yukle


def cikti(sade, kritik):

    return {
        "sadelestirilmis_metin": sade,
        "kritik_bilgiler": kritik
    }


class KategoriNliTestleri(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        print("\nNLI modeli yukleniyor...")
        modeli_yukle()

    def kontrol(self, kaynak, kritik):

        sonuc = kategori_kontrolu(
            kaynak,
            cikti(kaynak, kritik),
            nli_kullan=True
        )

        print("\nKaynak:", kaynak)

        for rapor in sonuc["bilgi_raporlari"]:

            print("Kategori:", rapor["kategori"])
            print("Bilgi:", rapor["bilgi"])

            nli = rapor.get("nli", {})

            print("NLI:", nli.get("etiket"))
            print("Skorlar:", nli.get("skorlar"))

        print(
            "Insan kontrolu:",
            sonuc["insan_kontrolu_gerekli"]
        )

        return sonuc

    def test_01_dogru_hak(self):

        kaynak = (
            "Müşteri sözleşmeden cayabilir."
        )

        sonuc = self.kontrol(
            kaynak,
            {
                "hak_yetki": [kaynak]
            }
        )

        self.assertTrue(sonuc["nli_kullanildi"])
        self.assertFalse(sonuc["nli_supheleri"])

    def test_02_uydurulan_hak(self):

        sonuc = self.kontrol(
            "Müşteri sözleşmeden cayabilir.",
            {
                "hak_yetki": [
                    "Müşteri internet üzerinden "
                    "cayma başvurusu yapabilir."
                ]
            }
        )

        self.assertTrue(sonuc["nli_supheleri"])

        self.assertTrue(
            sonuc["insan_kontrolu_gerekli"]
        )

    def test_03_ucret_celiskisi(self):

        sonuc = self.kontrol(
            "Banka müşteriden ücret alamaz.",
            {
                "hak_yetki": [
                    "Banka müşteriden ücret alabilir."
                ]
            }
        )

        self.assertTrue(sonuc["nli_supheleri"])

        self.assertTrue(
            sonuc["insan_kontrolu_gerekli"]
        )

    def test_04_yanlis_sure(self):

        sonuc = self.kontrol(
            "Müşteri 14 gün içinde cayabilir.",
            {
                "sure": [
                    "Müşteri 30 gün içinde cayabilir."
                ]
            }
        )

        self.assertTrue(
            sonuc["sayisal_supheler"]
        )

        self.assertTrue(sonuc["nli_supheleri"])

    def test_05_yanlis_faiz(self):

        sonuc = self.kontrol(
            "Banka %5 faiz uygular.",
            {
                "tutar_oran": [
                    "Banka %10 faiz uygular."
                ]
            }
        )

        self.assertTrue(
            sonuc["sayisal_supheler"]
        )

        self.assertTrue(sonuc["nli_supheleri"])

    def test_06_yukumluluk_celiskisi(self):

        sonuc = self.kontrol(
            "Müşteri başvuru yapmak "
            "zorunda değildir.",
            {
                "yukumluluk": [
                    "Müşteri başvuru yapmak "
                    "zorundadır."
                ]
            }
        )

        self.assertTrue(sonuc["nli_supheleri"])

    def test_07_dogru_yukumluluk(self):

        kaynak = (
            "Müşteri başvuru yapmak zorundadır."
        )

        sonuc = self.kontrol(
            kaynak,
            {
                "yukumluluk": [kaynak]
            }
        )

        self.assertFalse(sonuc["nli_supheleri"])

    def test_08_kismi_kritik_bilgi(self):

        sonuc = self.kontrol(
            "Müşteri 14 gün içinde cayabilir. "
            "Banka müşteriden ücret alamaz.",
            {
                "hak_yetki": [
                    "Müşteri 14 gün içinde cayabilir."
                ],
                "kisitlama_yasak": [
                    "Banka müşteriden ücret alamaz."
                ]
            }
        )

        self.assertEqual(
            sonuc["toplam_bilgi"], 2
        )

        for rapor in sonuc["bilgi_raporlari"]:

            self.assertIn("nli", rapor)

            self.assertEqual(
                rapor["nli"]["durum"],
                "tamamlandi"
            )

    def test_09_uzun_kaynak(self):

        kaynak = (
            "Müşteri sözleşmeden cayabilir. "
            * 200
        )

        sonuc = self.kontrol(
            kaynak,
            {
                "hak_yetki": [
                    "Müşteri cayabilir."
                ]
            }
        )

        self.assertTrue(
            sonuc["insan_kontrolu_gerekli"]
        )

        self.assertTrue(
            any(
                suphe["neden"] == "uzun_metin"
                for suphe in sonuc["nli_supheleri"]
            )
        )

    def test_10_gecersiz_json(self):

        sonuc = kategori_kontrolu(
            "Müşteri cayabilir.",
            "Gecersiz JSON",
            nli_kullan=True
        )

        self.assertFalse(sonuc["json_gecerli"])

        self.assertTrue(
            sonuc["insan_kontrolu_gerekli"]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
