"""V2.9 birim testleri. Cumleler elle yazildi; test.jsonl kullanilmaz."""
import json, sys, unittest
from pathlib import Path
from unittest.mock import patch

V29 = Path(__file__).resolve().parent.parent
for p in (V29.parent, V29):
    sys.path.insert(0, str(p))

import hibrit_v29 as h
import metrikler_v29 as m
from bozuk_uretim_v29 import art_arda_tekrar, bozukluklar
from kritik_v29 import birlestir, kural_cikar
from sade_sozluk_v29 import sade_kural
from taraf_kip_v29 import UYUMSUZ, kayitlari_cikar, taraf_coz, taraf_kip_kontrolu
from yeniden_uretim_v29 import aday_topla, adimlari_belirle


def ham(s, **k):
    return json.dumps({"sadelestirilmis_metin": s, "kritik_bilgiler": k}, ensure_ascii=False)


class Taraf(unittest.TestCase):
    def tur(self, k, t):
        return {u["tur"] for u in taraf_kip_kontrolu(k, t)["uyarilar"] if u["onem"] == "yuksek"}

    def test_ekler(self):
        for w, b in {"bankanın": ("banka", "ilgi"), "bankamızca": ("banka", "eden"),
                     "müşteriden": ("musteri", "ayrilma"), "tarafınıza": ("musteri", "yonelme"),
                     "kefile": ("kefil", "yonelme"), "bankacılık": None, "hesap": None}.items():
            self.assertEqual(taraf_coz(w), b, w)

    def test_ortuk_banka_korunur(self):
        self.assertEqual(self.tur("Kampanya koşullarını önceden bildirerek değiştirebiliriz.",
                                  "Banka kampanya koşullarını önceden bildirerek değiştirebilir."), set())

    def test_kisi_eki_degisimi(self):
        self.assertIn("taraf_degisti", self.tur("Kampanya koşullarını önceden bildirerek değiştirebiliriz.",
                                                "Kampanya koşullarını önceden bildirerek değiştirebilirsiniz."))

    def test_iyelik(self):
        k = "Tutar vadesiz hesabınıza aktarılır."
        self.assertEqual(self.tur(k, "Tutar müşterinin vadesiz hesabına aktarılır."), set())
        self.assertIn("iyelik_degisti", self.tur(k, "Tutar bankanın vadesiz hesabına aktarılır."))

    def test_iyelik_deki(self):
        self.assertIn("iyelik_degisti", self.tur("Kefilin şubelerimizdeki varlıkları rehinlidir.",
                                                 "Kefilin şubelerindeki varlıkları rehinlidir."))

    def test_yon(self):
        k = "Fazla ödenen ücret yedi gün içinde size iade edilir."
        self.assertIn("yon_degisti", self.tur(k, "Fazla ödenen ücret yedi gün içinde bankaya iade edilir."))
        self.assertEqual(self.tur(k, "Fazla ödenen ücret yedi gün içinde müşteriye iade edilir."), set())

    def test_yetki_zorunluluk(self):
        self.assertIn("kip_degisti", self.tur("Müşteri kartı şubeden teslim alabilir.",
                                              "Müşteri kartı şubeden teslim almalıdır."))

    def test_yan_cumlede_yetki(self):
        self.assertIn("taraf_degisti", self.tur(
            "Müşteri, Banka'nın ücretleri hesaptan tahsil etmeye yetkili olduğunu kabul eder.",
            "Müşteri ücretleri hesaptan tahsil etmeye yetkilidir."))

    def test_edilgen_banka_ozne_sayilmaz(self):
        r = kayitlari_cikar("Müşteri tarafından imzalanan belge kabul edilir.")["eylem"]
        self.assertFalse(any(x["taraf"] == "banka" for x in r))

    def test_bilinmeyen_taraf_basarili_sayilmaz(self):
        self.assertEqual(taraf_kip_kontrolu("Hesap açılır.", "Hesap açılır.")["durum"], "BELIRSIZ")

    def test_ayni_metin_uyumsuz_degil(self):
        for s in ("Banka sözleşmeyi feshedebilir. Müşteri borcu ödemekle yükümlüdür.",
                  "Kartınızı kullanabilirsiniz; hesabınızdan ücret tahsil edebiliriz."):
            self.assertNotEqual(taraf_kip_kontrolu(s, s)["durum"], UYUMSUZ)


