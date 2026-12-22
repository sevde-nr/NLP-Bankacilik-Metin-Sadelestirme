import sys
import types
import unittest

from unittest import mock

from kategori_kontrolu import (
    kategori_ipuclari,
    kategori_kontrolu,
    kategori_uyumu
)


def kontrol(kaynak, kritik, **secenek):
    return kategori_kontrolu(
        kaynak,
        {"sadelestirilmis_metin": kaynak, "kritik_bilgiler": kritik},
        **secenek
    )


class KategoriTemel(unittest.TestCase):

    def karar(self, kaynak, kategori, bilgi, beklenen, neden=None):
        rapor = kontrol(kaynak, {kategori: [bilgi]})["bilgi_raporlari"][0]
        mesaj = f"{kategori}: {bilgi} -> {rapor}"
        self.assertEqual(rapor["karar"], beklenen, msg=mesaj)
        if neden:
            self.assertIn(neden, rapor["nedenler"], msg=mesaj)
        return rapor


class BaslikIpucuTestleri(unittest.TestCase):

    def test_01_ilgisiz_kelimeler_sure_degil(self):
        for metin in (
            "Müşteriye ayrıca bilgi iletilir.",
            "Ayrı bir form düzenlenir.",
            "Aynı kart kullanılır.",
            "Sözleşmeye aykırı davranış",
            "Güncel bilgi paylaşılır.",
            "Aydınlatma metni sunulur.",
            "Aynen devam eder.",
            "Vadesiz hesap açılır."
        ):
            with self.subTest(metin=metin):
                self.assertNotIn("sure", kategori_ipuclari(metin))

    def test_02_gercek_sure_ifadeleri(self):
        for metin in (
            "14 gün içinde", "iki ay önceden", "son ödeme tarihine kadar",
            "Kart teslim edilmeden önce", "Talep alındığında",
            "Derhal bildirilir", "İşlem anında", "3 yıl geçerlidir",
            "Borç kapanana kadar sürer",
            "Hesap özeti ücreti aylıktır"
        ):
            with self.subTest(metin=metin):
                self.assertIn("sure", kategori_ipuclari(metin))

    def test_03_isim_eylem_taninir(self):
        for metin in (
            "Kredinin kapatılması", "Ücretin iadesi",
            "Hesabın açılması", "Alacakların devredilmesi"
        ):
            with self.subTest(metin=metin):
                self.assertIn("islem", kategori_ipuclari(metin))
        self.assertNotIn("islem", kategori_ipuclari("Hesap kapatılır."))

    def test_04_bicim_uyumu(self):
        for kategori, bilgi, beklenen in (
            ("islem", "Borcun ödenmesi", True),
            ("islem", "Müşteri cayabilir", False),
            ("islem", "Hesap kapatılır", None),
            ("islem", "Borcun ödenmemesi", None),
            ("islem", "Müşterinin borcu ödemesi", None),
            ("kosul", "Borcun ödenmemesi", True),
            ("kosul", "Müşteri cayabilir", False),
            ("sonuc", "Hesap kapatılır", True),
            ("sonuc", "Hesabın kapatılması", None),
            ("sure", "Ücret alınır", False),
            ("tutar_oran", "30 gün içinde bildirilir", False),
            ("hak_yetki", "Müşteri borcu ödemelidir", False),
            ("yukumluluk", "Müşteri cayabilir", False),
            ("hak_yetki", "Banka ücret alamaz", False),
            ("kisitlama_yasak", "Müşteri cayabilir", False),
            ("kisitlama_yasak",
             "Banka yalnızca bu durumda başvurabilir", True),
            ("hak_yetki", "Cayma hakkının kullanılması", None),
            ("bilinmeyen", "14 gün", False)
        ):
            with self.subTest(kategori=kategori, bilgi=bilgi):
                self.assertIs(
                    kategori_uyumu(kategori, bilgi)["uyumlu"], beklenen
                )


