import unittest

from sayi_normalizasyonu import (
    madde_no_ayir,
    sayisal_kontrol
)


class V24Temel(unittest.TestCase):

    def gecer(self, kaynak, tahmin):
        sonuc = sayisal_kontrol(kaynak, tahmin)
        self.assertTrue(sonuc["basarili"], msg=str(sonuc))
        return sonuc

    def uyarir(self, kaynak, tahmin, tur=None, onem="yuksek"):
        sonuc = sayisal_kontrol(kaynak, tahmin)
        self.assertFalse(sonuc["basarili"], msg=str(sonuc))
        self.assertTrue(sonuc["insan_kontrolu_gerekli"])
        self.assertEqual(sonuc["onem"], onem, msg=str(sonuc))
        if tur:
            self.assertIn(
                tur, [u["tur"] for u in sonuc["uyarilar"]],
                msg=str(sonuc)
            )
        return sonuc


class MaddeNoTanimaTestleri(V24Temel):

    def no(self, metin, beklenen):
        self.assertEqual(madde_no_ayir(metin)[0], beklenen, msg=metin)

    def test_01_gercek_madde_numaralari(self):
        for metin, beklenen in (
            ("5.4.4. Banka, bildirim yapabilir.", "5.4.4"),
            ("2.4.Vade sonunda hesap kapanır.", "2.4"),
            ("24- Müşteri cayabilir.", "24"),
            ("3-Faiz: Yıllık uygulanır.", "3"),
            ("Madde 14.3- Takip masrafları", "14.3"),
            ("Madde 14.2 Uyuşmazlıklarda başvuru", "14.2"),
            ("Madde 1-Taraflar", "1")
        ):
            with self.subTest(metin=metin):
                self.no(metin, beklenen)

    def test_02_tarih_madde_no_degil(self):
        for metin in (
            "25.11.2025 tarihinde imzalanmıştır.",
            "25.11.2025 Tarihinde imzalanmıştır.",
            "21/12/2021 tarihli Resmî Gazete",
            "21 Aralık 2021 tarihli Tebliğ"
        ):
            with self.subTest(metin=metin):
                self.no(metin, None)

    def test_03_tutar_ve_oran_madde_no_degil(self):
        for metin in (
            "150.000 TL'ye kadar ödenir.",
            "1.500,50 TL ücret alınır.",
            "15.TL ücret alınır.",
            "15. Türk Lirası hesap",
            "%5 Faiz uygulanır.",
            "2,5 Puan eklenir."
        ):
            with self.subTest(metin=metin):
                self.no(metin, None)

    def test_04_sure_ve_miktar_madde_no_degil(self):
        for metin in (
            "30 gün içinde ödenir.",
            "14 İş Günü içinde bildirilir.",
            "5-Gün içinde ödenir.",
            "10 ana maddelik sözleşme",
            "2. Taksit ödenmezse",
            "1. Derece ipotek kurulur."
        ):
            with self.subTest(metin=metin):
                self.no(metin, None)

    def test_05_atif_madde_no_degil(self):
        for metin in (
            "6502 sayılı Kanun uygulanır.",
            "24. Maddesinde belirtilen faiz",
            "7. maddede belirtilen sınır",
            "Madde 24’de belirtilen faiz",
            "Madde 5 uyarınca ödenir."
        ):
            with self.subTest(metin=metin):
                self.no(metin, None)


class MaddeNoKarsilastirmaTestleri(V24Temel):

    def test_06_kaldirma_bicimsel_ve_gorunur(self):
        s = self.gecer(
            "5.4.4. Banka 30 gün içinde bildirir.",
            "Banka 30 gün içinde bildirir."
        )
        self.assertEqual(s["madde_no"]["kaynak"], "5.4.4")
        self.assertEqual(s["madde_no"]["durum"], "kaldirildi")
        self.assertEqual(s["madde_no"]["etki"], "bicimsel")
        self.assertEqual(
            s["bilgiler"][0]["tur"], "madde_no_kaldirildi"
        )

    def test_07_korunan_madde_no(self):
        s = self.gecer(
            "5.4.4. Banka bildirir.", "5.4.4. Banka haber verir."
        )
        self.assertEqual(s["madde_no"]["durum"], "korundu")

    def test_08_farkli_bicimde_korunan(self):
        s = self.gecer(
            "Madde 4- Banka bildirir.", "4) banka haber verir."
        )
        self.assertEqual(s["madde_no"]["durum"], "korundu")

    def test_09_degisen_madde_no(self):
        self.uyarir(
            "5.4.4. Banka bildirir.", "5.4.5. Banka bildirir.",
            "madde_no_degisti"
        )

    def test_10_eklenen_madde_no(self):
        self.uyarir(
            "Banka bildirir.", "5.4. Banka bildirir.",
            "madde_no_eklendi"
        )

    def test_11_kendi_maddesine_atif(self):
        self.uyarir(
            "4.2. Banka, 4.2. maddesi uyarınca ücret alır.",
            "Banka, 4.2. maddesi uyarınca ücret alır.",
            "madde_no_kaldirildi"
        )

    def test_12_ayni_degerli_sure_kaybi_gizlenmez(self):
        self.uyarir(
            "14. Müşteri 14 gün içinde cayabilir.",
            "Müşteri cayabilir.", "sayi_kaybi"
        )

    def test_13_bastaki_tutar_ve_tarih_kaybi(self):
        self.uyarir(
            "150.000 TL'ye kadar ödenir.", "Ödenir.", "sayi_kaybi"
        )
        self.uyarir(
            "25.11.2025 tarihinde imzalandı.", "İmzalandı.",
            "sayi_kaybi"
        )


