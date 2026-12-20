"""Kitabın PDF, EPUB ve GitHub Pages (MkDocs Material) sürümlerini üretir.

Kaynak olarak yalnızca ../kitap/ altındaki derlenmiş bölümleri OKUR;
kaynak/, kod/, araclar/ ve kitap/ klasörlerinde hiçbir şeyi değiştirmez.
Bütün çıktılar bu klasörün içine yazılır:

    _uretim/   ara dosyalar (PDF HTML'i, EPUB HTML'i, site Markdown'ı)
    cikti/     sonuç: PDF, EPUB ve site/

Kullanım (yayin/ klasöründe):
    uv run python uret.py            # hepsi: pdf, epub, site
    uv run python uret.py pdf
    uv run python uret.py epub
    uv run python uret.py site       # PDF/EPUB üretilmişse indirme bağlantısı ekler
    uv run python uret.py kapak      # kapak PNG'lerini Chromium ile yeniden çizer

İsteğe bağlı ortam değişkenleri (GitHub Actions bunları kendisi doldurur):
    SITE_URL   sitenin adresi, ör. https://kullanici.github.io/depo/
    REPO_URL   deponun adresi, ör. https://github.com/kullanici/depo
    REPO_DALI  kod bağlantıları için dal adı (varsayılan: main)
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path

KOK = Path(__file__).resolve().parent
PROJE = KOK.parent
KITAP = PROJE / "kitap"
VARLIK = KOK / "varliklar"
FONTLAR = VARLIK / "fontlar"
STIL = KOK / "stiller"
TEMA = KOK / "tema"
SABLON = KOK / "sablonlar"
URETIM = KOK / "_uretim"
CIKTI = KOK / "cikti"

BASLIK = "Sıfırdan Uzmanlığa LangGraph ve Temporal"
ALT_BASLIK = "Python bilmeden başlayıp dayanıklı yapay zekâ ajanları kurmaya"
DOSYA_ADI = "sifirdan-uzmanliga-langgraph-ve-temporal"

SITE_URL = os.environ.get("SITE_URL", "").strip()
if SITE_URL and not SITE_URL.endswith("/"):
    SITE_URL += "/"
REPO_URL = os.environ.get("REPO_URL", "").strip().rstrip("/")
REPO_DALI = os.environ.get("REPO_DALI", "").strip() or "main"

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
         "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


# ---------------------------------------------------------------------------
# Kitabın yapısı
# ---------------------------------------------------------------------------

@dataclass
class Bolum:
    sira: int
    ad: str          # dosya kökü, ör. "12-ilk-graf"
    baslik: str      # "Bölüm 12: İlk Grafınız"
    no: str | None   # "Bölüm 12", "Ek A" ya da None (Önsöz)
    kisa: str        # "İlk Grafınız"
    govde: str       # H1 satırı çıkarılmış Markdown

    @property
    def kisa_no(self) -> str:
        """İçindekiler için kısa numara: '12' ya da 'A'."""
        return self.no.split()[-1] if self.no else ""


@dataclass
class Kisim:
    yol: str
    no: str
    ad: str
    aralik: str
    ozet: str
    gorsel: str
    ilk: int
    son: int
    bolumler: list[Bolum] = field(default_factory=list)

    @property
    def etiket(self) -> str:
        return f"Kısım {self.no}" if self.no else self.ad

    @property
    def tam_ad(self) -> str:
        return f"Kısım {self.no}: {self.ad}" if self.no else self.ad


# Kısım adları ve özetleri Önsöz'deki tablodan alınmıştır.
KISIMLAR = [
    Kisim("python", "I", "Python Temelleri", "Bölüm 1–10",
          "Sıfırdan Python; LangGraph ve Temporal'ın ihtiyaç duyduğu ileri konular dahil.",
          "kisim-1.svg", 1, 10),
    Kisim("langgraph", "II", "LangGraph", "Bölüm 11–20",
          "Grafik tabanlı yapay zekâ ajanları kurmak, test etmek, izlemek.",
          "kisim-2.svg", 11, 20),
    Kisim("temporal", "III", "Temporal", "Bölüm 21–26",
          "Dayanıklı iş akışları yazmak, test etmek.",
          "kisim-3.svg", 21, 26),
    Kisim("birlikte", "IV", "Birlikte", "Bölüm 27–29",
          "İkisini birleştirmek, bitirme projesi, üretime çıkış.",
          "kisim-4.svg", 27, 29),
    Kisim("ekler", "", "Ekler", "Ek A–C",
          "Terimler sözlüğü, sık karşılaşılan sorunlar için sorun giderme rehberi "
          "ve öğrenmeye devam etmek için kaynaklar.",
          "kisim-ekler.svg", 30, 32),
]

BASLIK_DESENI = re.compile(r"^(Bölüm \d+|Ek [A-Z]): (.+)$")


def bolumleri_oku() -> tuple[Bolum, list[Kisim]]:
    dosyalar = sorted(KITAP.glob("[0-9][0-9]-*.md"))
    if not dosyalar:
        sys.exit(f"Bölüm bulunamadı: {KITAP} (önce araclar/derle.py çalıştırılmalı)")
    bolumler = []
    for d in dosyalar:
        metin = d.read_text(encoding="utf-8")
        satirlar = metin.splitlines()
        i = next(i for i, s in enumerate(satirlar) if s.startswith("# "))
        baslik = satirlar[i][2:].strip()
        govde = "\n".join(satirlar[:i] + satirlar[i + 1:]).strip() + "\n"
        m = BASLIK_DESENI.match(baslik)
        no, kisa = (m.group(1), m.group(2)) if m else (None, baslik)
        bolumler.append(Bolum(int(d.name[:2]), d.stem, baslik, no, kisa, govde))
    onsoz = bolumler[0]
    kisimlar = [replace(k, bolumler=[]) for k in KISIMLAR]
    for b in bolumler[1:]:
        kisim = next((k for k in kisimlar if k.ilk <= b.sira <= k.son), None)
        if kisim is None:
            sys.exit(f"{b.ad} hiçbir kısma ait değil; KISIMLAR listesini güncelleyin.")
        kisim.bolumler.append(b)
    return onsoz, kisimlar


def tarih_metni() -> str:
    bugun = date.today()
    return f"{bugun.day} {AYLAR[bugun.month - 1]} {bugun.year}"


def boyut_metni(yol: Path) -> str:
    mb = yol.stat().st_size / 1024 / 1024
    return f"{mb:.1f} MB".replace(".", ",")


# ---------------------------------------------------------------------------
# Ortak Markdown dönüşümleri
# ---------------------------------------------------------------------------

SATIR_ICI_KOD = re.compile(r"(`+)(.+?)\1")
ACILI_AYRAC = re.compile(r"<(?!https?://|mailto:)(/?[A-Za-zÇĞİÖŞÜçğıöşü][^<>\n]*)>")
HTML_ETIKETLERI = {"br", "sup", "sub", "kbd", "em", "strong", "b", "i", "code", "a", "span",
                   "div", "details", "summary", "small", "img", "p", "ul", "ol", "li"}
kacirilanlar: set[str] = set()
PARAGRAF_NUMARASI = re.compile(r"^(\d+)\. (?=(?:ve \d+\. )?bölüm)")
duzeltilen_numaralar = 0


def _kacir(parca: str) -> str:
    def degis(m: re.Match) -> str:
        etiket = m.group(1).lstrip("/").split()[0].lower()
        if etiket in HTML_ETIKETLERI:
            return m.group(0)
        kacirilanlar.add(m.group(0))
        return "&lt;" + m.group(1) + "&gt;"
    return ACILI_AYRAC.sub(degis, parca)


def acili_ayraclari_kacir(metin: str) -> str:
    """Kod dışındaki '<ad soyad>' gibi metinleri HTML etiketi sanılmasın diye kaçırır;
    '5. bölümde' ile başlayan paragrafların liste sanılmasını önler."""
    sonuc, blokta = [], False
    for satir in metin.splitlines():
        if satir.lstrip().startswith("```"):
            blokta = not blokta
            sonuc.append(satir)
            continue
        if blokta:
            sonuc.append(satir)
            continue
        parcalar, son = [], 0
        for m in SATIR_ICI_KOD.finditer(satir):
            parcalar.append(_kacir(satir[son:m.start()]))
            parcalar.append(m.group(0))
            son = m.end()
        parcalar.append(_kacir(satir[son:]))
        satir = "".join(parcalar)
        # "5. bölümde ..." diye başlayan paragraf numaralı liste sanılmasın
        satir, n = PARAGRAF_NUMARASI.subn(r"\1\\. ", satir)
        global duzeltilen_numaralar
        duzeltilen_numaralar += n
        sonuc.append(satir)
    return "\n".join(sonuc) + "\n"


DOSYA_ETIKETI = re.compile(r"^\*\*Dosya:\*\* `([^`]+)`( \(parça\))?\s*$")
CIKTI_ETIKETI = re.compile(r"^\*(Çıktı|Örnek çıktı)(?: \((.+)\))?:\*\s*$")


@dataclass
class KodBlogu:
    dil: str
    kod: str
    dosya: str | None = None
    parca: bool = False
    cikti: bool = False
    cikti_baslik: str = ""
    aciklama: str | None = None


def bloklari_ayikla(metin: str) -> tuple[str, list[KodBlogu]]:
    """Çitli kod bloklarını (üstlerindeki 'Dosya:' / 'Çıktı:' etiketiyle birlikte)
    metinden çıkarır, yerlerine KODBLOKU<n>SONU yer tutucusunu koyar."""
    satirlar = metin.splitlines()
    cikis: list[str] = []
    bloklar: list[KodBlogu] = []
    i = 0
    while i < len(satirlar):
        s = satirlar[i]
        if not s.lstrip().startswith("```"):
            cikis.append(s)
            i += 1
            continue
        girinti = len(s) - len(s.lstrip())
        dil = s.strip()[3:].strip() or "text"
        j, kod = i + 1, []
        while j < len(satirlar) and satirlar[j].strip() != "```":
            ham = satirlar[j]
            kod.append(ham[girinti:] if not ham[:girinti].strip() else ham.lstrip())
            j += 1
        blok = KodBlogu(dil, "\n".join(kod))
        k = len(cikis) - 1
        while k >= 0 and not cikis[k].strip():
            k -= 1
        if k >= 0 and len(cikis) - k <= 2:
            onceki = cikis[k].strip()
            if m := DOSYA_ETIKETI.match(onceki):
                blok.dosya, blok.parca = m.group(1), bool(m.group(2))
                del cikis[k:]
            elif m := CIKTI_ETIKETI.match(onceki):
                blok.cikti, blok.cikti_baslik, blok.aciklama = True, m.group(1), m.group(2)
                del cikis[k:]
        yer_tutucu = " " * girinti + f"KODBLOKU{len(bloklar)}SONU"
        if girinti:
            cikis.append(yer_tutucu)  # liste maddesinin içinde kalsın
        else:
            cikis.extend(["", yer_tutucu, ""])
        bloklar.append(blok)
        i = j + 1
    return "\n".join(cikis) + "\n", bloklar


def kod_baglantisi(yol: str) -> str | None:
    if REPO_URL and yol.startswith("kod/"):
        return f"{REPO_URL}/blob/{REPO_DALI}/{yol}"
    return None


def markdown_html(metin: str) -> str:
    import markdown

    md = markdown.Markdown(extensions=["tables", "sane_lists", "toc"],
                           extension_configs={"toc": {"permalink": False}})
    return md.convert(metin)


RESIM = re.compile(r'<p><img alt="([^"]*)" src="resimler/([^"]+)" ?/?></p>')


def resimleri_isaretle(govde: str) -> str:
    """Tek başına duran görselleri altyazılı şekillere çevirir; yolu kitap/resimler'e bağlar."""
    def degis(m: re.Match) -> str:
        alt, ad = m.groups()
        return (f'<figure class="resim"><img src="{(KITAP / "resimler" / ad).as_posix()}" alt="{alt}" />'
                f"<figcaption>{alt}</figcaption></figure>")
    return RESIM.sub(degis, govde)


