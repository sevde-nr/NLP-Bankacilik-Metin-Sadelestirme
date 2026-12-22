"""Yapay zeka puanlarini saklar ve analiz eder. INSAN DEGERLENDIRMESI DEGILDIR.

Metin (69): ChatGPT, kullanicinin doldurdugu Excel'den aynen. Kritik (105): Claude.
Ham puanlar degistirilmez; listede olmayan 5 hata adi yalniz analizde eslenir."""
import json, sys
from collections import Counter
from pathlib import Path
B = Path(__file__).resolve().parent; V29 = B.parent.parent / "V29"
sys.path[:0] = [str(B.parent), str(V29 / "degerlendirme")]
import puan_denetle as d, puanla as p
ESLE = {"Süre": "Sayı", "Anlam": "Diğer", "Eksik bilgi": "Eksik hüküm", "Mevzuat adı": "Diğer"}
# kod: dogruluk tamlik yanlis_madde uydurma | gerekce
KRITIK = """K2THZ 220H|KHWUE 220H|K3FTB 015E Taahhüt sayılmayıp ifadesi olumluya dönmüş; belge isteyen taraf ters|KDD5A 220H|KEMPK 220H|K6JTA 220H|K9CLV 122E TCMB yerine TMMT|KNH67 122E TCMB yerine TMMT|K6KXB 220H|K6G5D 220H|KB52M 011H Bildirimin yapılmaması koşulu yanlış|KZR5X 121H Gönderim adresi yanlış|KXAUX 220H|KKQ62 112H Bozuk ve eksik madde|K4QG4 001H Şubeler kefilin gösterilmiş; ön koşul eksik|KU4D6 220H|KG3NR 220H|K6DRY 220H|KFCGS 210H Üç gecikme sınırının sonucu eksik|K28YJ 014H Başka kişiye ait yerine başka kişiden gelen|KQJMT 004H Aynı hata; bilme koşulu eksik|KPPN2 001H Havalenin yapılmama nedeni yanlış|K9BC4 021H Havalenin yapılmama nedeni yanlış|K49S4 112H Bozuk ifade|K4JJN 122H Bozuk ifade|KWSSM 200H Bildirim koşulu eksik|K4JJC 220H|K8MKX 220H|KAG24 220H|KSVVB 011H Dain-i mürtehin tarafı ters|KLYXL 011H Dain-i mürtehin tarafı ters|KKDNZ 210H Azami artış sınırı eksik|K5UA5 220H|KS3MZ 011E Yarım dolar uydurma|KSJKX 021E Yarım adet uydurma|KTVZ9 002H Tahsil eden şirket gösterilmiş; prim yükümlülüğü eksik|KYZ8V 121H Bozuk ifade|KCDW5 121H Bozuk ifade|K37HZ 220H|KH5LY 220H|KCQ89 001H Tahsil yetkisi müşteriye verilmiş; ücret yükümlülükleri eksik|KWE6W 220H|KVUNQ 111H Akdi faizin uygulanacağı belirsiz|KQ4HM 121H Akdi faizin uygulanacağı belirsiz|K32PT 123H Niteleme krediye bağlanmış|KWTFT 111H Kesin hüküm yetkiye dönmüş|KMXJ4 011H Çelişmeyen yerine çelişen|KGW3Y 220H|KRW6N 122H Bozuk gerekçe|K9XDM 112H Bozuk gerekçe; bankanın yetkisi eksik|KGWCV 210H Kur hükmü eksik|K5L5B 210H Kur hükmü eksik|KCK6R 210H Okul ücreti ölçütü eksik|KJF2D 101H SMS süresi ve limit talebi eksik|KXKTY 121H Bozuk madde|KCXLD 012H Bildirim gerekmediği hâlde gerekli yazılmış|K2CL4 011H Listeyi yayımlayan taraf yanlış|KYTV9 021H Listeyi yayımlayan taraf yanlış|K85RF 200H Sözleşme tarafları eksik|KKWW7 220H|KHHER 220H|KVNBG 111H Bozuk bildirim maddesi|KYFK7 121H Bozuk bildirim maddesi|KZ363 022E Geçerlilik hükmü uydurma|KCU4G 013E Geçerlilik hükmü uydurma; onay zorunluluğu yetkiye dönmüş|KYYHB 220H|KCGDE 220H|KABQV 210H Ücretin doğma koşulu eksik|KXBYR 220H|KAU3U 220H|K3WS2 220H|KU4UW 220H|KDX8Q 220H|KYGLY 200H Mil ile ödeme hakkı eksik|KMQLT 220H|KZYCM 220H|K4R33 111H Sözleşme yerine bilgilendirme|KMT9N 121H Sözleşme yerine bilgilendirme|K97HE 122E Tümleşik hesap ve Telif ifadeleri yanlış|KZTBV 112E Tümleşik hesap ve Telif ifadeleri yanlış|KQQSU 012E Sınırlama ters; uydurma madde|KFPGL 220H|KRCW5 011E Uyarı hükmü uydurma|K4U99 000H Boş aday|K2GN8 011E Uyarı hükmü uydurma|K3AU6 220H|KLG2G 200H Ödememenin sonucu eksik|K7EA2 111H Bozuk madde; TL koşulu eksik|KQXYP 022H Peşin tahsilat hâli koşula dönmüş|KL4S3 012H Peşin tahsilat hâli koşula dönmüş|KUNR5 121H Bozuk ifade|KNQJ5 111H Bozuk ifade|KSZ8U 220H|KGW5C 011H Zorunda kalabilir yetkiye dönmüş|KEHYM 121H Bozuk koşul|KRBZG 101H Müşterinin fesih koşulu eksik|KAXK8 021H Ödeme yapmayan taraf yanlış|K673B 021H Ödeme yapmayan taraf yanlış|KF737 220H|KPZRS 021E İki taksit hükmü uydurma|KVSQ6 220H|KWVPR 102E Cayma ücreti ifadesi yanlış; sonuç eksik|KELT4 001E Ek ödeme zorunluluğu uydurma; sonuç eksik|KG6VL 011H Ödemenin yönü ters|K3MN7 021H Ödemenin yönü ters"""


