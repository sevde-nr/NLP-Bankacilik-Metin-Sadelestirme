"""Rapor grafikleri. Yalniz nihai/metrikler.json okunur; veri kumesi acilmaz, uretim yapilmaz.

  python V210_CALISTIR.py grafikler
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

N = Path(__file__).resolve().parent / "nihai"
SISTEM = ("E3_ham", "V2.8", "V2.9")
AD = {"E3_ham": "E3 ham", "V2.8": "V2.8", "V2.9": "V2.9 / Nihai", "Nihai": "Nihai"}
RENK = {"E3_ham": "#7A7A7A", "V2.8": "#B07A2A", "V2.9": "#1F5FA8", "Nihai": "#1F5FA8"}
STIL = {"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
        "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left", "legend.frameon": False, "savefig.dpi": 300}


def tr(x, n):
    return f"{x:.{n}f}".replace(".", ",")


def metrikler(C):
    """Otomatik metrikler: her olcu kendi ekseninde."""
    V = C["val"]["otomatik"]
    s = ("E3_ham", "V2.8", "Nihai")
    P = (("Çıktı oranı", lambda d: d["cikti"] / 50, 2, 1), ("SARI (0-100)", lambda d: d["SARI"], 1, 100), ("KBKO", lambda d: d["KBKO"], 2, 1),
         ("Başlık F1", lambda d: d["baslik_F1"], 2, 1), ("Madde chrF", lambda d: d["madde_chrF"], 2, 1))
    fig, ax = plt.subplots(1, 5, figsize=(7.2, 2.3), layout="constrained")
    for a, (ad, f, n, ust) in zip(ax, P):
        for i, k in enumerate(s):
            a.bar(i, f(V[k]), color=RENK[k], width=0.7)
            a.text(i, f(V[k]) + ust * 0.02, tr(f(V[k]), n), ha="center", va="bottom")
        a.set(title=ad, ylim=(0, ust * 1.12), xticks=range(3), yticks=(0, ust / 2, ust))
        a.set_xticklabels([AD[k] for k in s], rotation=35, ha="right", rotation_mode="anchor")
        a.set_yticklabels([tr(x, 0 if ust == 100 or x in (0, 1) else 1) for x in (0, ust / 2, ust)])
    return fig


def sonuclar(C):
    """50 kaydin yapay zeka degerlendirmesine gore dagilimi."""
    Z = C["yapay_zeka_val"]["sistemler"]
    G = (("Tam doğru", "#1F5FA8", "white"), ("Kısmen doğru", "#9CC3E6", "black"), ("Ağır anlam hatası", "#B5482A", "white"), ("Çıktı yok", "#D9D9D9", "black"))
    fig, a = plt.subplots(figsize=(7.2, 2.3), layout="constrained")
    for y, s in enumerate(SISTEM):
        z = Z[s]
        d = [z["kabul_kati"], 0, z["agir_anlam_hatasi"], z["cikti_yok"]]
        d[1] = z["n"] - sum(d)
        sol = 0
        for v, (ad, r, yazi) in zip(d, G):
            a.barh(y, v, left=sol, color=r, edgecolor="white", linewidth=0.8, height=0.62, label=ad if y == 0 else None)
            if v > 1:
                a.text(sol + v / 2, y, v, ha="center", va="center", color=yazi)
            sol += v
    a.set(yticks=range(3), xlim=(0, 50.5), xlabel="Kayıt sayısı (n = 50, val)")
    a.set_yticklabels([AD[s] for s in SISTEM])
    a.invert_yaxis()
    fig.legend(loc="outside upper left", ncols=4)
    return fig


def hatalar(C):
    """Metin hatalarinin turu (yapay zeka degerlendirmesi)."""
    Z = C["yapay_zeka_val"]["sistemler"]
    B = sorted(Z["V2.9"]["boyut_hatasi"], key=lambda b: (Z["V2.9"]["boyut_hatasi"][b], Z["E3_ham"]["boyut_hatasi"][b]))
    fig, a = plt.subplots(figsize=(5.2, 2.7), layout="constrained")
    for y, b in enumerate(B):
        e, v = (Z[s]["boyut_hatasi"][b] for s in ("E3_ham", "V2.9"))
        a.plot((v, e), (y, y), color="#BDBDBD", lw=1.5, zorder=1)
        a.scatter(e, y, s=34, marker="s", facecolor="white", edgecolor=RENK["E3_ham"], linewidth=1.4, zorder=2, label="E3 ham (49 metin)" if y == 0 else None)
        a.scatter(v, y, s=34, color=RENK["V2.9"], zorder=3 if v != e else 1.5, label="V2.9 / Nihai (44 metin)" if y == 0 else None)
        if v == e:
            a.scatter(e, y, s=70, marker="s", facecolor="none", edgecolor=RENK["E3_ham"], linewidth=1.4, zorder=2)
    a.set(yticks=range(len(B)), xlim=(-0.6, 25), ylim=(-0.6, len(B) - 0.4), xlabel="Hatalı metin sayısı")
    a.set_yticklabels(B)
    fig.legend(loc="outside upper left", ncols=2)
    return fig


def kritik(C):
    """Kritik bilgi cikarimi (yapay zeka degerlendirmesi)."""
    Z = C["yapay_zeka_val"]["sistemler"]
    P = (("Doğru", "dogru_2"), ("Eksiksiz", "tam_2"), ("Doğru ve eksiksiz", "ikisi_de_2"))
    fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.3), layout="constrained", sharey=True)
    for a, (ad, k) in zip(ax, P):
        for i, s in enumerate(SISTEM):
            v = Z[s]["kritik"][k]
            a.bar(i, v, color=RENK[s], width=0.65)
            a.text(i, v + 0.8, v, ha="center", va="bottom")
        a.set(title=ad, ylim=(0, 50), xticks=range(3))
        a.set_xticklabels([AD[s] for s in SISTEM])
    ax[0].set_ylabel("Kayıt sayısı (n = 50, val)")
    return fig


GRAFIK = {"sekil1_otomatik_metrikler": metrikler, "sekil2_yapay_zeka_sonuclari": sonuclar, "sekil3_hata_turleri": hatalar, "sekil4_kritik_bilgi": kritik}


def main():
    C = json.loads((N / "metrikler.json").read_text(encoding="utf-8"))
    with plt.rc_context(STIL):
        for ad, f in GRAFIK.items():
            fig = f(C)
            fig.savefig(N / f"{ad}.png")
            plt.close(fig)
            print(N / f"{ad}.png")


if __name__ == "__main__":
    main()
