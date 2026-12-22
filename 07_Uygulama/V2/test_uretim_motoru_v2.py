"""Uretim motoru ve V2 entegrasyonu: gercek model ve GPU kullanmadan."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import torch

import bankacilik_motoru_v2 as b
import uretim_motoru_v2 as u


EOS, PAD = 9, 8


class SahteGirdi(dict):
    def to(self, _):
        return self


class SahteTok:
    pad_token = "<pad>"
    pad_token_id = PAD
    eos_token_id = EOS
    padding_side = "right"

    def apply_chat_template(self, mesajlar, **_):
        self.son_mesajlar = mesajlar
        return mesajlar[-1]["content"]

    def __call__(self, metin, return_tensors=None, **_):
        if return_tensors is None:
            return {"input_ids": metin.split()}
        return SahteGirdi(
            input_ids=torch.tensor([[1, 2, 3]] * len(metin))
        )

    def batch_decode(self, satirlar, **_):
        return [
            "-".join(str(t) for t in s if t not in (EOS, PAD))
            for s in satirlar.tolist()
        ]


class SahteModel:
    device = "cpu"

    def __init__(self, azami_grup=99, devam=(5, 6, EOS, PAD)):
        self.generation_config = SimpleNamespace(eos_token_id=[EOS, PAD])
        self.azami_grup = azami_grup
        self.devam = list(devam)
        self.cagrilar = []

    def generate(self, input_ids, **kw):
        n = len(input_ids)
        self.cagrilar.append((n, kw))
        if n > self.azami_grup:
            raise torch.cuda.OutOfMemoryError("sahte OOM")
        return torch.tensor([[1, 2, 3] + self.devam] * n)


def motor_kur(**kw):
    return u.Motor(SahteModel(**kw), SahteTok(), {})


class TestUretim(unittest.TestCase):

    def test_eos_ve_token_sayisi(self):
        r = u.toplu_uret(motor_kur(), ["a b"])[0]
        self.assertEqual(r["ham"], "5-6")
        self.assertEqual(r["token_sayisi"], 3)
        self.assertTrue(r["eos"])
        self.assertFalse(r["kesildi"])

    def test_eos_yoksa_kesildi_isaretlenir(self):
        r = u.toplu_uret(motor_kur(devam=(5, 6, 7)), ["a"])[0]
        self.assertTrue(r["kesildi"])
        self.assertEqual(r["token_sayisi"], 3)

    def test_oom_grubu_kuculterek_devam_eder(self):
        m = motor_kur(azami_grup=1)
        r = u.toplu_uret(m, ["a"] * 4, u.UretimAyari(toplu_boyut=4))
        self.assertEqual(len(r), 4)
        self.assertEqual([c[0] for c in m.model.cagrilar], [4, 2, 1, 1, 1, 1])

    def test_tek_ornekte_oom_gizlenmez(self):
        with self.assertRaises(torch.cuda.OutOfMemoryError):
            u.toplu_uret(motor_kur(azami_grup=0), ["a"])

    def test_tekrar_cezasi_yalnizca_verilirse_gecilir(self):
        m = motor_kur()
        u.toplu_uret(m, ["a"])
        u.toplu_uret(m, ["a"], u.UretimAyari(tekrar_cezasi=1.0))
        self.assertNotIn("repetition_penalty", m.model.cagrilar[0][1])
        self.assertEqual(m.model.cagrilar[1][1]["repetition_penalty"], 1.0)
        self.assertTrue(all(c[1]["use_cache"] for c in m.model.cagrilar))

    def test_deterministik_uretime_sicaklik_gecilmez(self):
        m = motor_kur()
        u.toplu_uret(m, ["a"])
        self.assertNotIn("temperature", m.model.cagrilar[0][1])

    def test_token_siniri(self):
        a = u.UretimAyari()
        self.assertEqual(u.token_siniri(10, a), 512)
        self.assertEqual(u.token_siniri(200, a), 1000)
        self.assertEqual(u.token_siniri(900, a), 1400)
        self.assertEqual(
            u.token_siniri(900, u.UretimAyari(maks_yeni_token=64)), 64
        )

    def test_sistem_istemi_degistirilebilir(self):
        tok = SahteTok()
        u.istem_kur(tok, "a", sistem="X")
        self.assertEqual(tok.son_mesajlar[0]["content"], "X")
        u.istem_kur(tok, "a")
        self.assertEqual(tok.son_mesajlar[0]["content"], u.v1.SISTEM)


class TestTekYukleme(unittest.TestCase):

    def setUp(self):
        u.motor_bosalt()
        self.addCleanup(u.motor_bosalt)

    def test_model_bir_kez_yuklenir(self):
        with patch.object(u.v1, "AutoTokenizer"), \
             patch.object(u.v1, "AutoModelForCausalLM") as mdl, \
             patch.object(u.v1, "PeftModel"), \
             patch.object(u.v1, "BitsAndBytesConfig"):
            self.assertIs(u.motor_yukle(), u.motor_yukle())
            self.assertEqual(mdl.from_pretrained.call_count, 1)
            self.assertEqual(
                mdl.from_pretrained.call_args.kwargs["attn_implementation"],
                "sdpa"
            )
            with self.assertRaises(RuntimeError):
                u.motor_yukle(hesap_tipi="bf16")


class TestEntegrasyon(unittest.TestCase):

    def calistir(self, kararlar):
        """kararlar: ham metin -> karar. Dogrulanan hamlari da dondurur."""

        dogrulanan = []

        def sahte(kaynak, ham, nli_kullan=True):
            dogrulanan.append(ham)
            k = kararlar[ham]
            return {
                "karar": k, "sadelestirilmis_metin": ham,
                "kritik_bilgiler": {}, "uyarilar": [],
                "red_nedenleri": [], "kontroller": {}, "kalite": {}
            }

        hamlar = iter(["ilk", "ilk", "x", "x", "y"])

        def uret(motor, metinler, ayar, *_):
            return [
                {"ham": next(hamlar), "token_sayisi": 1} for _ in metinler
            ]

        with patch("aday_secici_v2.aday_degerlendir", side_effect=sahte), \
             patch.object(b, "toplu_uret", side_effect=uret), \
             patch.object(u, "toplu_uret", side_effect=uret):
            return b.sadelestir_v2(motor_kur(), "kaynak"), dogrulanan

    def test_ayni_aday_bir_kez_dogrulanir(self):
        r, dogrulanan = self.calistir(
            {"ilk": "INCELEME", "x": "INCELEME", "y": "RED"}
        )
        self.assertEqual(dogrulanan, ["ilk", "x", "y"])
        self.assertEqual(r["aday_sayisi"], 5)
        self.assertEqual(
            [a["aday_id"] for a in r["aday_raporlari"]], [1, 2, 3, 4, 5]
        )
        self.assertIsNone(r["sadelestirilmis_metin"])

    def test_ilk_aday_onaylanirsa_ek_uretim_yapilmaz(self):
        r, dogrulanan = self.calistir({"ilk": "ONAY"})
        self.assertEqual(dogrulanan, ["ilk"])
        self.assertEqual(r["aday_sayisi"], 1)
        self.assertTrue(r["otomatik_onay"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