def yer_tutuculari_doldur(govde: str, bloklar: list[KodBlogu], cizici) -> str:
    def degis(m: re.Match) -> str:
        return cizici(bloklar[int(m.group(1))])
    govde = re.sub(r"<p>KODBLOKU(\d+)SONU</p>", degis, govde)
    return re.sub(r"KODBLOKU(\d+)SONU", degis, govde)


KUTU_TURLERI = {"Not": "not", "İpucu": "ipucu", "Dikkat": "dikkat", "Önemli": "onemli"}


def kutulari_isaretle(govde: str) -> str:
    """'> **Not:** ...' alıntılarını renkli kutulara çevirir; diğer alıntılar kalır."""
    def degis(m: re.Match) -> str:
        ic = m.group(1)
        t = re.match(r"\s*<p><strong>(Not|İpucu|Dikkat|Önemli)", ic)
        if not t:
            return m.group(0)
        return f'<div class="kutu kutu-{KUTU_TURLERI[t.group(1)]}">{ic}</div>'
    return re.sub(r"<blockquote>(.*?)</blockquote>", degis, govde, flags=re.S)


def kimlikleri_onekle(govde: str, onek: str) -> str:
    return re.sub(r'\bid="([^"]+)"', lambda m: f'id="{onek}-{m.group(1)}"', govde)


