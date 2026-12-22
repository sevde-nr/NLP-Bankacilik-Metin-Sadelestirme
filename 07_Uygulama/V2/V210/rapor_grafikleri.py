"""METRIKLER/ham dosyalarindan rapor grafikleri. Yeni hesap ve uretim yapmaz.

  python rapor_grafikleri.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

STIL = {"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
        "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left", "legend.frameon": False, "savefig.dpi": 300}
S3 = ("E3_ham", "V2.8", "Nihai")
AD = {"E3_ham": "E3 ham", "V2.8": "V2.8", "Nihai": "Nihai", "mevcut": "V1", "e1": "E1", "e2": "E2", "e3": "E3", "V2.6": "V2.6", "V2.7": "V2.7"}
RENK = {"E3_ham": "#7A7A7A", "V2.8": "#B07A2A", "Nihai": "#1F5FA8"}
ISARET = {"E3_ham": "s", "V2.8": "^", "Nihai": "o"}
KAT = {"islem": "İşlem", "kosul": "Koşul", "sure": "Süre", "tutar_oran": "Tutar/oran", "yukumluluk": "Yükümlülük", "hak_yetki": "Hak/yetki", "kisitlama_yasak": "Kısıtlama/yasak", "sonuc": "Sonuç"}
tr = lambda x, n: f"{x:.{n}f}".replace(".", ",")
virgul = matplotlib.ticker.FuncFormatter(lambda x, _: f"{x:g}".replace(".", ","))


def cubuk(a, d, ust, n):
    for i, s in enumerate(S3):
        a.bar(i, d[s], color=RENK[s], width=0.7)
        a.text(i, d[s] + ust * 0.02, tr(d[s], n), ha="center", va="bottom")
    a.set(ylim=(0, ust * 1.12), xticks=range(3), yticks=(0, ust / 2, ust))
    a.yaxis.set_major_formatter(virgul)
    a.set_xticklabels([AD[s] for s in S3])


def genel(H):
    V, Z = H["val_otomatik"]["sistemler"], H["val_yapay_zeka"]["sistemler"]
    P = (("Accuracy, tam anlam (YZ)", lambda s: Z[s]["accuracy_tum"], 1, 2), ("Kritik başlık F1, mikro", lambda s: V[s]["baslik"]["mikro"]["F1"], 1, 2), ("Kritik başlık F1, makro", lambda s: V[s]["baslik"]["makro"]["F1"], 1, 2),
         ("SARI (0-100)", lambda s: V[s]["SARI"], 100, 1), ("chrF, sade metin (0-100)", lambda s: V[s]["metin_chrF"], 100, 1), ("KBKO", lambda s: V[s]["KBKO"], 1, 2))
    fig, ax = plt.subplots(2, 3, figsize=(7.2, 4.0), layout="constrained")
    for a, (ad, f, ust, n) in zip(ax.flat, P):
        cubuk(a, {s: f(s) for s in S3}, ust, n)
        a.set_title(ad)
    return fig


def sonuclar(H):
    Z = H["val_yapay_zeka"]["sistemler"]
    G = (("Tam doğru", "#1F5FA8", "white"), ("Kısmen doğru", "#9CC3E6", "black"), ("Ağır anlam hatası", "#B5482A", "white"), ("Çıktı yok", "#D9D9D9", "black"))
    fig, a = plt.subplots(figsize=(7.2, 2.3), layout="constrained")
    for y, s in enumerate(S3):
        z = Z[s]
        d = [z["tam_dogru"], z["sunulan"] - z["tam_dogru"] - z["agir_hata"], z["agir_hata"], z["n"] - z["sunulan"]]
        sol = 0
        for v, (ad, r, yazi) in zip(d, G):
            a.barh(y, v, left=sol, color=r, edgecolor="white", linewidth=0.8, height=0.62, label=ad if y == 0 else None)
            if v > 1:
                a.text(sol + v / 2, y, v, ha="center", va="center", color=yazi)
            sol += v
    a.set(yticks=range(3), xlim=(0, 50.5), xlabel="Kayıt sayısı (n = 50, val; yapay zekâ değerlendirmesi)")
    a.set_yticklabels([AD[s] for s in S3])
    a.invert_yaxis()
    fig.legend(loc="outside upper left", ncols=4)
    return fig


def hatalar(H):
    Z = H["val_yapay_zeka"]["sistemler"]
    e, v = (Z[s]["boyut_hatasi"] for s in ("E3_ham", "Nihai"))
    B = sorted(v, key=lambda b: (v[b], e[b]))
    fig, a = plt.subplots(figsize=(5.2, 2.7), layout="constrained")
    for y, b in enumerate(B):
        a.plot((v[b], e[b]), (y, y), color="#BDBDBD", lw=1.5, zorder=1)
    a.scatter([e[b] for b in B], range(len(B)), s=62, marker="s", facecolor="white", edgecolor=RENK["E3_ham"], linewidth=1.4, zorder=2, label=f"E3 ham ({Z['E3_ham']['sunulan']} metin)")
    a.scatter([v[b] for b in B], range(len(B)), s=26, color=RENK["Nihai"], zorder=3, label=f"Nihai ({Z['Nihai']['sunulan']} metin)")
    a.set(yticks=range(len(B)), xlim=(-0.6, 25), ylim=(-0.6, len(B) - 0.4), xlabel="Hatalı metin sayısı (yapay zekâ değerlendirmesi)")
    a.set_yticklabels(B)
    fig.legend(loc="outside upper left", ncols=2)
    return fig


def kritik(H):
    Z = H["val_yapay_zeka"]["sistemler"]
    fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.3), layout="constrained", sharey=True)
    for a, (ad, k) in zip(ax, (("Doğru", "dogru"), ("Eksiksiz", "eksiksiz"), ("Doğru ve eksiksiz", "ikisi"))):
        cubuk(a, {s: Z[s]["kritik"][k] for s in S3}, 50, 0)
        a.set_title(ad)
    ax[0].set_ylabel("Kayıt sayısı (n = 50, val)")
    return fig


def matris(a, x, baslik, satir, sutun):
    """Satir: gercek durum, sutun: sistemin karari. Renk satir ici orandir."""
    d = [[x["TP"], x["FN"]], [x["FP"], x["TN"]]]
    ad = [["TP", "FN"], ["FP", "TN"]]
    o = [[v / sum(r) if sum(r) else 0 for v in r] for r in d]
    a.imshow(o, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    for i in range(2):
        for j in range(2):
            a.text(j, i, f"{ad[i][j]}\n{d[i][j]}", ha="center", va="center", color="white" if o[i][j] > 0.55 else "black")
    a.set(xticks=(0, 1), yticks=(0, 1), title=baslik)
    a.set_xticklabels(sutun)
    a.set_yticklabels(satir)
    a.tick_params(length=0)
    a.spines[:].set_visible(False)


def kategori_matris(H, s):
    B = H["val_otomatik"]["sistemler"][s]["baslik"]["kategori"]
    fig, ax = plt.subplots(2, 4, figsize=(7.2, 4.1), layout="constrained", sharex=True, sharey=True)
    for a, k in zip(ax.flat, KAT):
        matris(a, B[k], f"{KAT[k]} (F1 {tr(B[k]['F1'], 2)})", ("Var", "Yok"), ("Var", "Yok"))
    fig.supxlabel(f"Başlık {'nihai motorun' if s == 'Nihai' else 'E3 ham modelin'} çıktısında", fontsize=8)
    fig.supylabel("Başlık referansta", fontsize=8)
    return fig


def kategori_f1(H):
    V = H["val_otomatik"]["sistemler"]
    F = {s: V[s]["baslik"]["kategori"] for s in S3}
    K = sorted(KAT, key=lambda k: F["Nihai"][k]["F1"])
    fig, a = plt.subplots(figsize=(5.8, 3.2), layout="constrained")
    for y, k in enumerate(K):
        x = [F[s][k]["F1"] for s in S3]
        a.plot((min(x), max(x)), (y, y), color="#D0D0D0", lw=1.5, zorder=1)
    for s in S3:
        a.scatter([F[s][k]["F1"] for k in K], range(len(K)), s=34, marker=ISARET[s], color=RENK[s], zorder=3 if s == "Nihai" else 2, label=AD[s])
    a.set(yticks=range(len(K)), xlim=(0, 1.02), ylim=(-0.5, len(K) - 0.5), xlabel="F1 (başlığın varlığı, 50 val kaydı)")
    a.set_yticklabels([f"{KAT[k]} (n = {F['Nihai'][k]['TP'] + F['Nihai'][k]['FN']})" for k in K])
    a.xaxis.set_major_formatter(virgul)
    fig.legend(loc="outside upper left", ncols=3)
    return fig


def denetim(H):
    D = H["denetim_basarisi"]
    fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.6), layout="constrained")
    P = ((D["E3_ilk_uretim_49"]["uyari_veya_red"], "E3 ilk üretimi (49)", ("Uyarı/ret", "Geçti")), (D["E3_ilk_uretim_49"]["yalniz_red"], "E3 ilk üretimi (49)", ("Ret", "Ret değil")), (D["nihai_sunulan_44"]["uyari"], "Nihai, sunulan (44)", ("Uyarı", "Geçti")))
    for a, (x, b, s) in zip(ax, P):
        matris(a, x, f"{b}\nrecall {tr(x['recall'], 2)}, precision {tr(x['precision'], 2)}", ("Ağır hata", "Ağır hata\nyok"), s)
    for a in ax[1:]:
        a.set_yticklabels([])
    fig.supxlabel("Otomatik denetimin kararı", fontsize=8)
    ax[0].set_ylabel("Yapay zekâ okuması")
    return fig


def kayip(H):
    E = H["kayip"]["egitim"]
    fig, ax = plt.subplots(1, 4, figsize=(7.2, 2.5), layout="constrained", sharey=True)
    for a, (ad, n) in zip(ax, (("V1", 231), ("E1", 231), ("E2", 331), ("E3", 530))):
        e = E[ad]
        a.plot(*zip(*e["egitim_adim"]), color="#9A9A9A", lw=0.9, label="Eğitim kaybı (adım)" if ad == "V1" else None)
        a.plot(*zip(*e["val_epoch"]), color="#1F5FA8", marker="o", ms=4.5, lw=1.4, label="Doğrulama kaybı (epoch)" if ad == "V1" else None)
        x, y = e["val_epoch"][e["secilen_epoch"] - 1]
        a.scatter(x, y, s=95, facecolor="none", edgecolor="#B5482A", linewidth=1.3, zorder=4, label="Seçilen epoch" if ad == "V1" else None)
        a.set(title=f"{ad} ({n} kayıt)", xlabel="Epoch", xlim=(0, 3.2), xticks=(1, 2, 3))
        a.yaxis.set_major_formatter(virgul)
    ax[0].set(ylabel="Kayıp", ylim=(0.2, 1.0))
    fig.legend(loc="outside upper left", ncols=3)
    return fig


def pilot(H):
    P = H["pilot_15"]["sistemler"]
    S = ("mevcut", "e1", "e2", "e3", "V2.6", "V2.7", "V2.8", "Nihai")
    O = (("Anlam korunan (YZ, /15)", lambda d: d.get("anlam_korunan_yz"), 15, 0), ("Çıktı (/15)", lambda d: d["cikti"], 15, 0), ("SARI (0-100)", lambda d: d["SARI"], 100, 1), ("Kritik başlık F1, mikro", lambda d: d["baslik"]["mikro"]["F1"], 1, 2))
    fig, ax = plt.subplots(1, 4, figsize=(7.2, 2.9), layout="constrained", sharey=True)
    for a, (ad, f, ust, n) in zip(ax, O):
        for y, s in enumerate(S):
            v = f(P[s])
            if v is None:
                a.text(ust * 0.02, y, "puan yok", va="center", color="#6B6B6B")
                continue
            a.barh(y, v, height=0.68, color="#1F5FA8" if s == "Nihai" else "#7A7A7A" if y < 4 else "#B07A2A")
            a.text(v + ust * 0.02, y, tr(v, n), va="center")
        a.axhline(3.5, color="#BDBDBD", lw=0.8)
        a.set(title=ad, xlim=(0, ust * 1.22), xticks=(0, ust))
    ax[0].set(yticks=range(8), ylim=(7.6, -0.6))
    ax[0].set_yticklabels([AD[s] for s in S])
    return fig


def sure(H):
    d = H["sure"]
    fig, a = plt.subplots(figsize=(5.8, 2.3), layout="constrained")
    for y, (k, ad) in enumerate((("uretim", "Metin üretimi"), ("denetim_ve_diger", "Denetim ve diğer"), ("toplam", "Toplam"))):
        x = sorted(r[k] for r in d["kayitlar"])
        a.scatter(x, [y + 0.16 * ((i % 5) - 2) / 2 for i in range(len(x))], s=13, color="#7FA6D0", alpha=0.75, linewidth=0)
        m = d["ozet"][k]["ortanca"]
        a.plot((m, m), (y - 0.3, y + 0.3), color="#0B2545", lw=2)
        a.text(m - 2, y - 0.36, f"ortanca {tr(m, 0)} sn", ha="left", va="bottom")
    a.set(yticks=range(3), ylim=(2.45, -0.72), xlim=(-5, 415), xlabel=f"Süre (saniye, {d['n']} val kaydı, RTX 3050)")
    a.set_yticklabels(("Metin üretimi", "Denetim ve diğer", "Toplam"))
    return fig


GRAFIK = {"sekil01_genel_metrikler": genel, "sekil02_anlam_sonuclari": sonuclar, "sekil03_hata_turleri": hatalar, "sekil04_kritik_bilgi": kritik,
          "sekil05_confusion_nihai": lambda H: kategori_matris(H, "Nihai"), "sekil06_confusion_e3_ham": lambda H: kategori_matris(H, "E3_ham"), "sekil07_kategori_f1": kategori_f1,
          "sekil08_denetim_confusion": denetim, "sekil09_kayip_egrileri": kayip, "sekil10_pilot_karsilastirma": pilot, "sekil11_sure": sure}
DOSYA = ("val_otomatik", "val_yapay_zeka", "denetim_basarisi", "pilot_15", "kayip", "sure")
yukle = lambda k: {a: json.loads((Path(k) / f"{a}.json").read_text(encoding="utf-8")) for a in DOSYA}


def main():
    M = Path(__file__).resolve().parents[3] / "08_Akademik_Rapor/METRIKLER"
    (M / "grafikler").mkdir(exist_ok=True)
    H = yukle(M / "ham")
    with plt.rc_context(STIL):
        for ad, f in GRAFIK.items():
            fig = f(H)
            fig.savefig(M / "grafikler" / f"{ad}.png")
            plt.close(fig)
            print(ad)


if __name__ == "__main__":
    main()
