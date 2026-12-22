import unittest
from unittest.mock import patch
from copy import deepcopy

import aday_secici_v2 as m


KAYNAK = "Banka 14 gun icinde bildirim yapabilir."

ADAY = {
    "sadelestirilmis_metin": KAYNAK,
    "kritik_bilgiler": {
        "sure": ["14 gun"],
        "hak_yetki": ["Banka bildirim yapabilir."]
    }
}


class TestAdaySeciciV2(unittest.TestCase):

    def setUp(self):
        self.sayi = {
            "basarili": True,
            "koruma_orani": 1.0,
            "uyarilar": []
        }

        self.hukuk = {
            "basarili": True,
            "koruma_orani": 1.0,
            "eksik": [],
            "yeni": [],
            "celiskiler": [],
            "taraf_eylem": {"basarili": True},
            "mantiksal_baglac": {"basarili": True},
            "kisi_uyumsuzluklari": {
                "kaynak": [],
                "tahmin": []
            }
        }

        self.kategori = {
            "karar": "UYUMLU",
            "kategori_uyum_orani": 1.0,
            "sayisal_supheler": [],
            "insan_kontrolu_gerekli": False
        }

        self.nli = {
            "basarili": True,
            "durum": "anlamsal_uyum",
            "ileri_destek": 0.98,
            "geri_destek": 0.97
        }

        for ad, deger in [
            ("sayisal_kontrol", self.sayi),
            ("hukuki_kontrol", self.hukuk),
            ("kategori_kontrolu", self.kategori),
            ("anlamsal_kontrol", self.nli)
        ]:
            p = patch.object(m, ad, return_value=deger)
            setattr(self, "mock_" + ad, p.start())
            self.addCleanup(p.stop)

    def kontrol(self, beklenen, aday=None, nli=True):
        r = m.aday_degerlendir(
            KAYNAK,
            ADAY if aday is None else aday,
            nli_kullan=nli
        )

        self.assertEqual(r["karar"], beklenen, r)
        self.assertEqual(
            r["otomatik_onay"],
            beklenen == m.ONAY
        )
        self.assertEqual(
            r["insan_kontrolu_gerekli"],
            beklenen != m.ONAY
        )
        return r

    def test_01_gecersiz_json(self):
        self.kontrol(m.RED, "bozuk json")

    def test_02_bos_sade_metin(self):
        a = deepcopy(ADAY)
        a["sadelestirilmis_metin"] = ""
        self.kontrol(m.RED, a)

    def test_03_gecersiz_kategori_yapisi(self):
        a = deepcopy(ADAY)
        a["kritik_bilgiler"] = []
        self.kontrol(m.RED, a)

    def test_04_sayisal_kritik_hata(self):
        self.sayi["basarili"] = False
        self.sayi["uyarilar"] = [
            {"tur": "sayi_kaybi", "onem": "yuksek"}
        ]
        self.kontrol(m.RED)

    def test_05_sayisal_dusuk_uyari(self):
        self.sayi["basarili"] = False
        self.sayi["uyarilar"] = [
            {"tur": "sayi_tekrari_farki", "onem": "dusuk"}
        ]
        self.kontrol(m.INCELEME)

    def test_06_kaynak_sayisal_sorunu(self):
        self.sayi["basarili"] = False
        self.sayi["uyarilar"] = [
            {"tur": "gecersiz_kaynak", "onem": "yuksek"}
        ]
        self.kontrol(m.INCELEME)

    def test_07_hukuki_celiski(self):
        self.hukuk["basarili"] = False
        self.hukuk["celiskiler"] = [{"kaynak": "hak"}]
        self.kontrol(m.RED)

    def test_08_taraf_degisikligi(self):
        self.hukuk["basarili"] = False
        self.hukuk["taraf_eylem"]["basarili"] = False
        self.kontrol(m.RED)

    def test_09_baglac_degisikligi(self):
        self.hukuk["basarili"] = False
        self.hukuk["mantiksal_baglac"]["basarili"] = False
        self.kontrol(m.RED)

    def test_10_hukuki_eksik_suphesi(self):
        self.hukuk["basarili"] = False
        self.hukuk["eksik"] = ["hak_izin"]
        self.kontrol(m.INCELEME)

    def test_11_kategori_hatasi(self):
        self.kategori["karar"] = "HATALI"
        self.kontrol(m.RED)

    def test_12_kategori_belirsizligi(self):
        self.kategori["karar"] = "BELIRSIZ"
        self.kontrol(m.INCELEME)

    def test_13_gizli_kategori_uyarisi(self):
        self.kategori["karar"] = "UYUMLU"
        self.kategori["sayisal_supheler"] = [
            {"bilgi": "20 gun"}
        ]
        self.kategori["insan_kontrolu_gerekli"] = True
        self.kontrol(m.INCELEME)

    def test_14_nli_celiski(self):
        self.nli["basarili"] = False
        self.nli["durum"] = "celiski_suphesi"
        self.kontrol(m.RED)

    def test_15_nli_belirsiz(self):
        self.nli["basarili"] = False
        self.nli["durum"] = "belirsiz"
        self.kontrol(m.INCELEME)

    def test_16_nli_kapali(self):
        self.kontrol(m.INCELEME, nli=False)
        self.mock_anlamsal_kontrol.assert_not_called()

    def test_17_nli_tamamlanamadi(self):
        self.nli["basarili"] = False
        self.nli["durum"] = "inceleme_gerekli"
        self.kontrol(m.INCELEME)

    def test_18_teknik_hata(self):
        self.mock_sayisal_kontrol.side_effect = RuntimeError(
            "Test exception"
        )
        r = self.kontrol(m.INCELEME)
        self.assertIn("teknik_hata", r["kontroller"])

    def test_19_tum_kontroller_basarili(self):
        self.kontrol(m.ONAY)

    def test_20_onaylanan_aday_oncelikli(self):
        r = m.aday_sec(
            KAYNAK,
            ["bozuk json", ADAY]
        )
        self.assertEqual(r["karar"], m.ONAY)
        self.assertEqual(r["secilen"]["aday_id"], 2)
        self.assertEqual(r["red_sayisi"], 1)

    def test_21_yalnizca_inceleme_taslagi(self):
        self.kategori["karar"] = "BELIRSIZ"
        r = m.aday_sec(KAYNAK, [ADAY])
        self.assertEqual(r["karar"], m.INCELEME)
        self.assertIsNone(r["secilen"])
        self.assertIsNotNone(r["inceleme_taslagi"])
        self.assertFalse(r["otomatik_onay"])

    def test_22_tum_adaylar_red(self):
        r = m.aday_sec(
            KAYNAK,
            ["bozuk json", "gecersiz"]
        )
        self.assertEqual(r["karar"], m.RED)
        self.assertIsNone(r["secilen"])
        self.assertIsNone(r["inceleme_taslagi"])

    def test_23_bos_aday_listesi(self):
        r = m.aday_sec(KAYNAK, [])
        self.assertEqual(r["karar"], m.RED)
        self.assertEqual(r["aday_sayisi"], 0)
        self.assertFalse(r["otomatik_onay"])

    def test_24_kalite_siralamasi(self):
        iyi = self.kontrol(m.ONAY)
        kotu = deepcopy(iyi)
        kotu["kalite"]["geri_destek"] = 0.81

        with patch.object(
            m,
            "aday_degerlendir",
            side_effect=[kotu, iyi]
        ):
            r = m.aday_sec(KAYNAK, [ADAY, ADAY])

        self.assertEqual(r["secilen"]["aday_id"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