def basliklari_kaydir(govde: str, kac: int) -> str:
    def degis(m: re.Match) -> str:
        seviye = min(int(m.group(2)) + kac, 6)
        return f"<{m.group(1)}h{seviye}"
    return re.sub(r"<(/?)h([1-6])", degis, govde)


def bolum_govdesi(b: Bolum, cizici, onek: str) -> str:
    metin, bloklar = bloklari_ayikla(acili_ayraclari_kacir(b.govde))
    govde = markdown_html(metin)
    govde = resimleri_isaretle(govde)
    govde = kutulari_isaretle(govde)
    govde = kimlikleri_onekle(govde, onek)
    return yer_tutuculari_doldur(govde, bloklar, cizici)


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

def pdf_kod(b: KodBlogu) -> str:
    from pygments import highlight
    from pygments.formatters import HtmlFormatter
    from pygments.lexers import TextLexer, get_lexer_by_name
    from pygments.util import ClassNotFound

    try:
        lexer = get_lexer_by_name(b.dil)
    except ClassNotFound:
        lexer = TextLexer()
    renkli = highlight(b.kod, lexer, HtmlFormatter(nowrap=True)).rstrip("\n")
    kisa = " kisa" if b.kod.count("\n") < 16 else ""
    if b.cikti:
        aciklama = f'<p class="aciklama">{html.escape(b.aciklama)}</p>' if b.aciklama else ""
        return (f'<figure class="cikti{kisa}"><figcaption>{b.cikti_baslik}</figcaption>'
                f"{aciklama}<pre>{renkli}</pre></figure>")
    baslik = ""
    if b.dosya:
        ad = html.escape(b.dosya)
        if bag := kod_baglantisi(b.dosya):
            ad = f'<a href="{html.escape(bag)}">{ad}</a>'
        parca = " <span>(parça)</span>" if b.parca else ""
        baslik = f"<figcaption>{ad}{parca}</figcaption>"
    return f'<figure class="kod{kisa}">{baslik}<pre class="vurgu">{renkli}</pre></figure>'


def pdf_bolum(b: Bolum, sinif: str = "bolum") -> str:
    kimlik = f"b{b.sira:02d}"
    ust = f"{b.no} · {b.kisa}" if b.no else b.kisa
    no = f'<p class="bolum-no">{html.escape(b.no)}</p>' if b.no else ""
    return (f'<section class="{sinif}" id="{kimlik}">\n<header class="bolum-bas">{no}'
            f'<h1 data-ust="{html.escape(ust)}" data-yer="{html.escape(b.baslik)}">'
            f"{html.escape(b.kisa)}</h1></header>\n"
            f"{bolum_govdesi(b, pdf_kod, kimlik)}\n</section>")


