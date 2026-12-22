"""Bankacilik metni sadelestirme uygulamasi (nihai motor).

  python V210_CALISTIR.py uygulama
Metin bilgisayardan disari gonderilmez ve diske kaydedilmez.
"""
import logging, re, sys, threading
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import streamlit as st
import uygulama_cekirdek as c

# 24x24 cizgi ikonlari; dis kaynak kullanilmaz.
IKON = {
    "banka": "M3 10l9-6 9 6zM5.5 10v8M10 10v8M14 10v8M18.5 10v8M3 20.5h18",
    "analiz": "M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13zM15.3 15.3L21 21M8 9h5M8 12h3.5",
    "sade": "M4 6h16M4 12h9M4 18h6M17 11l1.4 3.6L22 16l-3.6 1.4L17 21l-1.4-3.6L12 16l3.6-1.4z",
    "liste": "M9 3.5h6v3H9zM9 5H5.5v16h13V5H15M9 11.5h6M9 15.5h4",
    "belge": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    "uyari": "M12 4l9 16H3zM12 10v4.5M12 17v.4",
    "bilgi": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 11v5.5M12 7.6v.4",
    "islem": "M4 8h15M15 4l4 4-4 4M20 16H5M9 12l-4 4 4 4",
    "kosul": "M6 3v18M6 8h7a5 5 0 0 1 5 5v3M14.5 13l3.5 3.5 3.5-3.5",
    "sure": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5.2l3.2 2",
    "tutar_oran": "M19 5L5 19M7.5 10a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5zM16.5 19a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z",
    "yukumluluk": "M4 4h16v16H4zM8 12.2l3 3 5-6",
    "hak_yetki": "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM8.5 12l2.6 2.6 4.4-5",
    "kisitlama_yasak": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM5.7 5.7l12.6 12.6",
    "sonuc": "M6 21V4M6 4h12l-2.5 4 2.5 4H6",
}

