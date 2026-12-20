"""kaynak/ altındaki bölümlerden nihai kitabı (kitap/) üretir.

Kullanım:
    python araclar/derle.py

Yönergeler:
    <<<kod: bolum12/ilk_graf.py>>>          dosyanın tamamı
    <<<kod: bolum12/ilk_graf.py#dugum>>>    yalnızca "# [dugum]" ile "# [/dugum]" arası
    <<<cikti: bolum12/ilk_graf.py>>>        kontrol.py'nin kaydettiği gerçek çıktı

Kod gösterilirken "# kontrol: ..." satırları ve "# [isim]" / "# [/isim]"
işaretleri çıkarılır; bunlar yalnızca test ve derleme araçları içindir.
"""

from __future__ import annotations

import base64
import html
import re
import shutil
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
KAYNAK = KOK / "kaynak"
KOD = KOK / "kod"
CIKTILAR = KOD / "_ciktilar"
KITAP = KOK / "kitap"

YONERGE = re.compile(r"^<<<(kod|cikti):\s*([^\s#>]+)(?:#([\w-]+))?\s*>>>\s*$")
ISARET = re.compile(r"^\s*#\s*\[/?[\w-]+\]\s*$")
KONTROL = re.compile(r"^\s*#\s*kontrol:")


def dil_bul(yol: str) -> str:
    uzanti = Path(yol).suffix
    return {
        ".py": "python",
        ".toml": "toml",
        ".yml": "yaml",
        ".yaml": "yaml",
        ".sh": "bash",
        ".json": "json",
        ".md": "markdown",
        ".txt": "text",
        ".env": "bash",
    }.get(uzanti, "text") if uzanti else ("dockerfile" if "Dockerfile" in yol else "text")


def kod_parcasi(yol: str, isim: str | None) -> str:
    dosya = KOD / yol
    if not dosya.exists():
        raise FileNotFoundError(f"kod dosyası yok: {dosya}")
    satirlar = dosya.read_text(encoding="utf-8").splitlines()
    if isim:
        try:
            bas = next(i for i, s in enumerate(satirlar) if s.strip() == f"# [{isim}]")
            son = next(i for i, s in enumerate(satirlar) if s.strip() == f"# [/{isim}]")
        except StopIteration as e:
            raise ValueError(f"{yol}: '{isim}' işareti bulunamadı") from e
        satirlar = satirlar[bas + 1 : son]
        # Ortak girintiyi kaldır
        dolu = [s for s in satirlar if s.strip()]
        girinti = min((len(s) - len(s.lstrip()) for s in dolu), default=0)
        satirlar = [s[girinti:] for s in satirlar]
    satirlar = [s for s in satirlar if not ISARET.match(s) and not KONTROL.match(s)]
    # Baştaki boş satırları at
    while satirlar and not satirlar[0].strip():
        satirlar.pop(0)
    while satirlar and not satirlar[-1].strip():
        satirlar.pop()
    baslik = f"`kod/{yol}`" + (" (parça)" if isim else "")
    return f"**Dosya:** {baslik}\n\n```{dil_bul(yol)}\n" + "\n".join(satirlar) + "\n```"


def yonergeler(yol: str) -> set[str]:
    """Dosyanın sonundaki '# kontrol:' yönergelerinin adlarını döndürür."""
    adlar = set()
    for satir in (KOD / yol).read_text(encoding="utf-8").splitlines():
        if KONTROL.match(satir):
            for parca in satir.split(":", 1)[1].split(";"):
                adlar.add(parca.strip().split(":")[0].strip())
    return adlar


def cikti_parcasi(yol: str) -> str:
    dosya = CIKTILAR / (yol + ".txt")
    if not dosya.exists():
        raise FileNotFoundError(f"çıktı yok (önce kontrol.py çalıştırın): {dosya}")
    metin = dosya.read_text(encoding="utf-8").rstrip("\n")
    blok = f"```text\n{metin}\n```"
    adlar = yonergeler(yol)
    if "sahte-llm" in adlar:
        blok = (
            "*Çıktı (hazır yanıtlar veren sahte bir modelle üretildi; "
            "gerçek Claude aynı akışı izler ama cümleleri farklı olur):*\n\n" + blok
        )
    elif "llm" in adlar:
        blok = (
            "*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; "
            "sizin ekranınızdaki cümleler farklı olacaktır):*\n\n" + blok
        )
    else:
        blok = "*Çıktı:*\n\n" + blok
    return blok