def pdf_kisim(k: Kisim) -> str:
    liste = "".join(f'<li><span>{b.kisa_no}</span>{html.escape(b.kisa)}</li>' for b in k.bolumler)
    return (f'<section class="kisim" id="k-{k.yol}">'
            f'<img class="kisim-gorsel" src="{(VARLIK / k.gorsel).as_uri()}" alt="">'
            f'<p class="kisim-no">{html.escape(k.etiket)} · {html.escape(k.aralik)}</p>'
            f'<h1 data-yer="{html.escape(k.tam_ad)}">{html.escape(k.ad)}</h1>'
            f'<p class="kisim-ozet">{html.escape(k.ozet)}</p>'
            f'<ol class="kisim-liste">{liste}</ol></section>')


def pdf_icindekiler(onsoz: Bolum, kisimlar: list[Kisim]) -> str:
    satirlar = [f'<li class="t-bolum t-onsoz"><a href="#b00">{html.escape(onsoz.kisa)}</a></li>']
    for k in kisimlar:
        no = f'<span class="t-no">{k.etiket}</span>' if k.no else ""
        satirlar.append(f'<li class="t-kisim"><a href="#k-{k.yol}">{no}{html.escape(k.ad)}</a></li>')
        for b in k.bolumler:
            satirlar.append(f'<li class="t-bolum"><a href="#b{b.sira:02d}">'
                            f'<span class="t-no">{b.kisa_no}</span>{html.escape(b.kisa)}</a></li>')
    return ('<nav class="icindekiler" id="icindekiler"><h1>İçindekiler</h1><ul>'
            + "\n".join(satirlar) + "</ul></nav>")


def pdf_html(onsoz: Bolum, kisimlar: list[Kisim]) -> str:
    kapak = (f'<section class="kapak"><div class="kapak-ust"><p>Sıfırdan Uzmanlığa</p>'
             f"<h1>LangGraph<br>ve Temporal</h1></div>"
             f'<img class="kapak-cizim" src="{(VARLIK / "kapak-cizim.svg").as_uri()}" alt="">'
             f'<p class="kapak-alt">{ALT_BASLIK}</p></section>')
    ic_kapak = (f'<section class="ic-kapak"><p class="ust">Sıfırdan Uzmanlığa</p>'
                f"<h1>LangGraph ve Temporal</h1><p class=\"alt\">{ALT_BASLIK}</p>"
                f'<img src="{(VARLIK / "favicon.svg").as_uri()}" alt=""></section>')
    depo = (f' Depo: <a href="{html.escape(REPO_URL)}">{html.escape(REPO_URL)}</a>.'
            if REPO_URL else "")
    kunye = ('<section class="kunye">'
             f"<p><strong>{BASLIK}</strong></p>"
             f"<p>Bu PDF, kitabın derlenmiş bölümlerinden {tarih_metni()} tarihinde üretildi.</p>"
             "<p>Kitaptaki kod örnekleri ve alıştırma çözümleri, kitabın kod deposundaki "
             f"<code>kod/</code> klasöründedir.{depo}</p>"
             "<p>Yazı tipleri: Source Serif 4, Inter ve JetBrains Mono "
             "(SIL Open Font License 1.1).</p></section>")
    parcalar = [kapak, ic_kapak, kunye, pdf_icindekiler(onsoz, kisimlar),
                pdf_bolum(onsoz, "bolum onsoz")]
    for k in kisimlar:
        parcalar.append(pdf_kisim(k))
        parcalar.extend(pdf_bolum(b) for b in k.bolumler)
    return ('<!DOCTYPE html>\n<html lang="tr">\n<head>\n<meta charset="utf-8">\n'
            f"<title>{BASLIK}</title>\n"
            f'<link rel="stylesheet" href="{(STIL / "pdf.css").as_uri()}">\n</head>\n<body>\n'
            + "\n".join(parcalar) + "\n</body>\n</html>\n")


def pdf_uret(onsoz: Bolum, kisimlar: list[Kisim]) -> Path:
    import logging

    from weasyprint import HTML

    logging.getLogger("weasyprint").setLevel(logging.ERROR)
    logging.getLogger("fontTools").setLevel(logging.ERROR)
    URETIM.mkdir(exist_ok=True)
    CIKTI.mkdir(exist_ok=True)
    kaynak = URETIM / "kitap_pdf.html"
    kaynak.write_text(pdf_html(onsoz, kisimlar), encoding="utf-8")
    hedef = CIKTI / f"{DOSYA_ADI}.pdf"
    belge = HTML(filename=str(kaynak)).render()
    belge.metadata.title = BASLIK
    belge.metadata.description = ALT_BASLIK
    belge.metadata.lang = "tr"
    belge.metadata.keywords = ["Python", "LangGraph", "Temporal", "yapay zekâ ajanları"]
    belge.write_pdf(hedef)
    print(f"PDF: {hedef.relative_to(KOK)} ({len(belge.pages)} sayfa, {boyut_metni(hedef)})")
    return hedef


# ---------------------------------------------------------------------------
# EPUB
# ---------------------------------------------------------------------------

EPUB_FONTLARI = ["SourceSerif4-Regular.ttf", "SourceSerif4-It.ttf", "SourceSerif4-Semibold.ttf",
                 "SourceSerif4-Bold.ttf", "SourceSerif4-BoldIt.ttf", "Inter-SemiBold.ttf",
                 "Inter-Bold.ttf", "Inter-ExtraBold.ttf", "JetBrainsMono-Regular.ttf",
                 "JetBrainsMono-Italic.ttf", "JetBrainsMono-Bold.ttf"]