class KanitTestleri(KategoriTemel):

    KAYNAK = (
        "Borcun ödenmemesi halinde banka sözleşmeyi feshedebilir. "
        "Kredi ücreti müşteriden tahsil edilecektir."
    )

    def test_05_islem_uyumlu(self):
        r = self.karar(
            self.KAYNAK, "islem",
            "Kredi ücretinin müşteriden tahsil edilmesi", "UYUMLU"
        )
        self.assertEqual(r["kanit"]["guc"], "guclu")
        self.assertIn("tahsil", r["kanit"]["cumleler"][0])

    def test_06_kosul_uyumlu(self):
        self.karar(self.KAYNAK, "kosul", "Borcun ödenmemesi", "UYUMLU")
        self.karar(
            self.KAYNAK, "kosul", "Borcun ödenmemesi halinde", "UYUMLU"
        )

    def test_07_kosul_ve_islem_rolu_karismaz(self):
        self.karar(
            self.KAYNAK, "kosul",
            "Kredi ücretinin müşteriden tahsil edilmesi",
            "BELIRSIZ", "kaynakta_kosul_rolu_yok"
        )
        self.karar(self.KAYNAK, "islem", "Borcun ödenmemesi", "BELIRSIZ")
        self.karar(
            "Kartın iptal edilmesi halinde ücret alınır.", "islem",
            "Kartın iptal edilmesi", "BELIRSIZ",
            "yalnizca_kosul_olarak_geciyor"
        )

    def test_08_kosul_bicimleri(self):
        for kaynak in (
            "Kart kapatılırsa puanlar silinir.",
            "Kart kapatıldığında puanlar silinir.",
            "Kartın kapatılması durumunda puanlar silinir.",
            "Kart kapatıldığı takdirde puanlar silinir.",
            "Kartın çalınması, kaybolması veya kapatılması hallerinde "
            "puanlar silinir."
        ):
            with self.subTest(kaynak=kaynak):
                self.karar(kaynak, "kosul", "Kartın kapatılması", "UYUMLU")

    def test_09_sonuc(self):
        kaynak = "Süre dolduğunda hesap otomatik olarak kapatılacaktır."
        self.karar(
            kaynak, "sonuc", "Hesap otomatik olarak kapatılır", "UYUMLU"
        )
        self.karar(
            kaynak, "sonuc", "Hesap otomatik olarak kapatılmaz",
            "BELIRSIZ", "olumluluk_farki"
        )

    def test_10_yabanci_bilgi(self):
        for kategori, bilgi in (
            ("islem", "Sigorta poliçesinin yenilenmesi"),
            ("kosul", "Taşınmazın tapuya kaydedilmesi"),
            ("sonuc", "Poliçe kendiliğinden sona erer")
        ):
            with self.subTest(bilgi=bilgi):
                self.karar(
                    self.KAYNAK, kategori, bilgi, "BELIRSIZ",
                    "kaynakta_kanit_yok"
                )

    def test_11_degisen_eylem(self):
        self.karar(
            self.KAYNAK, "islem",
            "Kredi ücretinin müşteriden silinmesi", "BELIRSIZ",
            "eylem_kaynakta_bulunamadi"
        )

    def test_12_olumsuzluk(self):
        self.karar(
            self.KAYNAK, "kosul", "Borcun ödenmesi", "BELIRSIZ",
            "olumluluk_farki"
        )
        self.karar(
            "Müşteriden ücret alınmayacaktır.", "kisitlama_yasak",
            "Müşteriden ücret alınmaz", "UYUMLU"
        )

    def test_13_ayni_eylemin_yakin_gecisi(self):
        kaynak = (
            "Kartın iptal edilmesi halinde taksit işlemleri "
            "iptal edilmeyecektir."
        )
        self.karar(
            kaynak, "sonuc", "Taksit işlemleri iptal edilmez", "UYUMLU"
        )


