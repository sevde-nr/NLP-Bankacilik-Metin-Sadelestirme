import unittest

from kritik_cikar import (
    kritik_cikar,
    cumle_araliklari,
    normalize
)

class KritikV27Test(unittest.TestCase):

    def kontrol(self, metin, kategori):
        r = kritik_cikar(metin)
        self.assertIn(kategori, r["kritik_bilgiler"])
        return r

    def test_parantezli_sure(self):
        self.kontrol("7 (yedi) gun icinde.", "sure")

    def test_yazili_sure(self):
        self.kontrol("On dort gun icinde.", "sure")

    def test_is_gunu(self):
        self.kontrol("2 is gunu icerisinde.", "sure")

    def test_cekimli_sure(self):
        self.kontrol("Iki aylik bildirim.", "sure")

    def test_kisi_eki_biz(self):
        self.kontrol("Tahsil edebiliriz.", "hak_yetki")

    def test_kisi_eki_siz(self):
        self.kontrol("Basvurabilirsiniz.", "hak_yetki")

    def test_haklarimiz(self):
        self.kontrol("Takas haklarimiz.", "hak_yetki")

    def test_mukellef(self):
        self.kontrol("Odemekle mukellefsiniz.", "yukumluluk")

    def test_durumunda(self):
        self.kontrol("Gecikme durumunda.", "kosul")

    def test_hallerde(self):
        self.kontrol("Belirlenen hallerde.", "kosul")

    def test_istisna(self):
        self.kontrol("Istisnai durumlar.", "kisitlama_yasak")

    def test_asgari_sure_degil(self):
        r = kritik_cikar("Asgari odeme tutari.")
        self.assertNotIn("sure", r["kritik_bilgiler"])

    def test_kisaltma(self):
        s = "T.C.M.B. oran belirler. Banka uygular."
        self.assertEqual(len(list(cumle_araliklari(s))), 2)

    def test_url(self):
        s = "www. akbank.com adresine bakin. Basvurun."
        self.assertEqual(len(list(cumle_araliklari(s))), 2)

    def test_madde_numarasi(self):
        s = "4.1.3. Banka tahsil eder. Musteri oder."
        self.assertEqual(len(list(cumle_araliklari(s))), 2)

    def test_islem_kisa(self):
        r = kritik_cikar("Havale islemi tamamlandi.")
        self.assertEqual(
            r["kritik_bilgiler"]["islem"],
            ["Havale islemi"]
        )

    def test_eslesmeyen_kayit(self):
        r = kritik_cikar("Bu metin aciklamadir.")
        self.assertEqual(len(r["eslesmeyen_cumleler"]), 1)

    def test_kanit_butunlugu(self):
        s = "Banka 7 (yedi) gun icinde 250 TL iade edebilir."
        r = kritik_cikar(s)

        for k in r["kanitlar"]:
            self.assertEqual(
                s[k["baslangic"]:k["bitis"]],
                k["metin"]
            )

if __name__ == "__main__":
    unittest.main(verbosity=2)