def epub_kod(b: KodBlogu) -> str:
    kod = html.escape(b.kod)
    if b.cikti:
        aciklama = f'<div class="aciklama">{html.escape(b.aciklama)}</div>' if b.aciklama else ""
        return (f'<div class="cikti"><div class="baslik">{b.cikti_baslik}</div>{aciklama}'
                f"<pre><code>{kod}</code></pre></div>")
    baslik = ""
    if b.dosya:
        ad = html.escape(b.dosya) + (" (parça)" if b.parca else "")
        if bag := kod_baglantisi(b.dosya):
            ad = f'<a href="{html.escape(bag)}">{ad}</a>'
        baslik = f'<div class="baslik">{ad}</div>'
    dil = b.dil if b.dil != "text" else ""
    return f'<div class="kod">{baslik}<pre><code class="{dil}">{kod}</code></pre></div>'


def fontlari_kucult(metin: str) -> list[Path]:
    """EPUB'a yalnızca kitapta geçen karakterleri içeren font alt kümelerini koyar."""
    from fontTools import subset

    hedef_klasor = URETIM / "epub_fontlari"
    hedef_klasor.mkdir(parents=True, exist_ok=True)
    karakterler = "".join(sorted(set(metin) | set(map(chr, range(32, 127))) | set("…–—‘’“”·•→")))
    sonuc = []
    for ad in EPUB_FONTLARI:
        secenek = subset.Options()
        secenek.layout_features = ["*"]
        secenek.name_IDs = ["*"]
        secenek.notdef_outline = True
        font = subset.load_font(str(FONTLAR / ad), secenek)
        alt = subset.Subsetter(secenek)
        alt.populate(text=karakterler)
        alt.subset(font)
        hedef = hedef_klasor / ad
        subset.save_font(font, str(hedef), secenek)
        sonuc.append(hedef)
    return sonuc


def epub_uret(onsoz: Bolum, kisimlar: list[Kisim]) -> Path:
    import logging

    import pypandoc

    logging.getLogger("fontTools").setLevel(logging.ERROR)
    URETIM.mkdir(exist_ok=True)
    CIKTI.mkdir(exist_ok=True)
    parcalar = ['<h1 id="onsoz">Önsöz</h1>',
                basliklari_kaydir(bolum_govdesi(onsoz, epub_kod, "b00"), 1)]
    for k in kisimlar:
        parcalar.append(f'<h1 id="k-{k.yol}">{html.escape(k.tam_ad)}</h1>')
        parcalar.append(f'<div class="kisim"><p class="gorsel"><img src="{VARLIK / k.gorsel}" '
                        f'alt="{html.escape(k.ad)}" /></p><p class="aralik">{k.aralik}</p>'
                        f'<p class="ozet">{html.escape(k.ozet)}</p></div>')
        for b in k.bolumler:
            parcalar.append(f'<h2 id="b{b.sira:02d}">{html.escape(b.baslik)}</h2>')
            parcalar.append(basliklari_kaydir(bolum_govdesi(b, epub_kod, f"b{b.sira:02d}"), 1))
    kaynak = URETIM / "kitap_epub.html"
    kaynak.write_text("\n".join(parcalar), encoding="utf-8")

    meta = {
        "title": BASLIK,
        "subtitle": ALT_BASLIK,
        "lang": "tr-TR",
        "date": date.today().isoformat(),
        "toc-title": "İçindekiler",
        "description": "Python bilmeyen okurlar için LangGraph ile yapay zekâ ajanları ve "
                       "Temporal ile dayanıklı iş akışları kurmayı sıfırdan anlatan Türkçe kitap.",
        "subject": ["Python", "LangGraph", "Temporal", "Yapay zekâ ajanları"],
        "identifier": [{"scheme": "UUID",
                        "text": "urn:uuid:" + str(uuid.uuid5(uuid.NAMESPACE_URL, DOSYA_ADI))}],
    }
    meta_yolu = URETIM / "epub_meta.yaml"
    meta_yolu.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    fontlar = fontlari_kucult(kaynak.read_text(encoding="utf-8"))
    hedef = CIKTI / f"{DOSYA_ADI}.epub"
    argumanlar = [
        "--split-level=2", "--toc", "--toc-depth=3", "--epub-title-page=false",
        f"--epub-cover-image={VARLIK / 'kapak-dik.png'}",
        f"--css={STIL / 'epub.css'}",
        f"--metadata-file={meta_yolu}",
        "--syntax-highlighting=pygments",
        f"--resource-path={KOK}",
    ] + [f"--epub-embed-font={f}" for f in fontlar]
    pypandoc.convert_file(str(kaynak), "epub3", format="html", outputfile=str(hedef),
                          extra_args=argumanlar)
    print(f"EPUB: {hedef.relative_to(KOK)} ({boyut_metni(hedef)})")
    return hedef


# ---------------------------------------------------------------------------
# Site (MkDocs Material)
# ---------------------------------------------------------------------------

TR_HARF = str.maketrans("çğıöşüÇĞİÖŞÜâîûÂÎÛ", "cgiosuCGIOSUaiuAIU")


def slug(metin: str) -> str:
    s = re.sub(r"[`*_]", "", metin).translate(TR_HARF).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "baslik"


SITE_KUTU = {"Not": "note", "İpucu": "tip", "Dikkat": "warning", "Önemli": "warning"}