class Bozuk(unittest.TestCase):
    K = "Banka hesap özetini her ay müşteriye gönderir."

    def test_dongu(self):
        self.assertIn("dongu", bozukluklar(self.K, "x " + "hesap özeti " * 40, True))
        self.assertEqual(art_arda_tekrar("a b a b a b c".split())[0], 3)

    def test_saglam(self):
        self.assertEqual(bozukluklar(self.K, ham("Banka hesap özetini her ay size gönderir.")), [])

    def test_kaynaktaki_tekrar_dongu_degil(self):
        k = "Tutar 10 10 10 olarak yazılır ve gönderilir."
        self.assertEqual(bozukluklar(k, ham(k)), [])

    def test_yabanci_ve_uzunluk(self):
        self.assertIn("yabanci_yazi", bozukluklar(self.K, ham("Banka hesap özetini 债务 müşteriye gönderir.")))
        self.assertIn("uzunluk_disi", bozukluklar(self.K, ham("Banka.")))

    def test_yinelenen_anahtar(self):
        self.assertIn("gecersiz_json", bozukluklar(self.K, '{"sadelestirilmis_metin":"a","sadelestirilmis_metin":"b","kritik_bilgiler":{}}'))

    def test_durdurucu(self):
        import torch
        from bozuk_uretim_v29 import tekrar_durdurucu
        d = tekrar_durdurucu(2)
        r = d(torch.tensor([[1, 1] + [5, 6] * 16, [1, 1] + list(range(100, 132))]), None)
        self.assertEqual(r.tolist(), [True, False])


class Sozluk(unittest.TestCase):
    def test_donusum(self):
        for a, b in {
            "Ödemek suretiyle kapatır.": "Ödeyerek kapatır.",
            "Kaydı esas almak suretiyle hesaplar.": "Kaydı esas alarak hesaplar.",
            "Talep etmek suretiyle alır.": "Talep ederek alır.",
            "Kullanılması suretiyle yapılır.": "Kullanılması yoluyla yapılır.",
            "Azami 3 ay geçerlidir.": "En fazla 3 ay geçerlidir.",
            "Azami dikkat gösterilir.": "Azami dikkat gösterilir.",
            "Azami limit aşılamaz.": "Azami limit aşılamaz.",
            "Kefilin muvafakati alınır.": "Kefilin onayı alınır.",
            "Muvafakat Belgesi Ücreti alınır.": "Muvafakat Belgesi Ücreti alınır.",
            "Tarihi müteakip gün başlar.": "Tarihi müteakip gün başlar.",
            "İşbu sözleşme geçerlidir.": "Bu sözleşme geçerlidir.",
        }.items():
            self.assertEqual(sade_kural(a)["metin"], b)


class Kritik(unittest.TestCase):
    K = "Banka, sözleşmeyi 30 gün önceden bildirerek feshedebilir. Müşteri borcu 5 gün içinde ödemekle yükümlüdür."

    def test_uydurma_sayi_atilir(self):
        r = birlestir(self.K, {"sure": ["Müşteri borcu 15 gün içinde öder"]})
        self.assertEqual(len(r["atilan"]), 1)
        self.assertNotIn("15", json.dumps(r["kritik_bilgiler"], ensure_ascii=False))

    def test_yanlis_taraf_atilir(self):
        r = birlestir(self.K, {"hak_yetki": ["Müşteri sözleşmeyi 30 gün önceden bildirerek feshedebilir"]})
        self.assertTrue(r["atilan"])

    def test_dogru_madde_korunur_bos_baslik_dolar(self):
        d = "Banka sözleşmeyi 30 gün önceden bildirerek feshedebilir"
        r = birlestir(self.K, {"hak_yetki": [d]})
        self.assertEqual(r["kritik_bilgiler"]["hak_yetki"], [d])
        self.assertIn("yukumluluk", r["kritik_bilgiler"])

    def test_kural_maddeleri_kaynaktan_aynen(self):
        for L in kural_cikar(self.K).values():
            for x in L:
                self.assertIn(x, self.K)

    def test_bos_model(self):
        self.assertTrue(birlestir(self.K, None)["kritik_bilgiler"])


class Metrik(unittest.TestCase):
    S = "Müşteri, işbu sözleşme kapsamında tahakkuk eden borcunu en geç 5 gün içerisinde Banka'ya ödemekle mükelleftir."
    R = "Müşteri bu sözleşmeden doğan borcunu en geç 5 gün içinde bankaya öder."

    def test_kbko_pozitif(self):
        for k, t in (("Süre 14 gündür.", "Süre on dört gündür."), ("Oran %15,00 olur.", "Oran yüzde 15 olur."),
                     ("Süre 30 (otuz) gündür.", "Süre 30 gündür."), ("Azami 3 ay.", "En fazla 3 ay."),
                     ("Yalnızca 2 kart.", "Sadece 2 kart.")):
            self.assertEqual(m.kbko(k, t)[0], 1.0, (k, t))

    def test_kbko_negatif(self):
        for k, t in (("Süre 5 gündür.", "Süre 15 gündür."), ("Süre 5 gündür.", "Süre 5 aydır."),
                     ("Oran %3 olur.", "Oran %30 olur."), ("En az 3 ay.", "En fazla 3 ay."),
                     ("Süre 5 iş günüdür.", "Süre 5 gündür."), ("Ücret 100 TL'dir.", "Ücret alınır.")):
            self.assertLess(m.kbko(k, t)[0], 1.0, (k, t))

    def test_kbko_oge_yoksa_olculmez(self):
        self.assertIsNone(m.kbko("Banka bildirir.", "Banka haber verir.")[0])
        self.assertEqual(m.toplu(["Banka bildirir."], ["x"], ["y"])["KBKO_olculen_kayit"], 0)

    def test_v1_alt_dizi_hatasi_belgelendi(self):
        self.assertEqual(m.kbko("Süre 5 gündür.", "Süre 15 gündür.")[0], 0.0)

    def test_sari_sinirlar_ve_sira(self):
        s = lambda t: m.sari_derlem([self.S], [t], [self.R])["SARI"]
        orta = "Müşteri bu sözleşme kapsamında tahakkuk eden borcunu en geç 5 gün içinde bankaya ödemekle mükelleftir."
        self.assertAlmostEqual(s(self.R), 100)
        self.assertGreater(s(orta), s(self.S))
        self.assertGreater(s(self.R), s(orta))
        self.assertLess(s("elma armut"), s(orta))

    def test_sari_anlamsiz_tek_kelime_sicratmaz(self):
        s = lambda t: m.sari_derlem([self.S], [t], [self.R])["SARI"]
        self.assertLess(s(self.S.replace("işbu", "elma")) - s(self.S), 15)

    def test_eksik_cikti_kapsami_dusurur(self):
        r = m.toplu([self.S] * 2, [self.R, None], [self.R] * 2)
        self.assertEqual(r["cikti_orani"], .5)
        self.assertLess(r["SARI"], 100)


