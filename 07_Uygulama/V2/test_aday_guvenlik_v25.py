"""Aday secici guvenlik duzeltmeleri (V2.5). NLI modeli yuklenmez."""

import json
import unittest
from unittest.mock import patch

import aday_secici_v2 as m
import anlamsal_kontrol as ak


KAYNAK = "Banka 14 gün içinde bildirim yapabilir."
GECERLI = json.dumps({
    "sadelestirilmis_metin": KAYNAK,
    "kritik_bilgiler": {"sure": ["14 gün içinde"]}
}, ensure_ascii=False)


def degerlendir(ham):
    return m.aday_degerlendir(KAYNAK, ham, nli_kullan=False)


class TestBicim(unittest.TestCase):

    def test_yinelenen_ust_anahtar_red(self):
        ham = GECERLI[:-1] + ', "sadelestirilmis_metin": "Banka bildirir."}'
        r = degerlendir(ham)
        self.assertEqual(r["karar"], m.RED)
        self.assertIn("bicim/yinelenen_anahtar", r["red_nedenleri"])

    def test_yinelenen_baslik_red(self):
        ham = GECERLI.replace('"sure"', '"sure": ["20 gün"], "sure"')
        r = degerlendir(ham)
        self.assertEqual(
            r["kontroller"]["bicim"]["yinelenen_anahtarlar"], ["sure"]
        )
        self.assertEqual(r["karar"], m.RED)

    def test_json_disi_metin_uyarisi(self):
        r = degerlendir("Açıklama: " + GECERLI)
        self.assertIn("bicim/json_disi_metin", r["uyarilar"])
        self.assertNotEqual(r["karar"], m.ONAY)

    def test_kod_blogu_json_disi_metin_sayilmaz(self):
        r = degerlendir("```json\n" + GECERLI + "\n```")
        self.assertFalse(any(
            x.startswith("bicim/") for x in r["uyarilar"]
        ))

    def test_beklenmeyen_anahtar_uyarisi(self):
        r = degerlendir(GECERLI[:-1] + ', "yorum": "x"}')
        self.assertIn("bicim/beklenmeyen_anahtar", r["uyarilar"])

    def test_gecerli_cikti_bicim_uyarisi_almaz(self):
        r = degerlendir(GECERLI)
        self.assertFalse(any(
            x.startswith("bicim/")
            for x in r["uyarilar"] + r["red_nedenleri"]
        ))


def rapor(karar, uyarilar=(), teknik=False, hukuki=1.0):
    return {
        "karar": karar, "sadelestirilmis_metin": "x",
        "uyarilar": list(uyarilar), "red_nedenleri": [],
        "kontroller": {"teknik_hata": {}} if teknik else {},
        "kalite": {"hukuki_koruma": hukuki}
    }


class TestSecim(unittest.TestCase):

    def sec(self, *raporlar, **kw):
        with patch.object(
            m, "aday_degerlendir", side_effect=list(raporlar)
        ) as d:
            hamlar = kw.pop("hamlar", [str(i) for i in range(len(raporlar))])
            return m.aday_sec(KAYNAK, hamlar, **kw), d

    def test_teknik_hatali_aday_taslak_olmaz(self):
        r, _ = self.sec(rapor(m.INCELEME, teknik=True))
        self.assertEqual(r["karar"], m.INCELEME)
        self.assertIsNone(r["inceleme_taslagi"])
        self.assertTrue(r["insan_kontrolu_gerekli"])
        self.assertEqual(r["teknik_hata_sayisi"], 1)

    def test_teknik_hata_red_kararini_yumusatmaz(self):
        r, _ = self.sec(rapor(m.RED, teknik=True))
        self.assertEqual(r["karar"], m.RED)

    def test_ayni_sorunun_genel_uyarisi_siralamayi_etkilemez(self):
        self.assertEqual(
            m.uyari_ozeti(["hukuki/eksik", "hukuki/inceleme"]), (1, 1)
        )
        self.assertEqual(m.uyari_ozeti(["hukuki/inceleme"]), (1, 1))
        self.assertEqual(
            m.uyari_ozeti(["hukuki/eksik", "kategori/belirsiz"]), (2, 2)
        )
        self.assertEqual(m.uyari_ozeti([]), (0, 0))

    def test_nli_celiskili_bilgi_iceren_aday_geride_kalir(self):
        r, _ = self.sec(
            rapor(m.INCELEME, ["kategori/nli_celiski"]),
            rapor(m.INCELEME, ["hukuki/eksik", "kategori/belirsiz"], hukuki=.5)
        )
        self.assertEqual(r["inceleme_taslagi"]["aday_id"], 2)

    def test_bilgi_celiskisi_esigi(self):
        k = {"nli_supheleri": [
            {"bilgi": "a", "skorlar": {"contradiction": 0.95}},
            {"bilgi": "b", "skorlar": {"contradiction": 0.10}},
            {"bilgi": "c", "neden": "uzun_metin"}
        ]}
        self.assertEqual(
            [s["bilgi"] for s in m.bilgi_celiskileri(k)], ["a"]
        )

    def test_onbellek_ayni_adayi_tekrar_dogrulamaz(self):
        r, d = self.sec(
            rapor(m.INCELEME), hamlar=["a", "a"], onbellek={}
        )
        self.assertEqual(d.call_count, 1)
        self.assertEqual(
            [x["aday_id"] for x in r["aday_raporlari"]], [1, 2]
        )

    def test_teknik_hata_onbellege_alinmaz(self):
        _, d = self.sec(
            rapor(m.INCELEME, teknik=True), rapor(m.INCELEME),
            hamlar=["a", "a"], onbellek={}
        )
        self.assertEqual(d.call_count, 2)


class TestNliOnbellek(unittest.TestCase):

    def test_yukleme_hatasi_onbellege_alinmaz(self):
        ak._nli_hesapla.cache_clear()
        self.addCleanup(ak._nli_hesapla.cache_clear)

        with patch.object(
            ak, "modeli_yukle", side_effect=RuntimeError("model")
        ) as y:
            for _ in range(2):
                with self.assertRaises(RuntimeError):
                    ak.nli_tahmin("a", "b")
            self.assertEqual(y.call_count, 2)

    def test_donen_sozluk_onbellegi_bozamaz(self):
        sabit = {"durum": "tamamlandi", "skorlar": {"entailment": 0.9}}

        with patch.object(ak, "_nli_hesapla", return_value=sabit):
            ak.nli_tahmin("a", "b")["skorlar"]["entailment"] = 0.0
            self.assertEqual(
                ak.nli_tahmin("a", "b")["skorlar"]["entailment"], 0.9
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
