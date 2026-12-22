"""Nihai motor, metrik ve uygulama testleri. GPU ve model yuklemesi gerekmez."""
import ast, json, sys, unittest
from pathlib import Path
from unittest import mock
B = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(B))
import nihai_motor as n
import uygulama_cekirdek as c

try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

KAYNAK = "Sözleşmeyi 30 gün önceden bildirerek feshedebiliriz."
IYI = "Banka sözleşmeyi 30 gün önceden haber vererek feshedebilir."
KOTU = "Sözleşmeyi 30 gün önceden bildirerek feshedebilirsiniz."
oku = lambda p: json.loads((B / p).read_text(encoding="utf-8"))


def uretici(*metin):
    gor, it = [], iter(metin)

    def uret(girdi, adim):
        n._yalniz_e3(adim["adaptor"]); gor.append((girdi, adim["ad"])); x = next(it)
        return {"ham": json.dumps({"sadelestirilmis_metin": x, "kritik_bilgiler": {}}, ensure_ascii=False) if x else "bozuk", "kesildi": not x}

    return uret, gor


class Motor(unittest.TestCase):
    def test_ayar_sabit(self):
        self.assertEqual(dict(n.AYAR), {"normalizasyon": False, "yedek": False})
        with self.assertRaises(TypeError): n.AYAR["yedek"] = True

    def test_ayar_kol_a_kararina_uyar(self):
        k = oku("yapay_zeka_degerlendirme/kol_a/karar.json")
        self.assertEqual(k["secim"] == "A", n.AYAR["normalizasyon"])

    def test_kaynak_aynen_modele_gider(self):
        u, g = uretici(IYI); r = n.sadelestir(KAYNAK, u, nli_kullan=False)
        self.assertEqual(g, [(KAYNAK, "E3")]); self.assertEqual(r["karar"], "INCELEME"); self.assertFalse(r["otomatik_onay"])

    def test_basarisizlikta_e2_cagrilmaz(self):
        u, g = uretici(KOTU, KOTU); r = n.sadelestir(KAYNAK, u, nli_kullan=False)
        self.assertEqual([x[1] for x in g], ["E3", "E3_IPUCU"]); self.assertIsNone(r["inceleme_taslagi"])

    def test_yalniz_e3(self):
        with self.assertRaises(ValueError): n._yalniz_e3("e2")

    def test_sayi_hatasi_sunulmaz(self):
        u, _ = uretici(*[IYI.replace("30", "60")] * 4); r = n.sadelestir(KAYNAK, u, nli_kullan=False)
        self.assertEqual((r["karar"], r["inceleme_taslagi"]), ("RED", None))


