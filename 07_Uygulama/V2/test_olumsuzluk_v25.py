import json
import unittest

import aday_secici_v2 as m
from olumsuzluk_kontrolu import olumsuzluk_kontrolu


class TestOlumsuzluk(unittest.TestCase):

    def onem(self, kaynak, tahmin):
        u = olumsuzluk_kontrolu(kaynak, tahmin)["uyarilar"]
        return sorted({x["onem"] for x in u})

    def yuksek(self, kaynak, tahmin):
        self.assertIn("yuksek", self.onem(kaynak, tahmin))

    def temiz(self, kaynak, tahmin):
        self.assertEqual(self.onem(kaynak, tahmin), [])

    # Yon degisimi
    def test_yuklem_olumluya_donerse(self):
        self.yuksek(
            "Kart ücreti ek kart hamilinden tahsil edilmez.",
            "Kart ücreti ek kart hamilinden tahsil edilir."
        )

    def test_yuklem_olumsuza_donerse(self):
        self.yuksek(
            "Fazla ödenen tutar hesaba iade edilecektir.",
            "Fazla ödenen tutar hesaba iade edilmeyecektir."
        )

    def test_kosul_tersine_donerse(self):
        self.yuksek(
            "Kredi taksitinin vadesinde ödenmemesi halinde faiz işler.",
            "Kredi taksiti vadesinde ödenirse faiz işler."
        )

    def test_gereklilik_tersine_donerse(self):
        self.yuksek(
            "Kart şifrenizi üçüncü kişilerle paylaşmamalısınız.",
            "Kart şifrenizi üçüncü kişilerle paylaşmalısınız."
        )

    def test_yardimci_eylemin_olumsuzlugu(self):
        self.yuksek(
            "Süresinde bildirim yapan müşteri sözleşmeden dönmüş sayılır.",
            "Süresinde bildirim yapan müşteri sözleşmeden dönmüş sayılmaz."
        )

    def test_sayilir_tek_basina_da_izlenir(self):
        self.yuksek(
            "Bilinen son adrese gönderilen bildirimler geçerli sayılır.",
            "Bilinen son adrese gönderilen bildirimler geçerli sayılmaz."
        )

    # Anlam koruyan degisiklikler
    def test_ayni_metin(self):
        k = "Borç ödenmezse kart kapatılır ve limit artırılmaz."
        self.temiz(k, k)

    def test_olumsuz_kosul_bicim_degisikligi(self):
        self.temiz(
            "Kredi taksitinin vadesinde ödenmemesi halinde faiz işler.",
            "Kredi taksiti vadesinde ödenmezse faiz işler."
        )

    def test_olumsuzluk_yardimci_eyleme_tasinirsa(self):
        self.temiz(
            "Süresi geçen müşteri sözleşmeden dönmemiş sayılır.",
            "Süresi geçen müşteri sözleşmeden dönmüş sayılmaz."
        )

    def test_odeme_adi_olumsuz_sayilmaz(self):
        self.temiz(
            "Kredi ödemesi şubeden yapılır.", "Kredi ödemesi şubeden yapılır."
        )
        self.temiz(
            "Müşteri sözleşmeden cayabilir.", "Müşteri sözleşmeden cayabilir."
        )

    def test_madan_once_ve_sonra_olumludur(self):
        self.temiz(
            "Ücretin tahsil edilmesinden önce onay alınır.",
            "Ücret tahsil edilmeden önce onay alınır."
        )
        self.temiz(
            "Hesabı kapattıktan sonra bilgi verilir.",
            "Hesabı kapatmadan hemen sonra bilgi verilir."
        )

    def test_ikili_soru_yon_bildirmez(self):
        self.temiz(
            "Fatura tutarının yatırılıp yatırılmadığını müşteri izler.",
            "Fatura tutarının yatırıldığını müşteri izler."
        )

    def test_yapi_farkliysa_dusuk_onem(self):
        self.assertEqual(self.onem(
            "Kart borcunu bir yılda üçten fazla geciktirmemelisiniz.",
            "Kart borcunu bir yılda üçten fazla geciktirirseniz kart kapanır."
        ), ["dusuk"])


class TestAdaySeciciBaglantisi(unittest.TestCase):

    def degerlendir(self, kaynak, sade, kritik):
        return m.aday_degerlendir(kaynak, json.dumps({
            "sadelestirilmis_metin": sade, "kritik_bilgiler": kritik
        }, ensure_ascii=False), nli_kullan=False)

    def test_sade_metinde_yon_degisimi_red(self):
        r = self.degerlendir(
            "Kart ücreti ek kart hamilinden tahsil edilmez.",
            "Kart ücreti ek kart hamilinden tahsil edilir.", {}
        )
        self.assertEqual(r["karar"], m.RED)
        self.assertIn("olumsuzluk/yon_degisimi", r["red_nedenleri"])

    def test_kritik_bilgide_yon_degisimi_uyari(self):
        k = "Kart ücreti ek kart hamilinden tahsil edilmez."
        r = self.degerlendir(k, k, {
            "sonuc": ["Kart ücreti ek kart hamilinden tahsil edilir."]
        })
        self.assertIn("olumsuzluk/bilgi_suphesi", r["uyarilar"])
        self.assertNotIn("olumsuzluk/yon_degisimi", r["red_nedenleri"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