STIL = """
:root{--lacivert:#0B2545;--petrol:#0E6E83;--turkuaz:#2CC4B5;--cizgi:#D9E2EA;--yazi:#1B2B3C;--ikincil:#4C5F72;--kenar:max(2rem,calc((100vw - 1560px)/2));--golge:0 1px 2px rgba(11,37,69,.06),0 6px 18px rgba(11,37,69,.08)}
.block-container{max-width:100%!important;padding:0 var(--kenar) 2rem!important}
[data-testid="stMain"]{overflow-x:hidden}
[data-testid="stHeader"]{background:transparent}
[data-testid="stHeader"] button,[data-testid="stHeader"] svg{color:#fff!important}
.ik{display:inline-block;flex:none;width:1.4rem;height:1.4rem;background:currentColor;-webkit-mask:var(--ik) center/contain no-repeat;mask:var(--ik) center/contain no-repeat}

.st-key-serit{margin:0 calc(-1*var(--kenar));width:calc(100% + 2*var(--kenar))!important;max-width:none!important}
.serit{display:flex;align-items:center;gap:1.25rem;padding:1.9rem var(--kenar);color:#fff;background:linear-gradient(100deg,#0B2545 0%,#0C3358 60%,#0E5A75 100%);border-bottom:4px solid var(--turkuaz)}
.serit .logo{display:grid;place-items:center;flex:none;width:3.75rem;height:3.75rem;border-radius:14px;background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.22);color:#7FE3D8}
.serit .logo .ik{width:2.2rem;height:2.2rem}
.serit h1{margin:0;padding:0;font-size:1.85rem;line-height:1.2;font-weight:700;color:#fff}
.serit p{margin:.35rem 0 0;font-size:1.02rem;color:#D6E4EE}

.ozellik{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;margin-top:.25rem}
.ozellik div.k{display:flex;align-items:center;gap:.9rem;padding:.95rem 1.1rem;background:#fff;border:1px solid var(--cizgi);border-radius:12px;box-shadow:var(--golge)}
.ozellik .im{display:grid;place-items:center;flex:none;width:2.6rem;height:2.6rem;border-radius:10px}
.ozellik b{display:block;font-size:1rem;color:var(--lacivert)}
.ozellik span.a{display:block;font-size:.88rem;line-height:1.4;color:var(--ikincil)}

[data-testid="stTabs"] [role="tablist"]{gap:.5rem;padding:.35rem;background:#E3EAF0;border-radius:12px;width:fit-content;max-width:100%;border:0;box-shadow:none}
[data-testid="stTabs"] [role="tab"]{height:auto;margin:0;padding:.6rem 1.35rem;border-radius:9px;border:0;color:#33475B;transition:background .15s}
[data-testid="stTabs"] [role="tab"] p{font-size:1rem;font-weight:600}
[data-testid="stTabs"] [role="tab"]:hover{background:#F3F6F9;color:var(--lacivert)}
[data-testid="stTabs"] [role="tab"][aria-selected="true"]{background:var(--lacivert);color:#fff}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p{color:#fff}
[data-testid="stTabs"] [data-baseweb="tab-highlight"],[data-testid="stTabs"] [data-baseweb="tab-border"],[data-testid="stTabs"] .react-aria-SelectionIndicator{display:none}

.stButton button,.stDownloadButton button{min-height:2.9rem;padding:.55rem 1.6rem;border-radius:10px;font-weight:600}
.stButton button[kind="primary"]{background:var(--petrol);border-color:var(--petrol);box-shadow:0 3px 10px rgba(14,110,131,.28)}
.stButton button[kind="primary"]:hover{background:#0A5566;border-color:#0A5566}
.stDownloadButton button{background:#fff;color:var(--petrol);border:1.5px solid var(--petrol)}
.stDownloadButton button:hover{background:#E4F4F5;color:#0A5566;border-color:#0A5566}
.stButton button p,.stDownloadButton button p{font-weight:600}

[class*="st-key-kart_"]{gap:0!important;background:#fff;border:1px solid var(--cizgi)!important;border-radius:14px!important;box-shadow:var(--golge);overflow:hidden;padding:0!important}
[class*="st-key-kart_giris"]{gap:1rem!important;padding:1.35rem 1.5rem 1.5rem!important}
[class*="st-key-bas_"]{padding:.8rem 1.35rem;border-bottom:1px solid rgba(11,37,69,.08)}
[class*="st-key-bas_"] h3{display:flex;align-items:center;gap:.65rem;margin:0;padding:0;font-size:1.08rem!important;font-weight:700;color:var(--lacivert)}
[class*="st-key-bas_"] h3::before{content:"";flex:none;width:1.35rem;height:1.35rem;background:var(--petrol);-webkit-mask:var(--ik) center/contain no-repeat;mask:var(--ik) center/contain no-repeat}
[class*="st-key-bas_orijinal"]{background:#DCEBFA;--ik:var(--ik-belge)}
[class*="st-key-bas_sade"]{background:#D3F3EF;--ik:var(--ik-sade)}
[class*="st-key-bas_nokta"]{background:#FFF1D0;--ik:var(--ik-uyari)}
[class*="st-key-bas_nokta"] h3::before{background:#8A5A00}
[class*="st-key-bas_kritik"]{background:linear-gradient(90deg,var(--lacivert),var(--petrol));--ik:var(--ik-liste)}
[class*="st-key-bas_kritik"] h3{color:#fff}
[class*="st-key-bas_kritik"] h3::before{background:#7FE3D8}
[class*="st-key-ic_"]{padding:1.1rem 1.35rem 1.25rem}
[class*="st-key-ic_"] [data-testid="stText"]{font-size:1rem;line-height:1.7;color:var(--yazi)}
[class*="st-key-ic_"] li{line-height:1.6;color:var(--yazi)}
[class*="st-key-ic_"] ul{margin-bottom:0}
[class*="st-key-ic_kritik"]{padding-top:.35rem;padding-bottom:.5rem;gap:0!important}
[class*="st-key-satir_"]{padding:.8rem 0;border-bottom:1px solid #E8EEF3}
[class*="st-key-ic_kritik"]>div:last-child [class*="st-key-satir_"]{border-bottom:0}
.kategori{display:flex;align-items:center;gap:.7rem;font-weight:600;color:var(--lacivert)}
.kategori .im{display:grid;place-items:center;flex:none;width:2.2rem;height:2.2rem;border-radius:9px;background:#E0F4F3;color:var(--petrol)}
.kategori .ik{width:1.25rem;height:1.25rem}

:is([class*="st-key-bas_"],[class*="st-key-ic_"],[class*="st-key-not_"]){flex-shrink:0}
:is([class*="st-key-bas_"],[class*="st-key-ic_"],[class*="st-key-not_"]) [data-testid="stMarkdownContainer"]{margin-bottom:0!important}
[class*="st-key-not_"] [data-testid="stCaptionContainer"]{opacity:1;color:#33475B;margin-bottom:0!important}
[class*="st-key-not_"]{padding:.8rem 1.1rem;background:#E9EFF5;border-left:4px solid var(--petrol);border-radius:8px}
[class*="st-key-not_"] p{margin:0;font-size:.94rem;color:#33475B}

@media (max-width:760px){
:root{--kenar:1rem}
.serit{gap:.9rem;padding-top:2.6rem;padding-bottom:1.2rem}
.serit .logo{width:3rem;height:3rem}.serit .logo .ik{width:1.75rem;height:1.75rem}
.serit h1{font-size:1.3rem}.serit p{font-size:.92rem}
.ozellik{grid-template-columns:1fr;gap:.6rem}.ozellik div.k{padding:.65rem .85rem}
[data-testid="stTabs"] [role="tablist"]{width:100%}
[data-testid="stTabs"] [role="tab"]{flex:1;justify-content:center;padding:.6rem .5rem}
[data-testid="stTabs"] [role="tab"] p{font-size:.92rem}
[class*="st-key-kart_giris"]{padding:1rem!important}
[class*="st-key-ic_"],[class*="st-key-bas_"]{padding-left:1rem;padding-right:1rem}
[class*="st-key-satir_"] [data-testid="stHorizontalBlock"]{gap:.4rem}
.stButton button,.stDownloadButton button{width:100%}
}
"""


