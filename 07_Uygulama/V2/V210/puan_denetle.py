r"""puanla.py ONCESI siki denetim (V29\degerlendirme\puanla.py degistirilmedi).

  python puan_denetle.py dosya1.xlsx dosya2.xlsx

puanla.py aralik disi puani, kucuk harfli "h"yi ve degismis aday metnini kabul
ediyor. Bu betik onlari yakalar; anahtari kullanmaz ve sistem adi gostermez.
"""
import sys
from pathlib import Path
from openpyxl import load_workbook
V = Path(__file__).resolve().parent.parent / "V29/degerlendirme"
DHY = {"D", "H", "Y"}; S = lambda a, b: set(range(a, b + 1))
IZIN = {"Metin": {"Anlam (0-2)": S(0, 2), **{k: DHY for k in ("Taraf", "Yetki", "Yükümlülük", "Koşul", "İstisna", "Sayısal bilgi")}, "Sadelik (1-5)": S(1, 5), "Akıcılık (1-5)": S(1, 5),
                  "En ağır hata": {"Yok", "Taraf", "Yetki", "Yükümlülük", "Koşul", "İstisna", "Sayı", "Eksik hüküm", "Uydurma", "Anlaşılmaz dil", "Diğer"}},
        "Kritik": {"Doğruluk (0-2)": S(0, 2), "Tamlık (0-2)": S(0, 2), "Yanlış madde sayısı": S(0, 50), "Uydurma var mı": {"E", "H"}}}


def oku(yol):
    w = load_workbook(yol, data_only=True); K = {}
    for s in IZIN:
        r = list(w[s].iter_rows(values_only=True))
        K[s] = [dict(zip(r[0], x)) for x in r[1:] if any(v not in (None, "") for v in x)]
    return K, (w["Yönerge"]["B3"].value, w["Yönerge"]["B4"].value)


def denetle(yol, asil):
    K, (kim, tur) = oku(yol); h, u = [], []
    if not kim or tur not in ("İnsan", "Hukukçu", "Yapay zekâ"):
        h.append("Yönerge: ad veya tür boş/geçersiz")
    for s, izin in IZIN.items():
        A = {x["Kod"]: x for x in asil[s]}; kod = [x["Kod"] for x in K[s]]
        if sorted(map(str, kod)) != sorted(A): h.append(f"{s}: satır eksik, fazla veya kod değişmiş")
        for x in K[s]:
            a = A.get(x["Kod"])
            if not a: continue
            if list(x.values())[1:3] != list(a.values())[1:3]: h.append(f"{s} {x['Kod']}: kaynak veya aday metni değişmiş")
            for b, v in izin.items():
                d = x.get(b); d = d.strip() if isinstance(d, str) else d
                if isinstance(d, str) and d.isdigit() or isinstance(d, float) and d.is_integer(): d = int(d)
                if d in (None, ""): h.append(f"{s} {x['Kod']}: {b} boş")
                elif isinstance(d, bool) or d not in v: h.append(f"{s} {x['Kod']}: {b} geçersiz değer {d!r}")
            if s == "Metin":
                H = [b for b in list(izin)[1:7] if x.get(b) == "H"]
                if str(x.get("Anlam (0-2)")) == "2" and (H or x.get("En ağır hata") != "Yok"): u.append(f"{x['Kod']}: Anlam 2 ama hata işaretli ({', '.join(H) or x.get('En ağır hata')})")
                if str(x.get("Anlam (0-2)")) == "0" and not H and x.get("En ağır hata") == "Yok": u.append(f"{x['Kod']}: Anlam 0 ama hata türü yok")
            elif not list(a.values())[2] and str(x.get("Tamlık (0-2)")) != "0": u.append(f"{x['Kod']}: boş kritik bilgi, Tamlık 0 olmalı")
    return h, u, K


def main(yollar):
    asil, _ = oku(V / "kor_degerlendirme_degerlendirici_1.xlsx"); kotu, P = False, []
    for y in yollar:
        h, u, K = denetle(y, asil); kotu |= bool(h); P.append(K)
        print(f"{y}: {len(h)} hata, {len(u)} uyarı"); [print("  HATA", x) for x in h[:20]]; [print("  UYARI", x) for x in u[:20]]
    if len(P) == 2:
        f = lambda K: sorted(tuple(map(str, x.values())) for x in K["Metin"])
        if f(P[0]) == f(P[1]): print("  HATA iki dosyanın puan ve notları birebir aynı; aynı dosya iki kez verilmiş olabilir"); kotu = True
    print("Sonuç:", "DÜZELTİN" if kotu else "puanla.py çalıştırılabilir"); return int(kotu)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) if len(sys.argv) in (2, 3) else __doc__)