class Hibrit(unittest.TestCase):
    K = "Banka, sözleşmeyi 30 gün önceden bildirerek feshedebilir."
    IYI = ham("Banka sözleşmeyi 30 gün önceden haber vererek feshedebilir.")
    KOTU = ham("Müşteri sözleşmeyi 30 gün önceden bildirerek feshedebilir.")

    def k(self, *a):
        return h.hibrit_karar(self.K, [{"yontem": f"A{i}", "ham": x} for i, x in enumerate(a)], nli_kullan=False)

    def test_model_adayi_korunur(self):
        r = self.k(self.IYI)
        self.assertEqual((r["yontem"], r["karar"]), ("A0", "INCELEME"))
        self.assertIsNotNone(r["inceleme_taslagi"])

    def test_iyi_aday_secilir(self):
        self.assertEqual(self.k(self.KOTU, self.IYI)["yontem"], "A1")

    def test_aday_yoksa_red_ve_taslak_yok(self):
        r = self.k(self.KOTU, "bozuk")
        self.assertEqual((r["karar"], r["yontem"], r["inceleme_taslagi"]), ("RED", "SOZLUK", None))
        self.assertIn("feshedebilir", r["yedek"]["metin"])

    def test_teknik_durum_insan_incelemesinden_ayri(self):
        r = self.k(self.IYI)
        self.assertIn(r["teknik_durum"], ("GECTI", "UYARILI"))
        self.assertTrue(r["insan_incelemesi"]["gerekli"])

    def test_otomatik_onay_kapali(self):
        for a in (self.IYI, self.KOTU, "x"):
            r = self.k(a)
            self.assertFalse(r["otomatik_onay"]); self.assertIsNone(r["cikti"])

    def test_hatali_kritik_metni_reddettirmez(self):
        r = self.k(ham("Banka sözleşmeyi 30 gün önceden haber vererek feshedebilir.", sure=["90 gün önceden"]))
        self.assertEqual(r["karar"], "INCELEME")
        self.assertTrue(r["kritik_izi"]["atilan"])

    def test_nli_atlandi_bildirilir(self):
        self.assertIn("denetlenemedi/anlamsal", self.k(self.IYI)["insan_incelemesi"]["nedenler"])

    def test_bos_kaynak(self):
        with self.assertRaises(ValueError):
            h.hibrit_karar(" ", self.IYI)


class YenidenUretim(unittest.TestCase):
    K, IYI, KOTU = Hibrit.K, Hibrit.IYI, Hibrit.KOTU

    def akis(self, *cikti):
        s, ad = iter(cikti), []

        def uret(k, a):
            ad.append(a)
            x = next(s)
            if isinstance(x, Exception):
                raise x
            return {"ham": x, "kesildi": x == "bozuk"}

        return aday_topla(self.K, uret, nli_kullan=False), ad

    def test_saglamda_yeniden_uretim_yok(self):
        self.assertEqual(len(self.akis(self.IYI)[0]), 1)

    def test_bozukta_ornekleme(self):
        a, ad = self.akis("bozuk", "bozuk", self.IYI)
        self.assertEqual([x["yontem"] for x in a], ["E3", "E3_ORNEK_1", "E3_ORNEK_2"])
        self.assertNotEqual(ad[1]["tohum"], ad[2]["tohum"])

    def test_anlam_hatasinda_ipucu_sonra_yedek(self):
        a, ad = self.akis(self.KOTU, self.KOTU, self.IYI)
        self.assertIn("taraf", ad[1]["ipucu"])
        self.assertEqual((a[-1]["yontem"], ad[-1]["adaptor"]), ("YEDEK", "e2"))

    def test_uretim_hatasi_akisi_kesmez(self):
        a, _ = self.akis(self.KOTU, RuntimeError("OOM"), self.IYI)
        self.assertIn("OOM", a[1]["hata"])
        self.assertEqual(a[-1]["yontem"], "YEDEK")


if __name__ == "__main__":
    unittest.main()