def bolum_derle(md: Path) -> str:
    sonuc = []
    kod_blogunda = False
    for satir in md.read_text(encoding="utf-8").splitlines():
        if satir.lstrip().startswith("```"):
            kod_blogunda = not kod_blogunda
        m = YONERGE.match(satir.strip()) if not kod_blogunda else None
        if m:
            tur, yol, isim = m.groups()
            sonuc.append(kod_parcasi(yol, isim) if tur == "kod" else cikti_parcasi(yol))
        else:
            sonuc.append(satir)
    return "\n".join(sonuc).rstrip() + "\n"


def baslik_bul(metin: str) -> str:
    for s in metin.splitlines():
        if s.startswith("# "):
            return s[2:].strip()
    return "(başlıksız)"


RESIM = re.compile(r'<p><img alt="([^"]*)" src="resimler/([^"]+)" ?/?></p>')


def resimleri_gom(govde: str) -> str:
    """Tek başına duran görselleri, tek dosyalık HTML'e gömülü altyazılı şekillere çevirir."""
    def degis(m: re.Match) -> str:
        alt, ad = m.groups()
        veri = base64.b64encode((KAYNAK / "resimler" / ad).read_bytes()).decode()
        tur = "jpeg" if ad.lower().endswith((".jpg", ".jpeg")) else Path(ad).suffix[1:].lower()
        return (f'<figure class="resim"><img src="data:image/{tur};base64,{veri}" alt="{alt}">'
                f"<figcaption>{alt}</figcaption></figure>")
    return RESIM.sub(degis, govde)


