
import unittest
import json

from kategori_kontrolu import (
    KATEGORILER,
    json_ayristir,
    yapi_kontrolu,
    kategori_ipuclari,
    kategori_uyumu,
    tekrar_kontrolu,
    kaynak_sayi_kontrolu,
    kategori_kontrolu
)


def ornek_cikti(kritik):

    return {
        "sadelestirilmis_metin":
            "Musteri bankacilik islemi yapabilir.",
        "kritik_bilgiler": kritik
    }


class KategoriKontrolTestleri(unittest.TestCase):

    def test_01_gecerli_json(self):

        veri = ornek_cikti({
            "sure": ["14 gün"]
        })

        sonuc = yapi_kontrolu(
            json.dumps(veri)
        )

        self.assertTrue(sonuc["basarili"])

    def test_02_gecersiz_json(self):

        sonuc = yapi_kontrolu(
            "Bu bir JSON degil."
        )

        self.assertFalse(sonuc["basarili"])

    def test_03_bilinmeyen_kategori(self):

        sonuc = yapi_kontrolu(
            ornek_cikti({
                "bilinmeyen": ["14 gün"]
            })
        )

        self.assertFalse(sonuc["basarili"])

    def test_04_yanlis_veri_tipi(self):

        sonuc = yapi_kontrolu(
            ornek_cikti({
                "sure": "14 gün"
            })
        )

        self.assertFalse(sonuc["basarili"])

    def test_05_sekiz_kategori(self):

        sonuc = yapi_kontrolu(
            ornek_cikti({
                "sure": ["14 gün"]
            })
        )

        self.assertEqual(
            set(sonuc["kritik_bilgiler"]),
            set(KATEGORILER)
        )

    def test_06_sure(self):

        sonuc = kategori_uyumu(
            "sure",
            "14 gün içinde"
        )

        self.assertTrue(sonuc["uyumlu"])

    def test_07_tutar(self):

        sonuc = kategori_uyumu(
            "tutar_oran",
            "1500 TL"
        )

        self.assertTrue(sonuc["uyumlu"])

    def test_08_faiz_orani(self):

        sonuc = kategori_uyumu(
            "tutar_oran",
            "Yüzde beş faiz"
        )

        self.assertTrue(sonuc["uyumlu"])

    def test_09_hak_yetki(self):

        sonuc = kategori_uyumu(
            "hak_yetki",
            "Müşteri sözleşmeden cayabilir."
        )

        self.assertTrue(sonuc["uyumlu"])

    def test_10_yukumluluk(self):

        sonuc = kategori_uyumu(
            "yukumluluk",
            "Müşteri başvuru yapmak zorundadır."
        )

        self.assertTrue(sonuc["uyumlu"])

    def test_11_yasak(self):

        sonuc = kategori_uyumu(
            "kisitlama_yasak",
            "Banka müşteriden ücret alamaz."
        )

        self.assertTrue(sonuc["uyumlu"])

    def test_12_yanlis_kategori(self):

        sonuc = kategori_uyumu(
            "sure",
            "1500 TL"
        )

        self.assertFalse(sonuc["uyumlu"])

        self.assertIn(
            "tutar_oran",
            sonuc["onerilen_kategoriler"]
        )

    def test_13_kosul(self):

        sonuc = kategori_uyumu(
            "kosul",
            "Başvuru yapılması halinde"
        )

        self.assertTrue(sonuc["uyumlu"])

    def test_14_sonuc(self):

        sonuc = kategori_uyumu(
            "sonuc",
            "Hesap kapanır."
        )

        self.assertTrue(sonuc["uyumlu"])

    def test_15_ayni_kategori_tekrari(self):

        sonuc = tekrar_kontrolu({
            "sure": [
                "14 gün",
                "14 gün"
            ]
        })

        self.assertEqual(
            len(sonuc["ayni_kategori"]),
            1
        )

    def test_16_farkli_kategori_tekrari(self):

        sonuc = tekrar_kontrolu({
            "sure": ["14 gün"],
            "kosul": ["14 gün"]
        })

        self.assertEqual(
            len(sonuc["farkli_kategori"]),
            1
        )

    def test_17_yeni_sayi(self):

        sonuc = kaynak_sayi_kontrolu(
            "Müşteri 14 gün içinde cayabilir.",
            "30 gün içinde"
        )

        self.assertFalse(sonuc["basarili"])

    def test_18_kaynaktaki_sayi(self):

        sonuc = kaynak_sayi_kontrolu(
            "Müşteri on dört gün içinde cayabilir.",
            "14 gün"
        )

        self.assertTrue(sonuc["basarili"])

    def test_19_eksik_kategori(self):

        sonuc = kategori_kontrolu(
            "Müşteri 14 gün içinde cayabilir.",
            ornek_cikti({
                "sure": ["14 gün"]
            })
        )

        self.assertIn(
            "hak_yetki",
            sonuc["eksik_kategori_supheleri"]
        )

        self.assertTrue(
            sonuc["insan_kontrolu_gerekli"]
        )

    def test_20_butunlesik_kontrol(self):

        sonuc = kategori_kontrolu(
            "Müşteri 14 gün içinde cayabilir.",
            ornek_cikti({
                "sure": ["14 gün"],
                "hak_yetki": [
                    "Müşteri cayabilir."
                ]
            }),
            nli_kullan=False
        )

        self.assertTrue(
            sonuc["json_gecerli"]
        )

        self.assertEqual(
            sonuc["toplam_bilgi"],
            2
        )

        self.assertEqual(
            sonuc["uyumlu_bilgi"],
            2
        )

        self.assertEqual(
            sonuc["kategori_uyum_orani"],
            1.0
        )

        self.assertFalse(
            sonuc["insan_kontrolu_gerekli"]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