def ikon_url(ad):
    return "url(\"data:image/svg+xml," + quote(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='#000' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'><path d='{IKON[ad]}'/></svg>") + "\")"


def ikon(ad):
    return f'<span class="ik" style="--ik:var(--ik-{ad})" aria-hidden="true"></span>'


st.set_page_config(page_title="Bankacılık Metni Sadeleştirme", page_icon=":material/account_balance:", layout="wide", initial_sidebar_state="collapsed")
st.html("<style>:root{" + ";".join(f"--ik-{a}:{ikon_url(a)}" for a in IKON) + "}" + STIL + "</style>")


@st.cache_resource(show_spinner="Uygulama hazırlanıyor…")
def motor():
    import nihai_motor
    return nihai_motor.yukle(), threading.Lock()


@st.cache_data(show_spinner=False)
def kayitli():
    return c.ornekler()


def duz(m):
    """Sozlesme metnindeki isaretler bicim komutu sayilmasin."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|$~:<>])", r"\\\1", m)


def liste(maddeler):
    st.markdown("\n".join(f"- {duz(m)}" for m in maddeler))


def ornek_adi(kayit):
    return f"{kayit['kategori']}: {kayit['sonuc']['kaynak_metin'].strip()[:70]}…"


def kart(tur, baslik, sekme, **k):
    """Renkli baslik seritli kart; govdesini dondurur."""
    dis = st.container(border=True, key=f"kart_{tur}_{sekme}", **k)
    with dis.container(key=f"bas_{tur}_{sekme}"):
        st.subheader(baslik, anchor=False)
    return dis.container(key=f"ic_{tur}_{sekme}")


def goster(kaynak, sonuc, kategori, sekme):
    g = c.gorunum(sonuc)
    tur, mesaj = g["durum"]
    getattr(st, tur)(mesaj)

    if g["metin"]:
        sol, sag = st.columns(2)
        with sol, kart("orijinal", "Orijinal metin", sekme, height="stretch"):
            st.text(kaynak)
        with sag, kart("sade", "Sadeleştirilmiş metin", sekme, height="stretch"):
            st.text(g["metin"])
    else:
        with kart("orijinal", "Orijinal metin", sekme):
            st.text(kaynak)

    if g["noktalar"]:
        with kart("nokta", "Kontrol edilmesi gereken noktalar", sekme):
            liste(g["noktalar"])

    if g["kritik"]:
        kod = {ad: k for k, ad in c.BASLIK.items()}
        with kart("kritik", "Kritik bilgiler", sekme):
            for baslik, maddeler in g["kritik"]:
                with st.container(key=f"satir_{kod[baslik]}_{sekme}"):
                    a, b = st.columns([1, 4])
                    a.html(f'<div class="kategori"><span class="im">{ikon(kod[baslik])}</span>{baslik}</div>')
                    with b:
                        liste(maddeler)

    if g["metin"]:
        st.download_button("Sonucu indir", c.indirilecek(kaynak, g, kategori), "sadelestirilmis_metin.txt", "text/plain", key=f"indir_{sekme}", icon=":material/download:")


with st.container(key="serit"):
    st.html(f'<div class="serit"><span class="logo">{ikon("banka")}</span><div><h1>Bankacılık Metni Sadeleştirme</h1><p>Sözleşme metinlerini daha anlaşılır bir Türkçeye dönüştürün.</p></div></div>')

OZELLIK = (("analiz", "Metin analizi", "Sayı, taraf ve hukuki ifadeleri inceler.", "#DCEBFA", "#0B2545"),
           ("sade", "Sadeleştirme", "Karmaşık cümleleri sade bir dille yazar.", "#D3F3EF", "#0A5566"),
           ("liste", "Kritik bilgi çıkarımı", "Koşul, süre, tutar ve yükümlülükleri listeler.", "#E1EEF2", "#0E6E83"))
st.html('<div class="ozellik">' + "".join(f'<div class="k"><span class="im" style="background:{z};color:{r}">{ikon(i)}</span><div><b>{b}</b><span class="a">{a}</span></div></div>' for i, b, a, z, r in OZELLIK) + "</div>")

yeni, ornek = st.tabs(["Yeni metin", "Hazır örnek metinler"])

with yeni:
    with st.container(border=True, key="kart_giris_yeni"):
        metin = st.text_area("Bankacılık metni", height=210, placeholder="Sadeleştirmek istediğiniz metni buraya yapıştırın.", key="metin")
        a, b = st.columns([3, 1], vertical_alignment="bottom")
        kategori = a.selectbox("Kategori (isteğe bağlı)", c.KATEGORI, key="kategori")
        calistir = b.button("Sadeleştir", type="primary", key="calistir", icon=":material/auto_awesome:", width="stretch")
    if calistir:
        st.session_state.pop("sonuc", None)
        hata = c.girdi_hatasi(metin)
        if hata:
            st.error(hata)
        else:
            try:
                import nihai_motor
                uret, kilit = motor()
                with st.spinner("Metin sadeleştiriliyor. Bu işlem birkaç dakika sürebilir."), kilit:
                    st.session_state["sonuc"] = (metin, nihai_motor.sadelestir(metin, uret), kategori)
            except Exception:
                logging.exception("Sadelestirme hatasi")  # ayrinti yalniz terminalde
                st.error("Metin işlenemedi. Lütfen yeniden deneyin.")
    if "sonuc" in st.session_state:
        goster(*st.session_state["sonuc"], "yeni")

with ornek:
    K = kayitli()
    if not K:
        st.info("Hazır örnek metinler bu kurulumda bulunmuyor.")
    with st.container(border=True, key="kart_giris_ornek"):
        no = st.selectbox("Örnek metin", list(K), format_func=lambda i: ornek_adi(K[i]), index=None, placeholder="Bir örnek seçin", key="kayit")
    if no is not None:
        goster(K[no]["sonuc"]["kaynak_metin"], K[no]["sonuc"], K[no]["kategori"], "ornek")

with st.container(key="not_alt"):
    st.caption(c.BILGI)