class Cekirdek(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.K = c.ornekler()

    def setUp(self):
        if not self.K and self._testMethodName in ("test_50_kayit_gosterilebilir", "test_indirilen_metin"): self.skipTest("kisitli veri yok")

    def test_50_kayit_gosterilebilir(self):
        self.assertEqual(len(self.K), 50)
        for i, k in self.K.items():
            with self.subTest(i):
                s = k["sonuc"]; g = c.gorunum(s); self.assertFalse(s["otomatik_onay"])
                self.assertEqual(g["metin"] is None, s["teknik_durum"] == "KALDI"); self.assertIn(k["kategori"], c.KATEGORI)
                self.assertEqual(bool(g["noktalar"]), s["teknik_durum"] == "UYARILI")
                kodlar = [x for r in s["aday_raporlari"] for x in r["red_nedenleri"] + r["uyarilar"]] + s["insan_incelemesi"]["nedenler"]
                self.assertEqual([x for x in kodlar if x not in c.NEDEN], [])

    def test_risk_basarili_gosterilmez(self):
        self.assertEqual(c.DURUM["GECTI"], ("success", "Metin sadeleştirme tamamlandı."))
        self.assertEqual(c.DURUM["UYARILI"], ("warning", "Metinde kontrol edilmesi gereken noktalar bulundu."))
        self.assertEqual(c.DURUM["KALDI"][0], "error")

    def test_istatistikler_teknik_belgede_korunur(self):
        d = oku("nihai/metrikler.json")["yapay_zeka_val"]; z = d["sistemler"]["V2.9"]; g = d["teknik_durum_agir_hata"]["GECTI"]
        self.assertEqual((50 - z["cikti_yok"], z["agir_anlam_hatasi"], g["n"], g["agir_hata"]), (44, 27, 29, 20))
        t = (B / "TESLIM.md").read_text(encoding="utf-8")
        for x in ("44 taslağın 27", "29 metnin 20"): self.assertIn(x, t)

    def test_indirilen_metin(self):
        k = next(k for k in self.K.values() if k["sonuc"]["teknik_durum"] == "UYARILI"); g = c.gorunum(k["sonuc"])
        t = c.indirilecek(k["sonuc"]["kaynak_metin"], g, k["kategori"])
        for x in (k["sonuc"]["kaynak_metin"], g["metin"], g["noktalar"][0], c.BILGI): self.assertIn(x, t)

    def test_girdi_siniri(self):
        self.assertTrue(c.girdi_hatasi("  kısa ")); self.assertTrue(c.girdi_hatasi("a" * (c.EN_COK + 1))); self.assertIsNone(c.girdi_hatasi(KAYNAK))


class Tasarim(unittest.TestCase):
    def test_her_kategorinin_ikonu_var_ve_dis_kaynak_yok(self):
        k = (B / "uygulama.py").read_text(encoding="utf-8")
        ikon = next(ast.literal_eval(d.value) for d in ast.parse(k).body if isinstance(d, ast.Assign) and d.targets[0].id == "IKON")
        self.assertLessEqual(set(c.BASLIK), set(ikon)); k = k.replace("http://www.w3.org/2000/svg", "")
        for x in ("http://", "https://", "@import"): self.assertNotIn(x, k)


@unittest.skipIf(AppTest is None, "streamlit yok")
class Uygulama(unittest.TestCase):
    def ac(self):
        import streamlit as st
        st.cache_resource.clear(); a = AppTest.from_file(str(B / "uygulama.py"), default_timeout=120).run(); self.assertFalse(a.exception); return a

    def ekran(self, a):
        return "\n".join(str(x.value) for t in ("title", "subheader", "markdown", "caption", "text", "success", "warning", "error", "info") for x in getattr(a, t))

    @unittest.skipUnless(c.ornekler(), "kisitli veri yok")
    def test_hazir_ornekler(self):
        a = self.ac(); self.assertIn("Hazır örnek metinler", [t.label for t in a.tabs])
        for d in ("GECTI", "UYARILI", "KALDI"):
            i = next(i for i, k in c.ornekler().items() if k["sonuc"]["teknik_durum"] == d)
            a.selectbox(key="kayit").set_value(i).run(); self.assertFalse(a.exception); e = self.ekran(a)
            self.assertIn(c.DURUM[d][1], [x.value for x in getattr(a, c.DURUM[d][0])]); self.assertIn(c.BILGI, [x.value for x in a.caption])
            self.assertEqual("Sadeleştirilmiş metin" in [x.value for x in a.subheader], d != "KALDI")
            for x in ("İnsan incelemesi", "ağır anlam", "Geliştirme (val)", "Ekran kartı", "test sonucu", "Sade taslak", "NLI", "Deneme sayısı"): self.assertNotIn(x, e)

    def test_kurumsal_ust_bolum(self):
        h = "".join(x.proto.body for x in self.ac().get("html"))
        for x in ('class="serit"', "Bankacılık Metni Sadeleştirme", "Metin analizi", "Sadeleştirme", "Kritik bilgi çıkarımı", "@media (max-width:760px)"): self.assertIn(x, h)

    @unittest.skipUnless(c.ornekler(), "kisitli veri yok")
    def test_ornek_adlari_ayirt_edilir(self):
        a = self.ac(); o = a.selectbox(key="kayit").options; self.assertEqual((len(o), len(set(o))), (50, 50))

    def test_yeni_metin(self):
        u, _ = uretici(IYI); asil = n.sadelestir
        with mock.patch.object(n, "yukle", lambda: u), mock.patch.object(n, "sadelestir", lambda k, f: asil(k, f, nli_kullan=False)):
            a = self.ac(); a.text_area(key="metin").input(KAYNAK).run(); a.button(key="calistir").click().run()
        self.assertFalse(a.exception); self.assertIn(IYI, [x.value for x in a.text]); self.assertIn(KAYNAK, [x.value for x in a.text])

    def test_kisa_metin_modeli_cagirmaz(self):
        with mock.patch.object(n, "yukle", side_effect=AssertionError("model yuklendi")):
            a = self.ac(); a.text_area(key="metin").input("kısa").run(); a.button(key="calistir").click().run()
        self.assertIn("En az", a.error[0].value)

    def test_model_hatasi_eski_sonucu_gostermez(self):
        with mock.patch.object(n, "yukle", side_effect=RuntimeError("bellek")):
            a = self.ac(); a.text_area(key="metin").input(KAYNAK).run(); a.button(key="calistir").click().run()
        self.assertFalse(a.exception); self.assertEqual(a.error[0].value, "Metin işlenemedi. Lütfen yeniden deneyin."); self.assertEqual(len(a.text), 0)


if __name__ == "__main__":
    unittest.main()