def site_markdown(metin: str) -> str:
    """Kitap Markdown'ını MkDocs Material'a uyarlar: kod başlıkları, çıktı blokları,
    renkli not kutuları ve Türkçe karakterden arındırılmış başlık kimlikleri."""
    satirlar = acili_ayraclari_kacir(metin).splitlines()
    cikis: list[str] = []
    kullanilan: dict[str, int] = {}
    blokta = False
    i = 0
    while i < len(satirlar):
        s = satirlar[i]
        if s.lstrip().startswith("```"):
            if not blokta:
                girinti = s[: len(s) - len(s.lstrip())]
                dil = s.strip()[3:].strip() or "text"
                k = len(cikis) - 1
                while k >= 0 and not cikis[k].strip():
                    k -= 1
                onceki = cikis[k].strip() if k >= 0 and len(cikis) - k <= 2 else ""
                if m := DOSYA_ETIKETI.match(onceki):
                    del cikis[k:]
                    baslik = m.group(1) + (" (parça)" if m.group(2) else "")
                    s = f'{girinti}```{dil} title="{baslik}"'
                elif m := CIKTI_ETIKETI.match(onceki):
                    if not m.group(2):
                        del cikis[k:]
                    s = f'{girinti}``` {{.{dil} .cikti title="Çıktı"}}'
            blokta = not blokta
            cikis.append(s)
            i += 1
            continue
        if blokta:
            cikis.append(s)
            i += 1
            continue
        if m := re.match(r"^(#{2,6}) (.+?)\s*$", s):
            kimlik = slug(m.group(2))
            kullanilan[kimlik] = kullanilan.get(kimlik, 0) + 1
            if kullanilan[kimlik] > 1:
                kimlik += f"-{kullanilan[kimlik]}"
            cikis.append(f"{m.group(1)} {m.group(2)} {{#{kimlik}}}")
            i += 1
            continue
        if s.startswith(">"):
            blok = []
            while i < len(satirlar) and satirlar[i].startswith(">"):
                blok.append(re.sub(r"^> ?", "", satirlar[i]))
                i += 1
            m = re.match(r"^\*\*((Not|İpucu|Dikkat|Önemli)[^*]*?)\*\*:?\s*(.*)$", blok[0])
            if m:
                baslik = m.group(1).rstrip(":").replace('"', "&quot;")
                cikis.append(f'!!! {SITE_KUTU[m.group(2)]} "{baslik}"')
                cikis.append("")
                for satir in [m.group(3)] + blok[1:]:
                    cikis.append("    " + satir if satir.strip() else "")
            else:
                cikis.extend("> " + satir for satir in blok)
            continue
        if m := re.match(r"^!\[([^\]]*)\]\(resimler/([^)]+)\)\s*$", s):
            # Altyazılı görsel; bölüm sayfaları bir alt klasörde olduğu için yol ../resimler
            cikis += ['<figure class="resim" markdown="span">',
                      f"![{m.group(1)}](../resimler/{m.group(2)})"
                      f"<figcaption>{html.escape(m.group(1))}</figcaption>",
                      "</figure>"]
            i += 1
            continue
        cikis.append(s)
        i += 1
    return "\n".join(cikis) + "\n"


def ilk_cumle(b: Bolum) -> str:
    for paragraf in re.split(r"\n\s*\n", b.govde):
        p = paragraf.strip()
        if not p or p[0] in "#>|`-*<0123456789!":
            continue
        p = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", p)
        p = re.sub(r"[*`]", "", " ".join(p.split()))
        m = re.match(r"(.{40,220}?[.!?])(\s|$)", p)
        return m.group(1) if m else p[:200].rsplit(" ", 1)[0] + "…"
    return ""


def site_on_bilgi(baslik: str, **ek) -> str:
    import yaml

    veri = {"title": baslik, **ek}
    return "---\n" + yaml.safe_dump(veri, allow_unicode=True, sort_keys=False) + "---\n\n"


def site_kisim_sayfasi(k: Kisim) -> str:
    maddeler = "\n".join(
        f'<li><a href="{b.ad}/"><span>{b.kisa_no}</span><strong>{html.escape(b.kisa)}</strong>'
        f"<em>{html.escape(ilk_cumle(b))}</em></a></li>" for b in k.bolumler)
    return (site_on_bilgi(k.tam_ad, hide=["toc"])
            + f'<div class="kh-kisim-bas">\n<img src="../varlik/{k.gorsel}" alt="" width="480" height="300">\n'
            f'<div>\n<p class="kh-ust">{html.escape(k.etiket)} · {html.escape(k.aralik)}</p>\n'
            f"<h1>{html.escape(k.ad)}</h1>\n<p class=\"kh-ozet\">{html.escape(k.ozet)}</p>\n</div>\n</div>\n\n"
            f'<ol class="kh-bolumler">\n{maddeler}\n</ol>\n')


def site_bolum_sayfasi(b: Bolum) -> str:
    ust = f'<p class="kh-bolum-no">{html.escape(b.no)}</p>\n\n' if b.no else ""
    return site_on_bilgi(b.baslik) + ust + f"# {b.kisa}\n\n" + site_markdown(b.govde)