def html_uret(bolumler: list[tuple[str, str, str]]) -> str:
    import markdown

    md = markdown.Markdown(
        extensions=["fenced_code", "codehilite", "tables", "toc", "sane_lists"],
        extension_configs={
            "codehilite": {"guess_lang": False, "css_class": "kod"},
            "toc": {"permalink": False, "toc_depth": "1-2"},
        },
    )
    govde, icindekiler = [], []
    for ad, baslik, metin in bolumler:
        md.reset()
        kimlik = Path(ad).stem
        icindekiler.append(f'<li><a href="#{kimlik}">{html.escape(baslik)}</a></li>')
        icerik = resimleri_gom(md.convert(metin))
        govde.append(f'<section id="{kimlik}">\n{icerik}\n</section>')
    from pygments.formatters import HtmlFormatter

    css_kod = HtmlFormatter(style="friendly").get_style_defs(".kod")
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sıfırdan Uzmanlığa LangGraph ve Temporal</title>
<meta name="claude:search" content="Python bilmeyen okurlar için sıfırdan başlayıp LangGraph ile yapay zekâ ajanları ve Temporal ile dayanıklı iş akışları kurmayı öğreten, tek sayfalık Türkçe kitap. Okur bölümleri içindekiler listesinden açıp okur; her bölümde test edilmiş kod örnekleri, çıktıları, alıştırmalar ve özetler var. Sade, okunaklı bir e-kitap görünümünde. Programlama ders kitabı, eğitim rehberi.">
<style>
:root {{ --metin:#1f2328; --ikincil:#57606a; --cizgi:#d0d7de; --vurgu:#0b5cad; --zemin:#ffffff; --kodzemin:#f6f8fa; }}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme=light]) {{ --metin:#e6edf3; --ikincil:#9da7b3; --cizgi:#30363d; --vurgu:#58a6ff; --zemin:#0d1117; --kodzemin:#161b22; }}
}}
:root[data-theme=dark] {{ --metin:#e6edf3; --ikincil:#9da7b3; --cizgi:#30363d; --vurgu:#58a6ff; --zemin:#0d1117; --kodzemin:#161b22; }}
* {{ box-sizing: border-box; }}
code {{ overflow-wrap: anywhere; }}
pre code {{ overflow-wrap: normal; }}
@media (max-width: 700px) {{ body {{ font-size: 16px; }} table {{ display: block; overflow-x: auto; }} }}
html {{ background: var(--zemin); color: var(--metin); }}
body {{ font: 17px/1.7 Georgia, "Times New Roman", serif; max-width: 46rem; margin: 0 auto; padding: 2rem 1.25rem 6rem; }}
h1, h2, h3, h4 {{ font-family: system-ui, -apple-system, "Segoe UI", sans-serif; line-height: 1.3; }}
h1 {{ font-size: 2rem; margin-top: 4rem; padding-top: 2rem; border-top: 1px solid var(--cizgi); }}
h2 {{ font-size: 1.4rem; margin-top: 2.5rem; }}
h3 {{ font-size: 1.15rem; margin-top: 2rem; }}
a {{ color: var(--vurgu); }}
code {{ font: 0.88em/1.5 ui-monospace, "SF Mono", Menlo, Consolas, monospace; background: var(--kodzemin); padding: 0.1em 0.3em; border-radius: 4px; }}
pre {{ background: var(--kodzemin); padding: 1rem; overflow-x: auto; border-radius: 6px; border: 1px solid var(--cizgi); }}
pre code {{ background: none; padding: 0; }}
.kod {{ background: #f6f8fa !important; color: #1f2328; border-radius: 6px; }}  /* koyu temada ters çevrilir */
.kod pre {{ background: transparent; border-color: #d0d7de; }}
blockquote {{ margin: 1.5rem 0; padding: 0.5rem 1rem; border-left: 4px solid var(--vurgu); color: var(--ikincil); background: var(--kodzemin); }}
table {{ border-collapse: collapse; width: 100%; font-family: system-ui, sans-serif; font-size: 0.92rem; }}
th, td {{ border: 1px solid var(--cizgi); padding: 0.4rem 0.6rem; text-align: left; vertical-align: top; }}
nav.icindekiler ol {{ font-family: system-ui, sans-serif; }}
.kapak {{ text-align: center; margin: 4rem 0; }}
figure.resim {{ margin: 1.75rem 0; }}
figure.resim img {{ display: block; width: 100%; height: auto; border: 1px solid var(--cizgi); border-radius: 6px; }}
figure.resim figcaption {{ margin-top: 0.5rem; font: italic 0.9rem/1.5 system-ui, sans-serif; color: var(--ikincil); }}
.kapak h1 {{ border: none; font-size: 2.6rem; }}
{css_kod}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme=light]) .kod {{ filter: invert(0.88) hue-rotate(180deg); }} }}
:root[data-theme=dark] .kod {{ filter: invert(0.88) hue-rotate(180deg); }}
</style>
</head>
<body>
<div class="kapak">
<h1>Sıfırdan Uzmanlığa LangGraph ve Temporal</h1>
<p>Python bilmeden başlayıp dayanıklı yapay zekâ ajanları kurmaya</p>
</div>
<nav class="icindekiler"><h2>İçindekiler</h2><ol>
{chr(10).join(icindekiler)}
</ol></nav>
{chr(10).join(govde)}
</body>
</html>
"""


def main() -> int:
    KITAP.mkdir(exist_ok=True)
    for eski in KITAP.glob("*.md"):
        eski.unlink()
    bolumler = []
    hatalar = 0
    for md in sorted(KAYNAK.glob("*.md")):
        try:
            metin = bolum_derle(md)
        except Exception as e:  # noqa: BLE001
            print(f"HATA {md.name}: {e}")
            hatalar += 1
            continue
        (KITAP / md.name).write_text(metin, encoding="utf-8")
        bolumler.append((md.name, baslik_bul(metin), metin))
        print(f"derlendi: {md.name}")

    satirlar = [
        "# Sıfırdan Uzmanlığa LangGraph ve Temporal",
        "",
        "*Python bilmeden başlayıp dayanıklı yapay zekâ ajanları kurmaya*",
        "",
        "## İçindekiler",
        "",
    ]
    for ad, baslik, _ in bolumler:
        satirlar.append(f"- [{baslik}]({ad})")
    satirlar += ["", "Tek sayfalık sürüm: [kitap.html](kitap.html)", ""]
    (KITAP / "README.md").write_text("\n".join(satirlar), encoding="utf-8")

    resimler = KITAP / "resimler"
    if resimler.exists():
        shutil.rmtree(resimler)
    if (KAYNAK / "resimler").exists():
        shutil.copytree(KAYNAK / "resimler", resimler)
    (KITAP / "kitap.html").write_text(html_uret(bolumler), encoding="utf-8")
    tam = "\n\n".join(m for _, _, m in bolumler)
    (KITAP / "tam_kitap.md").write_text(tam, encoding="utf-8")
    kelime = len(re.findall(r"\w+", tam))
    print(f"\n{len(bolumler)} bölüm, yaklaşık {kelime:,} kelime. Hata: {hatalar}")
    return 1 if hatalar else 0


if __name__ == "__main__":
    sys.exit(main())
