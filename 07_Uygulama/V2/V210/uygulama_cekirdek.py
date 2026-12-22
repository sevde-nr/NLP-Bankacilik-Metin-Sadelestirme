"""Uygulamanin arayuzden bagimsiz bolumu: kayitli ornekler ve sonucun okunur hale getirilmesi."""
import json, os, sys
from pathlib import Path

B = Path(__file__).resolve().parent
V2 = B.parent
os.environ.setdefault("HF_HOME", str(V2.parent.parent / "hf_cache"))
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

BASLIK = {"islem": "İşlem", "kosul": "Koşul", "sure": "Süre", "tutar_oran": "Tutar / oran", "yukumluluk": "Yükümlülük",
          "hak_yetki": "Hak / yetki", "kisitlama_yasak": "Kısıtlama / yasak", "sonuc": "Sonuç"}
KATEGORI = ("Belirtilmedi", "Bankacılık Hizmetleri", "Hesap ve Mevduat", "Konut Finansmanı", "Kredi Kartı", "Kredili Mevduat", "Taşıt Kredisi", "Tüketici Kredisi")
NEDEN = {
    "sayisal/yeni_sayi": "Sadeleştirilmiş metinde kaynakta olmayan bir sayı var", "sayisal/sayi_tekrari_farki": "Bir sayının geçiş adedi değişmiş",
    "sayisal/sayi_kaybi": "Kaynaktaki bir sayı sadeleştirilmiş metinde yok", "sayisal/birim_farki": "Bir sayının birimi değişmiş", "sayisal/sayi_yer_degisikligi": "Sayıların yeri değişmiş olabilir",
    "sayisal/yeni_hukuki_atif": "Sadeleştirilmiş metinde kaynakta olmayan bir mevzuat atfı var", "sayisal/gecersiz_kaynak": "Kaynakta çözümlenemeyen bir sayı var", "sayisal/gecersiz_tahmin": "Sadeleştirilmiş metinde çözümlenemeyen bir sayı var",
    "sayisal/celiskili_kaynak": "Kaynakta sayının rakamı ile yazısı uyuşmuyor", "sayisal/celiskili_tahmin": "Sadeleştirilmiş metinde sayının rakamı ile yazısı uyuşmuyor", "sayisal/belirsiz": "Sayı denetimi kesin sonuç vermedi",
    "hukuki/inceleme": "Hukuki ifadeleri orijinal metinle karşılaştırın", "hukuki/eksik": "Kaynaktaki bir hukuki ifade sadeleştirilmiş metinde bulunamadı",
    "hukuki/yeni": "Sadeleştirilmiş metinde kaynakta olmayan bir hukuki ifade var", "hukuki/celiski": "Hukuki ifadeler çelişiyor", "hukuki/mantiksal_baglac": "“ve / veya” ilişkisi değişmiş olabilir",
    "olumsuzluk/suphe": "Olumsuzluk değişmiş olabilir", "olumsuzluk/yon_degisimi": "Olumlu ve olumsuz anlam yer değiştirmiş",
    "taraf_kip/taraf_degisti": "Eylemi yapan taraf değişmiş olabilir", "taraf_kip/iyelik_degisti": "Hak veya borcun sahibi değişmiş olabilir", "taraf_kip/kip_degisti": "Zorunluluk, izin veya yasak değişmiş olabilir",
    "anlamsal/inceleme": "Anlamın tam olarak korunduğu doğrulanamadı", "anlamsal/celiski": "Anlam çelişkisi bulundu",
    "uretim/kesildi": "Üretim yarıda kaldı", "uretim/gecersiz_json": "Model çıktısının biçimi bozuk",
    "taraf_kip/yon_degisti": "Ödeme veya bildirimin yönü değişmiş olabilir", "denetlenemedi/taraf_kip": "Taraf ve kip denetimi yapılamadı", "denetlenemedi/anlamsal": "Anlam denetimi yapılamadı",
    "denetlenemedi/teknik_hata": "Denetim teknik hata nedeniyle tamamlanamadı", "dogrulama_tamamlanamadi": "Denetim tamamlanamadı", "metin/gecersiz": "Sadeleştirilmiş metin geçersiz",
    "hukuki/taraf_eylem": "Yükümlülük veya hak başka tarafa geçmiş olabilir", "hukuki/kaynak_kisi": "Kaynakta kişi ifadesi belirsiz", "hukuki/tahmin_kisi": "Sadeleştirilmiş metinde kişi ifadesi uyumsuz",
    "uretim/dongu": "Model aynı ifadeyi tekrarladı", "uretim/yabanci_yazi": "Sadeleştirilmiş metinde yabancı alfabeden karakter var", "uretim/uzunluk_disi": "Sadeleştirilmiş metnin uzunluğu kaynakla uyumsuz",
    "metin_sadelesmedi": "Metin kaynağa çok benziyor", "hatali_kritik_madde_atildi": "Hatalı görülen kritik bilgi maddeleri çıkarıldı",
    "guvenilir_model_adayi_yok": "Güvenilir bir sadeleştirme oluşturulamadı", "kritik_bilgi_kapsami_kanitlanamaz": "Kritik bilgilerin eksiksiz olduğu kanıtlanamaz",
    "dogrulayici_tum_anlam_hatalarini_yakalamaz": "Otomatik denetim bütün anlam hatalarını yakalamaz"}