def site_ana_sayfa(kisimlar: list[Kisim], indirmeler: list[dict]) -> str:
    kartlar = "\n".join(
        f'<a class="kh-kart" href="{k.yol}/"><img src="varlik/{k.gorsel}" alt="" width="480" height="300">'
        f'<span class="kh-kart__no">{html.escape(k.etiket)} · {html.escape(k.aralik)}</span>'
        f"<strong>{html.escape(k.ad)}</strong>"
        f'<span class="kh-kart__ozet">{html.escape(k.ozet)}</span></a>' for k in kisimlar)
    kod_yeri = (f"Kodların tamamı [deponun `kod/` klasöründe]({REPO_URL}/tree/{REPO_DALI}/kod)."
                if REPO_URL else "Kodların tamamı kitabın deposundaki `kod/` klasöründedir.")
    indir = ""
    if indirmeler:
        satir = " · ".join(f"[{d['ad']} ({d['boyut']})]({d['yol']})" for d in indirmeler)
        indir = ("\n## Çevrimdışı okuyun\n\nKitabın tamamını tek dosya olarak indirebilirsiniz: "
                 f"{satir}. EPUB sürümü e-kitap okuyucularda, telefonda ve tablette yazı "
                 "boyutunu ayarlayarak okumak için; PDF sürümü yazdırmak ve sayfa numarasıyla "
                 "gezinmek için uygundur.\n")
    return (site_on_bilgi("Ana sayfa", template="home.html", hide=["navigation", "toc"])
            + "## Kitapta neler var?\n\n"
            + f'<div class="kh-kisimlar">\n{kartlar}\n</div>\n\n'
            + "## Kimin için?\n\n"
            "Kitap, hiç programlama bilmeyen ama bu alanı öğrenmeye kararlı okurlar için "
            "yazıldı. İlk bölüm bilgisayarınıza Python kurmakla başlar. Python biliyorsanız "
            "doğrudan İkinci Kısım'dan başlayabilirsiniz; yalnızca 8, 9 ve 10. bölümlere "
            "(tip ipuçları, dekoratörler, asenkron programlama) göz atmanız önerilir, çünkü "
            "LangGraph ve Temporal bu konulara yoğun biçimde dayanır.\n\n"
            "## Her bölümde\n\n"
            "- Konunun anlatımı ve adım adım büyüyen, çalıştırılmış kod örnekleri\n"
            "- **Sık yapılan hatalar**: yeni başlayanların en çok takıldığı yerler\n"
            "- **Özet**: bölümün akılda kalması gerekenleri\n"
            "- **Alıştırmalar**: çözümleri `kod/cozumler/` altında, testleriyle birlikte\n\n"
            "## Örnekler gerçekten çalışıyor\n\n"
            "Kitaptaki kod örnekleri yazım sırasında çalıştırıldı; çıktı blokları bu "
            "çalıştırmalardan alındı. Dil modeli kullanan örneklerde yanıtlar her "
            "çalıştırmada değiştiği için bu bloklar *Örnek çıktı* diye işaretlidir. "
            f"{kod_yeri}\n" + indir)


def site_yapilandirmasi(onsoz: Bolum, kisimlar: list[Kisim], indirmeler: list[dict]) -> dict:
    sekme = {"python": "Python", "langgraph": "LangGraph", "temporal": "Temporal",
             "birlikte": "Birlikte", "ekler": "Ekler"}
    gezinti: list = [{"Başlangıç": [{"Ana sayfa": "index.md"}, {"Önsöz": "onsoz.md"}]}]
    for k in kisimlar:
        alt: list = [f"{k.yol}/index.md"]
        alt += [{f"{b.kisa_no}. {b.kisa}": f"{k.yol}/{b.ad}.md"} for b in k.bolumler]
        gezinti.append({sekme[k.yol]: alt})
    ozellikler = ["navigation.tabs", "navigation.sections", "navigation.indexes",
                  "navigation.top", "navigation.footer", "navigation.tracking",
                  "toc.follow", "search.suggest", "search.highlight", "content.code.copy"]
    if SITE_URL:
        ozellikler.insert(0, "navigation.instant")
    yap = {
        "site_name": BASLIK,
        "site_description": ALT_BASLIK,
        "docs_dir": "site_docs",
        "site_dir": str(CIKTI / "site"),
        "copyright": BASLIK,
        "theme": {
            "name": "material",
            "custom_dir": str(TEMA),
            "language": "tr",
            "logo": "varlik/logo.svg",
            "favicon": "varlik/favicon.svg",
            "font": {"text": "Inter", "code": "JetBrains Mono"},
            "icon": {"repo": "fontawesome/brands/github"},
            "features": ozellikler,
            "palette": [
                {"media": "(prefers-color-scheme)",
                 "toggle": {"icon": "material/brightness-auto", "name": "Açık temaya geç"}},
                {"media": "(prefers-color-scheme: light)", "scheme": "default",
                 "primary": "custom", "accent": "custom",
                 "toggle": {"icon": "material/weather-sunny", "name": "Koyu temaya geç"}},
                {"media": "(prefers-color-scheme: dark)", "scheme": "slate",
                 "primary": "custom", "accent": "custom",
                 "toggle": {"icon": "material/weather-night", "name": "Sistem temasına geç"}},
            ],
        },
        "extra_css": ["stil/site.css"],
        "extra": {"indir": indirmeler},
        "markdown_extensions": [
            "admonition", "attr_list", "md_in_html", "tables", "sane_lists",
            {"toc": {"permalink": "#", "permalink_title": "Bu başlığa bağlantı"}},
            {"pymdownx.highlight": {"pygments_lang_class": True}},
            "pymdownx.inlinehilite", "pymdownx.superfences", "pymdownx.details",
        ],
        "plugins": [{"search": {"lang": "tr"}}],
        "nav": gezinti,
    }
    if SITE_URL:
        yap["site_url"] = SITE_URL
    if REPO_URL:
        yap["repo_url"] = REPO_URL
        yap["repo_name"] = REPO_URL.split("://", 1)[-1].split("/", 1)[-1]
        yap["edit_uri"] = ""
    return yap