class AtifTestleri(V24Temel):

    def test_14_kanun_atfi_kaybi(self):
        self.uyarir(
            "4.2. Banka 6502 sayılı Kanun uyarınca talep eder.",
            "Banka kanun uyarınca talep eder.",
            "hukuki_atif_kaybi"
        )

    def test_15_kanun_numarasi_degisikligi(self):
        self.uyarir(
            "6502 sayılı Kanun", "6503 sayılı Kanun",
            "hukuki_atif_kaybi"
        )

    def test_16_madde_atfi(self):
        self.gecer(
            "Kanunun 60. maddesi saklıdır.",
            "Kanunun 60. maddesi geçerlidir."
        )
        self.uyarir(
            "Kanunun 60. maddesi saklıdır.",
            "Kanunun 61. maddesi saklıdır.", "hukuki_atif_kaybi"
        )

    def test_17_resmi_gazete(self):
        self.uyarir(
            "21/12/2021 tarihli 31696 (mükerrer) sayılı "
            "Resmî Gazete",
            "21/12/2021 tarihli Resmî Gazete", "hukuki_atif_kaybi"
        )

    def test_18_teblig_sayisi(self):
        self.uyarir(
            "Tebliğ (Sayı: 2021/14) uygulanır.",
            "Tebliğ uygulanır.", "hukuki_atif_kaybi"
        )


class ParantezTestleri(V24Temel):

    def test_19_esdeger_parantezler(self):
        for kaynak, tahmin in (
            ("30 (otuz) gün içinde", "30 gün içinde"),
            ("30 (otuz) gün içinde", "otuz gün içinde"),
            ("otuz (30) gün içinde", "30 gün içinde"),
            ("30 (otuz gün) içinde", "30 gün içinde"),
            ("15 (onbeş) gün içinde", "15 gün içinde"),
            ("36 (otuz altı) ayı aşan", "36 ayı aşan"),
            ("%1 (yüzde bir)’i", "%1'i"),
            ("7. (yedinci) günden", "7. günden"),
            ("150.000 TL'ye (Yüz Elli Bin Türk Lirası) kadar",
             "150.000 TL'ye kadar"),
            ("250 TL’nin (İki yüz elli Türk Lirası) altında",
             "250 TL'nin altında")
        ):
            with self.subTest(kaynak=kaynak):
                self.gecer(kaynak, tahmin)

    def test_20_celiskili_kaynak_duzeltilmez(self):
        for tahmin in (
            "30 gün içinde", "20 gün içinde",
            "30 (yirmi) gün içinde"
        ):
            with self.subTest(tahmin=tahmin):
                self.uyarir(
                    "30 (yirmi) gün içinde", tahmin,
                    "celiskili_kaynak"
                )

    def test_21_celiskili_tahmin(self):
        self.uyarir(
            "30 (otuz) gün", "30 (yirmi) gün", "celiskili_tahmin"
        )
        self.uyarir(
            "%5 (yüzde beş)", "%5 (yüzde on)", "celiskili_tahmin"
        )

    def test_22_bagimsiz_parantez_korunur(self):
        for kaynak, tahmin in (
            ("1 yıl (on iki ay) sürer.", "1 yıl sürer."),
            ("14 gün (5 iş günü) sürer.", "14 gün sürer."),
            ("3 ay (iki taksit) ödenir.", "3 ay ödenir."),
            ("500 TL (%5) alınır.", "500 TL alınır.")
        ):
            with self.subTest(kaynak=kaynak):
                s = self.uyarir(kaynak, tahmin, "sayi_kaybi")
                self.assertEqual(
                    s["birlesen_parantezler"]["kaynak"], []
                )

    def test_23_rakamli_parantez_tekrar_varsayilmaz(self):
        self.uyarir("30 (30) gün", "30 gün")

    def test_24_deger_hatasi_parantezle_gizlenmez(self):
        self.uyarir("30 (otuz) gün", "45 gün", "sayi_kaybi")