class SayiTestleri(KategoriTemel):

    KAYNAK = (
        "Müşteri 14 (on dört) gün içinde cayabilir. "
        "Gecikmede %5 faiz uygulanır."
    )

    def test_14_esdeger_sayi(self):
        for bilgi in (
            "Müşteri 14 gün içinde cayabilir",
            "Müşteri on dört gün içinde cayabilir"
        ):
            with self.subTest(bilgi=bilgi):
                self.karar(self.KAYNAK, "sure", bilgi, "UYUMLU")

    def test_15_yanlis_sure_ve_birim(self):
        for bilgi in (
            "Müşteri 30 gün içinde cayabilir",
            "Müşteri 14 ay içinde cayabilir",
            "Müşteri 14 iş günü içinde cayabilir"
        ):
            with self.subTest(bilgi=bilgi):
                self.karar(
                    self.KAYNAK, "sure", bilgi, "HATALI",
                    "kaynakta_olmayan_sayi"
                )

    def test_16_yanlis_oran(self):
        self.karar(
            self.KAYNAK, "tutar_oran", "Gecikmede %10 faiz uygulanır",
            "HATALI", "kaynakta_olmayan_sayi"
        )
        self.karar(
            self.KAYNAK, "tutar_oran", "Gecikmede %5 faiz uygulanır",
            "UYUMLU"
        )

    def test_17_ay_adi(self):
        kaynak = "Ödeme 21 Aralık 2026 tarihinde yapılır."
        self.karar(
            kaynak, "sure", "Ödeme 21.12.2026 tarihinde yapılır", "UYUMLU"
        )
        self.karar(
            kaynak, "sure", "Ödeme 21 Ocak 2026 tarihinde yapılır",
            "HATALI"
        )

    def test_18_yaziyla_eklenen_kucuk_sayi(self):
        self.karar(
            "Getirilerden yüksek olan uygulanır.", "sonuc",
            "İki getiriden yüksek olan uygulanır", "BELIRSIZ",
            "yaziyla_eklenen_sayi"
        )
        self.karar(
            "8.300 TL ve altında olması halinde 5 TL ücret alınır.",
            "tutar_oran", "8.300 TL ve altı için 5 TL ücret alınır",
            "UYUMLU"
        )

    def test_33_gercek_alti_sayisi_eklenmesi(self):
        self.karar(
            "Getirilerden yüksek olan uygulanır.",
            "sonuc",
            "Altı getiriden yüksek olan uygulanır",
            "BELIRSIZ", "yaziyla_eklenen_sayi"
        )


class YanlisKategoriTestleri(KategoriTemel):

    def test_19_kesin_celiskiler(self):
        kaynak = (
            "Müşteri sözleşmeden cayabilir. Müşteri borcunu "
            "ödemelidir. Banka ücret alamaz. Bildirim 30 gün içinde "
            "yapılır. Havale ücreti 5 TL olarak alınır."
        )
        for kategori, bilgi in (
            ("yukumluluk", "Müşteri sözleşmeden cayabilir"),
            ("kisitlama_yasak", "Müşteri sözleşmeden cayabilir"),
            ("islem", "Müşteri sözleşmeden cayabilir"),
            ("kosul", "Müşteri sözleşmeden cayabilir"),
            ("hak_yetki", "Müşteri borcunu ödemelidir"),
            ("islem", "Müşteri borcunu ödemelidir"),
            ("hak_yetki", "Banka ücret alamaz"),
            ("yukumluluk", "Banka ücret alamaz"),
            ("tutar_oran", "Bildirim 30 gün içinde yapılır"),
            ("sure", "Havale ücreti 5 TL olarak alınır")
        ):
            with self.subTest(kategori=kategori, bilgi=bilgi):
                self.karar(
                    kaynak, kategori, bilgi, "HATALI", "kategori_suphesi"
                )

    def test_20_dogru_basliklar(self):
        kaynak = (
            "Müşteri sözleşmeden cayabilir. Müşteri borcunu "
            "ödemelidir. Banka ücret alamaz."
        )
        for kategori, bilgi in (
            ("hak_yetki", "Müşteri sözleşmeden cayabilir"),
            ("yukumluluk", "Müşteri borcunu ödemelidir"),
            ("kisitlama_yasak", "Banka ücret alamaz")
        ):
            with self.subTest(kategori=kategori):
                self.karar(kaynak, kategori, bilgi, "UYUMLU")

    def test_21_hakkin_kaynakta_dayanagi(self):
        self.karar(
            "Banka borcu muaccel kılacaktır.", "hak_yetki",
            "Banka borcu muaccel kılabilir", "BELIRSIZ"
        )

    def test_22_gelecek_zamanli_hak(self):
        self.karar(
            "Müşteri hesabı kapatabilecektir.", "hak_yetki",
            "Müşteri hesabı kapatabilir", "UYUMLU"
        )

    def test_23_taraf_farki(self):
        self.karar(
            "Banka, hesabı tek taraflı kapatabilir.", "hak_yetki",
            "Müşteri hesabı tek taraflı kapatabilir", "BELIRSIZ",
            "taraf_farkli_olabilir"
        )
        self.karar(
            "Sözleşmeyi istediğiniz zaman feshedebilirsiniz.",
            "hak_yetki", "Banka sözleşmeyi istediği zaman feshedebilir",
            "BELIRSIZ", "taraf_farkli_olabilir"
        )