# (gorunum turu, baslik)
DURUM = {"GECTI": ("success", "Metin sadeleştirme tamamlandı."),
         "UYARILI": ("warning", "Metinde kontrol edilmesi gereken noktalar bulundu."),
         "KALDI": ("error", "Bu metin için güvenilir bir sadeleştirme oluşturulamadı. Lütfen orijinal metni esas alın.")}
BILGI = "Bu içerik hukuki veya finansal danışmanlık niteliği taşımaz. Bilgileri orijinal metinden doğrulayınız."
EN_AZ, EN_COK = 20, 2000  # verideki en uzun metin yaklasik 1600 karakter; daha uzunu olculmedi


def neden(k):
    return NEDEN.get(k, k.replace("_", " ").replace("/", ": "))


def girdi_hatasi(m):
    n = len(m.strip())
    if n < EN_AZ:
        return f"En az {EN_AZ} karakterlik bir metin girin."
    if n > EN_COK:
        return f"Metin {n} karakter. En çok {EN_COK} karakter işlenir; metni maddelere bölün."
    return None


def _duz(x):
    return ", ".join(map(str, x.values())) if isinstance(x, dict) else str(x)


def gorunum(s):
    """Motor sonucundan kullaniciya gosterilecek alanlari secer. Karari degistirmez."""
    if s["otomatik_onay"]:
        raise ValueError("Motor otomatik onay veremez.")
    t, noktalar = s["inceleme_taslagi"], []
    if s["teknik_durum"] == "UYARILI":
        r = next(r for r in reversed(s["aday_raporlari"]) if r["yontem"] == s["yontem"])
        kodlar = r["uyarilar"] + (["denetlenemedi/teknik_hata"] if "teknik_hata" in r["denetlenmeyen"] else [])
        sayi = r["kontroller"].get("sayisal") or {}
        noktalar = list(dict.fromkeys(map(neden, kodlar)))
        noktalar += [f"{ad}: {', '.join(map(_duz, sayi[k]))}" for k, ad in (("eksik", "Yalnızca orijinal metinde geçen sayılar"), ("yeni", "Yalnızca sadeleştirilmiş metinde geçen sayılar")) if sayi.get(k)]
    return {"durum": DURUM[s["teknik_durum"]], "metin": t["sadelestirilmis_metin"] if t else None, "noktalar": noktalar,
            "kritik": [(BASLIK[b], [_duz(x) for x in t["kritik_bilgiler"][b]]) for b in BASLIK if t["kritik_bilgiler"].get(b)] if t else []}


def indirilecek(kaynak, g, kategori):
    """Ekrandaki sonucun duz metin hali."""
    b = [("Kategori", kategori), ("Orijinal metin", kaynak), ("Sadeleştirilmiş metin", g["metin"]),
         ("Kritik bilgiler", "\n".join(f"- {ad}: {m}" for ad, l in g["kritik"] for m in l)), ("Kontrol edilmesi gereken noktalar", "\n".join("- " + x for x in g["noktalar"]))]
    return "\n\n".join(f"{ad}\n{m}" for ad, m in b if m) + f"\n\n{BILGI}\n"


def ornekler():
    """{id: {"kategori", "sonuc"}}: nihai motorun kayitli val sonuclari. GPU gerektirmez."""
    if str(V2 / "V29/deneyler") not in sys.path:
        sys.path.append(str(V2 / "V29/deneyler"))
    import ortak as o
    if not (o.VERI / "val.jsonl").exists() or not (V2 / "V29/sonuclar/gpu_val").is_dir():
        return {}  # kisitli veri dosyalari herkese acik depoda yok
    oku = lambda p: json.loads(p.read_text(encoding="utf-8"))["sonuc"]
    C = {}
    for r in sorted(o.oku("val"), key=lambda r: r["id"]):
        k0 = B / f"sonuclar/kol_a/K0/{r['id']}.json"
        C[r["id"]] = {"kategori": r["kategori"], "sonuc": oku(k0 if k0.exists() else V2 / f"V29/sonuclar/gpu_val/{r['id']}.json")}
    return C