class BirimTestleri(V24Temel):

    def test_25_yazim_esdegerligi(self):
        for kaynak, tahmin in (
            ("1 işgünü öncesinde", "1 iş günü öncesinde"),
            ("2 işgününde", "2 iş günü içinde"),
            ("1.200.000 TL'na kadar", "1.200.000 Türk lirasına kadar"),
            ("500 Türk Lirası", "500 ₺"),
            ("30 günlük süre", "30 gün süre")
        ):
            with self.subTest(kaynak=kaynak):
                self.gecer(kaynak, tahmin)

    def test_26_is_gunu_takvim_gunu(self):
        for kaynak, tahmin in (
            ("5 iş günü", "5 takvim günü"),
            ("5 işgünü", "5 gün"),
            ("5 işgününde", "5 günde"),
            ("30 (otuz) gün", "30 iş günü")
        ):
            with self.subTest(kaynak=kaynak):
                self.uyarir(kaynak, tahmin, "birim_farki")

    def test_27_ekli_birim_degisikligi(self):
        for kaynak, tahmin in (
            ("36 ayı aşan", "36 yılı aşan"),
            ("3 aylık vade", "3 günlük vade"),
            ("30 (otuz) gün içinde", "30 (otuz) ay içinde")
        ):
            with self.subTest(kaynak=kaynak):
                self.uyarir(kaynak, tahmin, "birim_farki")

    def test_28_birim_olmayan_kelimeler(self):
        self.gecer("2 ayrı hesap", "2 farklı hesap")
        self.gecer("5 yıldızlı otel", "5 yıldız otel")


class TekrarTestleri(V24Temel):

    def test_29_farkli_hukumler(self):
        for ad, kaynak, tahmin in (
            ("hukum",
             "Müşteri 30 gün içinde öder. Banka 30 gün içinde "
             "bildirir.",
             "Müşteri 30 gün içinde öder. Banka bildirir."),
            ("ucret kalemi",
             "Tahsis ücreti 500 TL, sigorta ücreti 500 TL.",
             "Tahsis ücreti 500 TL, sigorta ücreti alınır."),
            ("kosul",
             "Gecikirse %15 faiz, caymada %15 kesinti uygulanır.",
             "Gecikirse %15 faiz, caymada kesinti uygulanır."),
            ("kisa liste",
             "Havale: 5 TL. EFT: 5 TL.", "Havale: 5 TL. EFT.")
        ):
            with self.subTest(ad=ad):
                self.uyarir(kaynak, tahmin, "sayi_tekrari_farki")

    def test_30_ardisik_ayni_cumle_dusuk_onemli(self):
        s = self.uyarir(
            "Müşteri 30 gün içinde ödeme yapar. "
            "Müşteri 30 gün içinde ödeme yapar.",
            "Müşteri 30 gün içinde ödeme yapar.",
            "sayi_tekrari_farki", "dusuk"
        )
        self.assertFalse(s["basarili"])

    def test_31_araya_hukum_giren_ayni_cumle(self):
        self.uyarir(
            "Havale yapılırsa ücret alınır. "
            "İşlem ücreti 5 TL olarak alınır. "
            "EFT yapılırsa ücret alınır. "
            "İşlem ücreti 5 TL olarak alınır.",
            "Havale yapılırsa ücret alınır. "
            "İşlem ücreti 5 TL olarak alınır. "
            "EFT yapılırsa ücret alınır.",
            "sayi_tekrari_farki", "yuksek"
        )

    def test_32_tahminde_fazla_tekrar(self):
        self.uyarir(
            "Müşteri 15 gün içinde bildirir.",
            "Müşteri 15 gün içinde bildirir. 15 gün geçerse "
            "eski adres kullanılır.", "sayi_tekrari_farki"
        )


class YerDegistirmeTestleri(V24Temel):

    def test_33_yer_degistiren_sayilar(self):
        for kaynak, tahmin in (
            ("Cayma süresi 14 gün, ödeme süresi 30 gündür.",
             "Cayma süresi 30 gün, ödeme süresi 14 gündür."),
            ("Akdi faiz %5, gecikme faizi %10'dur.",
             "Akdi faiz %10, gecikme faizi %5'tir."),
            ("Tahsis ücreti 500 TL, sigorta ücreti 1500 TL'dir.",
             "Tahsis ücreti 1500 TL, sigorta ücreti 500 TL'dir.")
        ):
            with self.subTest(kaynak=kaynak):
                self.uyarir(kaynak, tahmin, "sayi_yer_degisikligi")

    def test_34_dogru_sira_degisikligi(self):
        self.gecer(
            "Cayma süresi 14 gündür. Ödeme süresi 30 gündür.",
            "Ödeme süresi 30 gündür. Cayma süresi 14 gündür."
        )


class GercekKayipTestleri(V24Temel):

    def test_35_sayisal_kayiplar(self):
        for kaynak, tahmin in (
            ("4.1. En az 3 ay ertelenir.", "En az bir süre ertelenir."),
            ("%30 (yüzde otuz) fazlası uygulanır.",
             "Fazlası uygulanır."),
            ("Ücret 250 TL'dir.", "Ücret alınır."),
            ("Vade 15.12.2026 tarihidir.", "Vade tarihi bellidir.")
        ):
            with self.subTest(kaynak=kaynak):
                self.uyarir(kaynak, tahmin, "sayi_kaybi")

    def test_36_uydurma_sayi(self):
        self.uyarir(
            "2.1. Banka bildirir.", "Banka 10 gün içinde bildirir.",
            "yeni_sayi"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
