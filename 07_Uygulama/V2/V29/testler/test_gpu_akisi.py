"""GPU betiginin uretim fonksiyonu: kucuk rastgele Qwen2, CPU."""
import sys, unittest
from pathlib import Path
V29 = Path(__file__).resolve().parent.parent
for p in (V29.parent, V29, V29 / "deneyler"):
    sys.path.insert(0, str(p))


class Uretim(unittest.TestCase):
    def test_uretim_ve_dongu_durdurma(self):
        import torch
        from transformers import AutoTokenizer, Qwen2Config, Qwen2ForCausalLM
        from gpu_val_v29 import uret_fonksiyonu
        tok = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-3B-Instruct", local_files_only=True)
        torch.manual_seed(0)
        model = Qwen2ForCausalLM(Qwen2Config(
            vocab_size=len(tok), hidden_size=32, intermediate_size=64, num_hidden_layers=1,
            num_attention_heads=2, num_key_value_heads=2)).eval()
        # Her adimda ayni token: kesin dongu.
        with torch.no_grad():
            model.lm_head.weight.zero_()
        secilen = []
        istem = lambda k, s: tok.apply_chat_template(
            [{"role": "system", "content": s}, {"role": "user", "content": k}],
            tokenize=False, add_generation_prompt=True)
        uret = uret_fonksiyonu(model, tok, istem, lambda n: 200, {tok.eos_token_id}, "Sistem", secilen.append)
        temel = {"adaptor": "e3", "ornekleme": False, "tekrar_cezasi": 1.0, "tohum": None, "ipucu": ""}
        r = uret("Banka bildirir.", temel)
        self.assertTrue(r["kesildi"]); self.assertLess(r["token_sayisi"], 60)
        a = uret("Banka bildirir.", {**temel, "adaptor": "e2", "ornekleme": True, "tohum": 1})
        b = uret("Banka bildirir.", {**temel, "ornekleme": True, "tohum": 1})
        self.assertEqual(a["ham"], b["ham"])
        self.assertEqual(secilen, ["e3", "e2", "e3"])


if __name__ == "__main__":
    unittest.main()