def site_uret(onsoz: Bolum, kisimlar: list[Kisim]) -> Path:
    import yaml
    from mkdocs.commands.build import build
    from mkdocs.config import load_config

    belgeler = URETIM / "site_docs"
    if belgeler.exists():
        shutil.rmtree(belgeler)
    (belgeler / "varlik").mkdir(parents=True)
    (belgeler / "stil").mkdir()
    for ad in ["logo.svg", "favicon.svg", "izgara.svg", "kapak-dik.png", "kapak-genis.png",
               "kapak-cizim.svg"] + [k.gorsel for k in KISIMLAR]:
        shutil.copy2(VARLIK / ad, belgeler / "varlik" / ad)
    shutil.copy2(STIL / "site.css", belgeler / "stil" / "site.css")
    if (KITAP / "resimler").exists():
        shutil.copytree(KITAP / "resimler", belgeler / "resimler")

    indirmeler = []
    for uzanti, ad in (("pdf", "PDF"), ("epub", "EPUB")):
        dosya = CIKTI / f"{DOSYA_ADI}.{uzanti}"
        if dosya.exists():
            (belgeler / "indir").mkdir(exist_ok=True)
            shutil.copy2(dosya, belgeler / "indir" / dosya.name)
            indirmeler.append({"ad": ad, "yol": f"indir/{dosya.name}", "boyut": boyut_metni(dosya)})

    (belgeler / "index.md").write_text(site_ana_sayfa(kisimlar, indirmeler), encoding="utf-8")
    (belgeler / "onsoz.md").write_text(
        site_on_bilgi(onsoz.kisa) + f"# {onsoz.kisa}\n\n" + site_markdown(onsoz.govde),
        encoding="utf-8")
    for k in kisimlar:
        (belgeler / k.yol).mkdir()
        (belgeler / k.yol / "index.md").write_text(site_kisim_sayfasi(k), encoding="utf-8")
        for b in k.bolumler:
            (belgeler / k.yol / f"{b.ad}.md").write_text(site_bolum_sayfasi(b), encoding="utf-8")

    yapilandirma = URETIM / "mkdocs.yml"
    yapilandirma.write_text(
        "# uret.py tarafından üretildi; elle değiştirmeyin.\n"
        + yaml.safe_dump(site_yapilandirmasi(onsoz, kisimlar, indirmeler),
                         allow_unicode=True, sort_keys=False),
        encoding="utf-8")
    hedef = CIKTI / "site"
    build(load_config(str(yapilandirma)))
    (hedef / ".nojekyll").touch()
    sayfa = sum(1 for _ in hedef.rglob("index.html"))
    print(f"Site: {hedef.relative_to(KOK)}/ ({sayfa} sayfa)")
    return hedef


# ---------------------------------------------------------------------------
# Kapak görselleri
# ---------------------------------------------------------------------------

def kapak_uret() -> None:
    tarayici = next((shutil.which(a) for a in ("chromium", "chromium-browser", "google-chrome",
                                                "google-chrome-stable") if shutil.which(a)), None)
    if not tarayici:
        sys.exit("Kapak için Chromium ya da Chrome gerekli.")
    for ad, (gen, yuk, ek) in {"kapak-dik.png": (1600, 2560, ""),
                               "kapak-genis.png": (1200, 630, "#genis")}.items():
        subprocess.run([tarayici, "--headless=new", "--no-sandbox", "--disable-gpu",
                        "--hide-scrollbars", "--force-device-scale-factor=1",
                        f"--window-size={gen},{yuk}", f"--screenshot={VARLIK / ad}",
                        (SABLON / "kapak.html").as_uri() + ek],
                       check=True, capture_output=True, timeout=120)
        print(f"Kapak: varliklar/{ad}")


# ---------------------------------------------------------------------------

def main() -> None:
    hedefler = sys.argv[1:] or ["hepsi"]
    if hedefler == ["hepsi"]:
        hedefler = ["pdf", "epub", "site"]
    bilinmeyen = set(hedefler) - {"pdf", "epub", "site", "kapak"}
    if bilinmeyen:
        sys.exit(f"Bilinmeyen hedef: {', '.join(sorted(bilinmeyen))}\n{__doc__}")
    if "kapak" in hedefler:
        kapak_uret()
        hedefler.remove("kapak")
    if not hedefler:
        return
    onsoz, kisimlar = bolumleri_oku()
    toplam = 1 + sum(len(k.bolumler) for k in kisimlar)
    print(f"{toplam} bölüm okundu ({KITAP.relative_to(PROJE)}/)")
    global duzeltilen_numaralar
    for hedef in hedefler:
        bas = time.perf_counter()
        duzeltilen_numaralar = 0
        {"pdf": pdf_uret, "epub": epub_uret, "site": site_uret}[hedef](onsoz, kisimlar)
        print(f"  {time.perf_counter() - bas:.0f} sn; liste sanılmasın diye düzeltilen "
              f"paragraf numarası: {duzeltilen_numaralar}")
    if kacirilanlar:
        print("Kod dışında etiket gibi görünen ve kaçırılan metinler: "
              + ", ".join(sorted(kacirilanlar)))


if __name__ == "__main__":
    main()
