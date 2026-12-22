
import unittest

from hukuki_kontrol import hukuki_kontrol


class HukukiKontrolTestleri(unittest.TestCase):

    def kontrol(self, kaynak, tahmin, beklenen):
        sonuc = hukuki_kontrol(kaynak, tahmin)

        self.assertEqual(
            sonuc["basarili"],
            beklenen,
            msg=str(sonuc)
        )

    def test_01_ceza_esdeger(self):
        self.kontrol(
            "Ceza ödemeksizin",
            "Ceza ödemeden",
            True
        )

    def test_02_ceza_celiskisi(self):
        self.kontrol(
            "Ceza ödemeden",
            "Ceza ödeyerek",
            False
        )

    def test_03_gerekce_esdeger(self):
        self.kontrol(
            "Gerekçe göstermeksizin",
            "Gerekçe göstermeden",
            True
        )

    def test_04_gerekce_celiskisi(self):
        self.kontrol(
            "Gerekçe göstermeden",
            "Gerekçe göstermek zorundadır",
            False
        )

    def test_05_ucret_celiskisi(self):
        self.kontrol(
            "Ücret alınmaz",
            "Ücret alınır",
            False
        )

    def test_06_hak_zorunluluk(self):
        self.kontrol(
            "Müşteri başvurabilir",
            "Müşteri başvurmak zorundadır",
            False
        )

    def test_07_yasak_izin(self):
        self.kontrol(
            "Sözleşme iptal edilemez",
            "Sözleşme iptal edilebilir",
            False
        )

    def test_08_sinir_celiskisi(self):
        self.kontrol(
            "En az 14 gün",
            "En fazla 14 gün",
            False
        )

    def test_09_asgari_esdeger(self):
        self.kontrol(
            "Asgari 100 TL",
            "En az 100 TL",
            True
        )

    def test_10_azami_esdeger(self):
        self.kontrol(
            "Azami 100 TL",
            "En fazla 100 TL",
            True
        )

    def test_11_sorumlu_taraf(self):
        self.kontrol(
            "Banka sorumludur",
            "Müşteri sorumludur",
            False
        )

    def test_12_istisna_kaybi(self):
        self.kontrol(
            "Vergiler hariç",
            "Vergiler",
            False
        )

    def test_13_kapsam_kaybi(self):
        self.kontrol(
            "Yalnızca kredi işlemleri",
            "Kredi işlemleri",
            False
        )

    def test_14_hak_esdeger(self):
        self.kontrol(
            "Müşteri cayma hakkına sahiptir",
            "Müşteri cayabilir",
            True
        )

    def test_15_ucret_esdeger(self):
        self.kontrol(
            "Ücret talep edilmeyecektir",
            "Ücret alınmaz",
            True
        )

    def test_16_v1_hatasi(self):
        self.kontrol(
            "Cezai şart ödemeksizin cayabilir",
            "Cezai şart ödemeyi hal ederse cayabilir",
            False
        )

    def test_17_son_tarih_kaybi(self):
        self.kontrol(
            "En geç 14 gün",
            "14 gün",
            False
        )

    def test_18_yeni_zorunluluk(self):
        self.kontrol(
            "Kredi sözleşmesi düzenlenir",
            "Müşteri başvurmak zorundadır",
            False
        )

    def test_19_kapsam_esdeger(self):
        self.kontrol(
            "Yalnızca kredi işlemleri",
            "Sadece kredi işlemleri",
            True
        )

    def test_20_dogru_cayma(self):
        self.kontrol(
            "Tüketici gerekçe göstermeksizin ve "
            "cezai şart ödemeksizin cayma hakkına sahiptir",
            "Tüketici gerekçe göstermeden ve "
            "ceza ödemeden cayabilir",
            True
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
