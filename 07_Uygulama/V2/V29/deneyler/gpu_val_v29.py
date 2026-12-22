"""V2.9 GPU deneyi: val kayitlarinda uretim + yeniden uretim + yedek adaptor.

Windows'ta calistirilir (V29_CALISTIR.ps1). Test kumesini acmaz, egitim yapmaz.
Kaldigi yerden surer: her kayit ayri dosyaya yazilir.

  --kapsam pilot : 15 pilot kaydi; E3'un ilk ciktisi yeniden kullanilir
  --kapsam val   : 50 val kaydi; pilotta olmayan 34 kayit ilk kez uretilir
"""
import argparse, hashlib, json, time
import ortak as o

UST_SINIR_DONGU = True


def uret_fonksiyonu(model, tok, istem_kur, token_siniri, eos, sistem, adaptor_sec):
    """Uretim adimini transformers modeline baglar (GPU'suz sinanabilir)."""
    import torch
    from transformers import StoppingCriteriaList
    from bozuk_uretim_v29 import tekrar_durdurucu

    def uret(kaynak, adim):
        adaptor_sec(adim["adaptor"])
        istem = istem_kur(kaynak, sistem + adim["ipucu"])
        enc = tok(istem, return_tensors="pt", add_special_tokens=False).to(model.device)
        n = enc["input_ids"].shape[1]
        sinir = token_siniri(len(tok(kaynak, add_special_tokens=False)["input_ids"]))
        kw = {"max_new_tokens": sinir, "pad_token_id": tok.pad_token_id, "use_cache": True,
              "do_sample": adim["ornekleme"], "repetition_penalty": float(adim["tekrar_cezasi"]),
              "stopping_criteria": StoppingCriteriaList([tekrar_durdurucu(n)])}
        if adim["ornekleme"]:
            kw.update(temperature=0.7, top_p=0.95)
            torch.manual_seed(adim["tohum"])
        t = time.perf_counter()
        with torch.inference_mode():
            g = model.generate(**enc, **kw)[0, n:].tolist()
        bitti = any(x in eos for x in g)
        return {"ham": tok.decode(g, skip_special_tokens=True), "token_sayisi": len(g),
                "kesildi": not bitti, "sure_sn": round(time.perf_counter() - t, 2)}

    return uret


def yukle():
    import uretim_motoru_v2 as u
    from peft import PeftModel
    A = {"e3": (o.KOK / "05_Nihai_Sonuclar/E3_qlora_3b_20261221_171324/adapter_e3_qlora",
                "b0992c7ee56065e9d338e3e762a8ea50fd1f7db3d9251675317bffe9d253801c"),
         "e2": (o.KOK / "05_Nihai_Sonuclar/E2_qlora_3b_20261219_165258/adapter_e2_qlora", None)}
    for ad, (p, beklenen) in A.items():
        ozet = hashlib.sha256((p / "adapter_model.safetensors").read_bytes()).hexdigest()
        kayit = beklenen or json.loads((p / "E2_BILGI.json").read_text(encoding="utf-8-sig"))["adapter_sha256"]
        assert ozet == kayit, f"{ad} adaptoru beklenen dosya degil"
    u.v1.ADAPTER = A["e3"][0]
    motor = u.motor_yukle(quantization="nf4", hesap_tipi="fp16")
    motor.model.load_adapter(str(A["e2"][0]), adapter_name="e2", is_trainable=False)
    motor.model.eval()
    ayar = u.UretimAyari()
    return uret_fonksiyonu(
        motor.model, motor.tok, lambda k, s: u.istem_kur(motor.tok, k, None, s),
        lambda n: u.token_siniri(n, ayar), u.eos_kimlikleri(motor), u.v1.SISTEM,
        lambda ad: motor.model.set_adapter("default" if ad == "e3" else ad))


def main():
    p = argparse.ArgumentParser(); p.add_argument("--kapsam", choices=("pilot", "val"), default="pilot")
    kapsam = p.parse_args().kapsam
    from hibrit_v29 import hibrit_karar
    from yeniden_uretim_v29 import aday_topla
    D = {r["id"]: r["orijinal"] for r in o.oku("val")}; ilk = o.pilot()["e3"]
    ids = sorted(map(int, o.kararlar())) if kapsam == "pilot" else sorted(D)
    out = o.V29 / "sonuclar" / f"gpu_{kapsam}"; out.mkdir(parents=True, exist_ok=True)
    uret = None

    def tembel(k, a):
        nonlocal uret
        uret = uret or yukle()
        return uret(k, a)

    for no, i in enumerate(ids, 1):
        f = out / f"{i}.json"
        if not f.exists():
            t = time.perf_counter()
            a = aday_topla(D[i], tembel, ilk=ilk.get(i))
            r = hibrit_karar(D[i], a)
            g = f.with_suffix(".tmp")
            g.write_text(json.dumps({"id": i, "adaylar": a, "sonuc": r, "sure_sn": round(time.perf_counter() - t, 1)}, ensure_ascii=False, indent=2), encoding="utf-8")
            g.replace(f)
        r = json.loads(f.read_text(encoding="utf-8"))
        print(f"[{no}/{len(ids)}] ID {i}", r["sonuc"]["yontem"], r["sonuc"]["teknik_durum"], [x["yontem"] for x in r["adaylar"]], r["sure_sn"], "sn", flush=True)
    print("TAMAMLANDI:", out)


if __name__ == "__main__":
    main()