class KayitKarariTestleri(KategoriTemel):

    def test_24_uc_durum(self):
        kaynak = "Müşteri 14 gün içinde cayabilir."
        for kritik, beklenen in (
            ({"sure": ["14 gün"], "hak_yetki": ["Müşteri cayabilir"]},
             "UYUMLU"),
            ({"sure": ["14 gün"], "hak_yetki": ["Müşteri fesih yapabilir"]},
             "BELIRSIZ"),
            ({"sure": ["30 gün"], "hak_yetki": ["Müşteri cayabilir"]},
             "HATALI")
        ):
            with self.subTest(kritik=kritik):
                s = kontrol(kaynak, kritik)
                self.assertEqual(s["karar"], beklenen, msg=str(s))
                self.assertEqual(s["basarili"], beklenen == "UYUMLU")
                self.assertEqual(
                    s["insan_kontrolu_gerekli"], beklenen != "UYUMLU"
                )
                self.assertEqual(
                    sum(s["karar_sayilari"].values()), s["toplam_bilgi"]
                )

    def test_25_bos_kritik_bilgi_belirsiz(self):
        self.assertEqual(
            kontrol("Müşteri cayabilir.", {})["karar"], "BELIRSIZ"
        )

    def test_26_gecersiz_json_hatali(self):
        self.assertEqual(
            kategori_kontrolu("Müşteri cayabilir.", "bozuk")["karar"],
            "HATALI"
        )

    def test_27_eksik_sayi(self):
        s = kontrol(
            "Müşteri 14 gün içinde cayabilir. Bildirim 30 gün içinde "
            "yapılır.",
            {"sure": ["Müşteri 14 gün içinde cayabilir"],
             "hak_yetki": ["Müşteri cayabilir"]}
        )
        self.assertIn(
            "30 gün", [x["bilgi"] for x in s["eksik_bilgi_supheleri"]]
        )
        self.assertNotEqual(s["karar"], "UYUMLU")

    def test_28_eksik_kategori(self):
        s = kontrol(
            "Müşteri borcunu ödemelidir. Banka ücret alamaz.",
            {"yukumluluk": ["Müşteri borcunu ödemelidir"]}
        )
        self.assertIn("kisitlama_yasak", s["eksik_kategori_supheleri"])

    def test_29_ilgisiz_kelime_eksik_sure_uretmez(self):
        s = kontrol(
            "Müşteri ayrıca aynı kartı kullanabilir.",
            {"hak_yetki": ["Müşteri aynı kartı kullanabilir"]}
        )
        self.assertNotIn("sure", s["eksik_kategori_supheleri"])
        self.assertEqual(s["karar"], "UYUMLU", msg=str(s))


class EsdegerIfadeTestleri(KategoriTemel):

    def test_30_yazim_ve_es_anlam(self):
        for kaynak, kategori, bilgi in (
            ("Ücret müşteriden tahsil edilecektir.", "islem",
             "ÜCRETİN MÜŞTERİDEN TAHSİL EDİLMESİ"),
            ("Ücret müşteriden tahsil edilecektir.", "islem",
             "Ücretin müşteriden alınması."),
            ("Sözleşmeyi feshetmeniz halinde hesap kapanır.", "kosul",
             "Sözleşmenin sona erdirilmesi"),
            ("Değişiklik tarafınıza ihbar edilecektir.", "islem",
             "Değişikliğin müşteriye bildirilmesi"),
            ("Borcunuzu ödemeniz gerekmektedir.", "yukumluluk",
             "Müşteri borcunu ödemek zorundadır")
        ):
            with self.subTest(bilgi=bilgi):
                self.karar(kaynak, kategori, bilgi, "UYUMLU")


class NliBaglantisiTestleri(unittest.TestCase):

    def calistir(self, skorlar):
        sahte = types.ModuleType("anlamsal_kontrol")
        sahte.nli_tahmin = lambda kaynak, bilgi: {
            "durum": "tamamlandi", "skorlar": skorlar
        }
        with mock.patch.dict(sys.modules, {"anlamsal_kontrol": sahte}):
            return kontrol(
                "Müşteri cayabilir.",
                {"hak_yetki": ["Müşteri cayabilir"]}, nli_kullan=True
            )

    def test_31_nli_suphesi_belirsiz_yapar(self):
        s = self.calistir(
            {"entailment": 0.1, "neutral": 0.8, "contradiction": 0.1}
        )
        self.assertEqual(s["bilgi_raporlari"][0]["karar"], "BELIRSIZ")
        self.assertEqual(s["uyumlu_bilgi"], 0)
        self.assertFalse(s["basarili"])

    def test_32_nli_destegi(self):
        s = self.calistir(
            {"entailment": 0.95, "neutral": 0.04, "contradiction": 0.01}
        )
        self.assertEqual(s["karar"], "UYUMLU")
        self.assertTrue(s["basarili"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
