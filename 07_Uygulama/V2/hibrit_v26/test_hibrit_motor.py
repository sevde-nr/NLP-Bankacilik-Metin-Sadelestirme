import json
import unittest

from hibrit_v26.hibrit_motor import (
    hibrit_adaylar,
    hibrit_karar,
    model_ayristir,
    paketle
)

KAYNAK = "Banka sehven 250 TL tahsil edebilir."

HAM = paketle(
    "Musteri 250 TL tahsil edebilir.",
    {"hak_yetki": ["Musteri tahsil edebilir."]}
)

def onay(*args, **kwargs):
    return {
        "karar": "ONAY",
        "otomatik_onay": True,
        "kontroller": {}
    }

def inceleme(*args, **kwargs):
    return {
        "karar": "INCELEME",
        "otomatik_onay": False,
        "kontroller": {}
    }

def red(*args, **kwargs):
    return {
        "karar": "RED",
        "otomatik_onay": False,
        "kontroller": {}
    }

class HibritMotorTest(unittest.TestCase):

    def test_uc_aday(self):
        r = hibrit_adaylar(KAYNAK, HAM)
        self.assertEqual(len(r["adaylar"]), 3)

    def test_gecersiz_json(self):
        r = hibrit_adaylar(KAYNAK, "bozuk")
        self.assertEqual(len(r["adaylar"]), 1)
        self.assertEqual(
            r["adaylar"][0]["yontem"], "KURAL"
        )

    def test_duplicate_json(self):
        s = '{"a":1,"a":2}'
        self.assertIsNone(model_ayristir(s))

    def test_kaynak_kaniti(self):
        r = hibrit_adaylar(KAYNAK, HAM)
        for k in r["kanitlar"]:
            self.assertEqual(
                KAYNAK[k["baslangic"]:k["bitis"]],
                k["metin"]
            )

    def test_model_onay(self):
        r = hibrit_karar(
            KAYNAK, HAM, dogrulayici=onay
        )
        self.assertEqual(r["yontem"], "MODEL")
        self.assertTrue(r["otomatik_onay"])

    def test_inceleme_geri_donus(self):
        r = hibrit_karar(
            KAYNAK, HAM, dogrulayici=inceleme
        )
        self.assertEqual(r["karar"], "INCELEME")
        self.assertEqual(r["yontem"], "KURAL")
        self.assertIsNone(r["cikti"])
        self.assertIsNotNone(r["inceleme_taslagi"])

    def test_red(self):
        r = hibrit_karar(
            KAYNAK, HAM, dogrulayici=red
        )
        self.assertEqual(r["karar"], "RED")
        self.assertIsNone(r["cikti"])
        self.assertIsNone(r["inceleme_taslagi"])

    def test_nli_kapali_onay_yok(self):
        r = hibrit_karar(
            KAYNAK, HAM,
            nli_kullan=False,
            dogrulayici=onay
        )
        self.assertFalse(r["otomatik_onay"])

    def test_teknik_hata(self):
        def hata(*args, **kwargs):
            raise RuntimeError("test")

        r = hibrit_karar(
            KAYNAK, HAM, dogrulayici=hata
        )
        self.assertFalse(r["otomatik_onay"])

    def test_hibrit_secimi(self):
        def kontrol(kaynak, ham, **kwargs):
            data = json.loads(ham)

            if any(
                "Banka" in x
                for v in data["kritik_bilgiler"].values()
                for x in v
            ):
                return onay()

            return red()

        r = hibrit_karar(
            KAYNAK, HAM, dogrulayici=kontrol
        )
        self.assertEqual(r["yontem"], "HIBRIT")

    def test_kural_secimi(self):
        def kontrol(kaynak, ham, **kwargs):
            data = json.loads(ham)

            if data["sadelestirilmis_metin"].startswith(
                "Banka"
            ):
                return onay()

            return red()

        r = hibrit_karar(
            KAYNAK, HAM, dogrulayici=kontrol
        )
        self.assertEqual(r["yontem"], "KURAL")

    def test_bos_kaynak(self):
        with self.assertRaises(ValueError):
            hibrit_adaylar("", HAM)

    def test_kural_taraf_koruma(self):
        r = hibrit_adaylar(KAYNAK, HAM)
        kural = json.loads(r["adaylar"][-1]["ham"])
        self.assertTrue(
            kural["sadelestirilmis_metin"].startswith(
                "Banka"
            )
        )

if __name__ == "__main__":
    unittest.main(verbosity=2)
