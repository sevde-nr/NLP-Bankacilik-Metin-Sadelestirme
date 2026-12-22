import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from taraf_normalize_v210 import guvenlik, normalize
from kol_a_kor import karar
from motor_v210 import sadelestir


class Normalize(unittest.TestCase):
    def es(self, a, b): self.assertEqual(normalize(a)["metin"], b)

    def test_eylem_ve_ozne(self):
        self.es("Ücreti hesabınızdan tahsil edebiliriz.", "Banka ücreti hesabınızdan tahsil edebilir.")
        self.es("Oranları değiştirmeyiz.", "Banka oranları değiştirmez.")
        self.es("Değişikliği size bildireceğiz.", "Banka değişikliği size bildirecektir.")

    def test_kosul_sonrasi_ozne(self):
        self.es("Borcunuzu ödemezseniz, kartınızı kapatabiliriz.", "Borcunuzu ödemezseniz, banka kartınızı kapatabilir.")
        self.es("Kartı kullanmanız halinde ücret alabiliriz.", "Kartı kullanmanız halinde banka ücret alabilir.")

    def test_ekler(self):
        self.es("Bankamıza bildiriniz.", "Bankaya bildiriniz.")
        self.es("Bankamız'ın sitesini ziyaret ediniz.", "Bankanın sitesini ziyaret ediniz.")
        self.es("Tarafımızca belirlenen kur esas alınır.", "Banka tarafından belirlenen kur esas alınır.")
        self.es("Biz'im ile mutabık kalmanız gerekir.", "Banka ile mutabık kalmanız gerekir.")
        self.es("Şubelerimizden alabilirsiniz.", "Bankanın şubelerinden alabilirsiniz.")
        self.es("Üçüncü kişilere yaptığımız ödemeler iade edilmez.", "Üçüncü kişilere bankanın yaptığı ödemeler iade edilmez.")

    def test_dokunulmayan(self):
        for x, n in (("Hesabınızdan para çekebilirsiniz.", "biz_anlatimi_yok"), ("Müşteri borcu öder.", "biz_anlatimi_yok"),
                     ("Bankanızın bana verdiği krediyi kabul ediyorum, borçlarımızı ödeyeceğiz.", "musteri_beyani"), ("Birlikte belirlediğimiz faizi uygulayabiliriz.", "ortak_biz")):
            r = normalize(x); self.assertEqual((r["metin"], r["neden"]), (x, n))

    def test_belirsizde_orijinale_doner(self):
        x = "Nezdimizdeki hesaplar bankamızın kabulündedir; vesaitimiz saklıdır."
        r = normalize(x)
        self.assertEqual((r["durum"], r["metin"]), ("GERI_DONDU", x))

    def test_guvenlik_denetimi(self):
        k = "Banka 5 gün içinde ücreti hesabınızdan tahsil edebilir."
        self.assertEqual(guvenlik(k, k), [])
        for kotu in (k.replace("5", "15"), k.replace("edebilir", "eder"), k.replace("hesabınızdan", "hesabından"), k.replace("tahsil edebilir", "tahsil edebilirsiniz")):
            self.assertTrue(guvenlik(k, kotu), kotu)

    def test_iki_kez_uygulama_degistirmez(self):
        a = normalize("Borcunuzu ödemezseniz, kartınızı kapatabiliriz.")["metin"]
        self.assertEqual(normalize(a)["metin"], a)


class Motor(unittest.TestCase):
    K = "Sözleşmeyi 30 gün önceden bildirerek feshedebiliriz."
    IYI = "Banka sözleşmeyi 30 gün önceden haber vererek feshedebilir."
    KOTU = "Sözleşmeyi 30 gün önceden bildirerek feshedebilirsiniz."

    def kos(self, *metin, **k):
        gor, it = [], iter(metin)

        def uret(girdi, adim):
            gor.append((girdi, adim["ad"], adim["adaptor"])); x = next(it)
            return {"ham": json.dumps({"sadelestirilmis_metin": x, "kritik_bilgiler": {}}, ensure_ascii=False) if x else "bozuk", "kesildi": not x}

        return sadelestir(self.K, uret, nli_kullan=False, **k), gor

    def test_normalize_yalniz_model_girdisi(self):
        r, g = self.kos(self.IYI, normalizasyon=True)
        self.assertEqual(g[0][0], "Banka sözleşmeyi 30 gün önceden bildirerek feshedebilir.")
        self.assertEqual(r["kaynak_metin"], self.K)
        self.assertIn(self.K, sum(r["inceleme_taslagi"]["kritik_bilgiler"].values(), []))

    def test_k0_girdisi_aynen(self):
        r, g = self.kos(self.IYI, normalizasyon=False)
        self.assertEqual((g[0][0], r["normalizasyon"]["durum"]), (self.K, "KAPALI"))

    def test_yedek_varsayilan_kapali(self):
        r, g = self.kos(self.KOTU, self.KOTU, normalizasyon=True)
        self.assertEqual([x[1] for x in g], ["E3", "E3_IPUCU"])
        self.assertEqual((r["karar"], r["inceleme_taslagi"]), ("RED", None))

    def test_yedek_acilabilir(self):
        _, g = self.kos(self.KOTU, self.KOTU, self.IYI, normalizasyon=True, yedek=True)
        self.assertEqual(g[-1][1:], ("YEDEK", "e2"))

    def test_bozuk_uretimde_ornekleme(self):
        r, g = self.kos(None, None, self.IYI, normalizasyon=True)
        self.assertEqual(r["yontem"], "E3_ORNEK_2"); self.assertFalse(r["otomatik_onay"])

    def test_bos_kaynak(self):
        with self.assertRaises(ValueError): sadelestir(" ", None, True)


class Karar(unittest.TestCase):
    def test_kural(self):
        k = dict(enumerate([0, 0, 0, None, 2, 2]))
        s = lambda *a: karar(k, dict(enumerate(a)))["secim"]
        self.assertEqual(s(2, 1, 2, None, 2, 2), "A")
        self.assertEqual(s(2, 2, 0, None, 2, 2), "K0")       # yalniz 2 duzelen
        self.assertEqual(s(2, 2, 2, 2, 0, 0), "K0")          # 2 bozulan
        self.assertEqual(s(2, 2, 2, None, None, 2), "K0")    # ciktisiz artti


if __name__ == "__main__":
    unittest.main()
