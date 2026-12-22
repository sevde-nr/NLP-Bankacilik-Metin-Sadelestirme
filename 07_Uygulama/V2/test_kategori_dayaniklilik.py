import unittest

from kategori_kontrolu import (
    kaynagi_hazirla,
    bilgi_degerlendir,
    eksikleri_bul,
    KATEGORILER
)


class KategoriDayaniklilikTestleri(unittest.TestCase):

    def karar(self, kaynak, kategori, bilgi):
        return bilgi_degerlendir(
            kaynagi_hazirla(kaynak),
            kategori,
            bilgi
        )["karar"]

    def test_01_yanlis_islem(self):
        self.assertNotEqual(
            self.karar(
                "Belgelerin teslim edilmesi halinde banka hesabı açar.",
                "islem",
                "Belgelerin teslim edilmesi"
            ),
            "UYUMLU"
        )

    def test_02_dogru_kosul(self):
        self.assertEqual(
            self.karar(
                "Belgelerin teslim edilmesi halinde banka hesabı açar.",
                "kosul",
                "Belgelerin teslim edilmesi"
            ),
            "UYUMLU"
        )

    def test_03_dogru_islem(self):
        self.assertEqual(
            self.karar(
                "Banka belgeleri teslim eder.",
                "islem",
                "Belgelerin teslim edilmesi"
            ),
            "UYUMLU"
        )

    def test_04_yanlis_kosul(self):
        self.assertNotEqual(
            self.karar(
                "Banka belgeleri teslim eder.",
                "kosul",
                "Belgelerin teslim edilmesi"
            ),
            "UYUMLU"
        )

    def test_05_degisen_eylem(self):
        self.assertNotEqual(
            self.karar(
                "Banka kredi başvurusunu onaylar.",
                "islem",
                "Kredi başvurusunun reddedilmesi"
            ),
            "UYUMLU"
        )

    def test_06_belirsiz_cift_rol(self):
        self.assertEqual(
            self.karar(
                "Belgelerin teslim edilmesi halinde hesap açılır. "
                "Banka belgeleri teslim eder.",
                "islem",
                "Belgelerin teslim edilmesi"
            ),
            "BELIRSIZ"
        )

    def test_07_yanlis_taraf(self):
        self.assertNotEqual(
            self.karar(
                "Banka müşteriye belgeleri teslim eder.",
                "islem",
                "Müşterinin belgeleri teslim etmesi"
            ),
            "UYUMLU"
        )

    def test_08_eksik_islem(self):
        kaynak = (
            "Banka belgeleri teslim eder. "
            "Banka hesabı açar."
        )

        kritik = {k: [] for k in KATEGORILER}
        kritik["islem"] = [
            "Belgelerin teslim edilmesi"
        ]

        _, eksikler = eksikleri_bul(
            kaynagi_hazirla(kaynak),
            kritik
        )

        self.assertTrue(eksikler)

    def test_09_tam_islem(self):
        kaynak = (
            "Banka belgeleri teslim eder. "
            "Banka hesabı açar."
        )

        kritik = {k: [] for k in KATEGORILER}
        kritik["islem"] = [
            "Belgelerin teslim edilmesi",
            "Hesabın açılması"
        ]

        _, eksikler = eksikleri_bul(
            kaynagi_hazirla(kaynak),
            kritik
        )

        self.assertFalse(eksikler)

    def test_10_tek_dogru_islem(self):
        kritik = {k: [] for k in KATEGORILER}
        kritik["islem"] = [
            "Belgelerin teslim edilmesi"
        ]

        _, eksikler = eksikleri_bul(
            kaynagi_hazirla(
                "Banka belgeleri teslim eder."
            ),
            kritik
        )

        self.assertFalse(eksikler)


if __name__ == "__main__":
    unittest.main()