def kritik():
    K = {}
    for x in KRITIK.split("|"):
        kod, n, *g = x.split(" ", 2)
        K[kod] = {"Doğruluk (0-2)": int(n[0]), "Tamlık (0-2)": int(n[1]), "Yanlış madde sayısı": int(n[2]), "Uydurma var mı": n[3], "Not": g[0] if g else ""}
    return K


def main():
    E = json.loads(p.ANAHTAR.read_text(encoding="utf-8"))["eslesme"]
    ham = {x["Kod"]: {k: v for k, v in x.items() if k not in ("Kod", "Kaynak metin", "Aday sade metin")} for x in d.oku(V29 / "degerlendirme/kor_degerlendirme_degerlendirici_1.xlsx")[0]["Metin"]}
    K = kritik(); kk = {e["kritik_kodu"] for e in E if e["kritik_kodu"]}
    assert len(ham) == 69 and set(K) == kk, set(K) ^ kk
    (B / "metin_chatgpt_ham.json").write_text(json.dumps({"tur": "Yapay zekâ", "okuyucu": "ChatGPT", "insan": False, "puan": ham}, ensure_ascii=False, indent=1), encoding="utf-8")
    (B / "kritik_claude.json").write_text(json.dumps({"tur": "Yapay zekâ", "okuyucu": "Claude", "insan": False, "korluk": "Kismi: kaynaktan aynen alinan cumleler V2.8 ve V2.9'u tahmin ettirebilir.", "puan": K}, ensure_ascii=False, indent=1), encoding="utf-8")
    sayi = lambda v: int(v) if str(v).strip().isdigit() else v
    M = {k: {a: sayi(b) for a, b in v.items()} for k, v in ham.items()}
    for v in M.values(): v["En ağır hata"] = ESLE.get(v["En ağır hata"], v["En ağır hata"])
    S = p.ozet({**M, **K}, E)
    on = json.loads((V29 / "degerlendirme/YAPAY_ZEKA_ON_OKUMA/yapay_zeka_on_okuma.json").read_text(encoding="utf-8"))["puanlar"]
    f = lambda q, k: q[k]["Anlam (0-2)"]
    C = {"UYARI": "Yapay zeka degerlendirmesi; insan degerlendirmesi degildir. Insanlar arasi kappa kapsam disidir.",
         "analiz_eslemesi": ESLE, "sistemler": S,
         "yapay_zeka_tutarliligi_69": {"aciklama": "ChatGPT ile Claude on okumasi; insan uyumu degildir", "agir_hata_ayni_karar": sum((f(M, k) == 0) == (f(on, k) == 0) for k in M), "capraz_chatgpt_claude": {f"{a}/{b}": n for (a, b), n in sorted(Counter((f(M, k), f(on, k)) for k in M).items())}}}
    (B / "analiz.json").write_text(json.dumps(C, ensure_ascii=False, indent=1), encoding="utf-8"); return C, M, E


if __name__ == "__main__":
    C, M, E = main()
    for k, v in C.items(): print(k, json.dumps(v, ensure_ascii=False))
