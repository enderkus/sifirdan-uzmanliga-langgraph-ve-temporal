# Yayın: PDF, EPUB ve GitHub Pages

Bu klasör, kitabın üç okuma sürümünü üretir:

| Çıktı | Dosya | Ne için? |
|---|---|---|
| PDF | `cikti/sifirdan-uzmanliga-langgraph-ve-temporal.pdf` | Yazdırmak, sayfa numarasıyla gezinmek (A4, yer imli, tıklanabilir içindekiler) |
| EPUB | `cikti/sifirdan-uzmanliga-langgraph-ve-temporal.epub` | E-kitap okuyucular, telefon ve tablet (EPUB 3, gömülü yazı tipleri) |
| Site | `cikti/site/` | GitHub Pages'te yayımlanan web sürümü (MkDocs Material, Türkçe arama, açık/koyu tema) |

Kaynak olarak yalnızca `../kitap/` altındaki derlenmiş bölümleri **okur**. `kaynak/`, `kod/`,
`araclar/` ve `kitap/` klasörlerinde hiçbir şeyi değiştirmez; bütün ara ve son dosyalar bu
klasörün içindeki `_uretim/` ve `cikti/` altına yazılır.

## Üretmek

Bu klasörün kendi ortamı vardır (kitabın kod ortamından ayrı):

```bash
cd yayin
uv run python uret.py            # hepsi: pdf, epub, site (yaklaşık yarım dakika)
uv run python uret.py pdf        # yalnızca PDF
uv run python uret.py epub       # yalnızca EPUB
uv run python uret.py site       # yalnızca site (PDF/EPUB varsa indirme düğmesi ekler)
```

Siteyi yerelde gezmek için:

```bash
uv run mkdocs serve -f _uretim/mkdocs.yml
```

Kitabın metni değiştiğinde sıra şöyledir: önce kök klasörde `python araclar/derle.py`
(`kitap/` klasörünü yeniler), sonra burada `uv run python uret.py`.

## GitHub Pages'te yayımlamak

1. Proje klasörünün tamamını (kök klasör: `kaynak/`, `kod/`, `kitap/`, `yayin/`, `.github/`)
   bir GitHub deposuna gönderin.
2. Depoda **Settings → Pages → Source** ayarını **GitHub Actions** yapın.
3. `main` dalına her gönderimde `.github/workflows/kitap-sitesi.yml` çalışır: PDF'i, EPUB'ı ve
   siteyi üretir, siteyi yayımlar. İş akışını **Actions** sekmesinden elle de başlatabilirsiniz.

İş akışı sitenin ve deponun adresini kendisi verir; böylece sosyal medya önizleme görseli,
sağ üstteki depo bağlantısı ve PDF/EPUB'daki kod dosyası bağlantıları (`kod/...` başlıkları)
deponuza işaret eder. Varsayılan dalınızın adı `main` değilse iş akışındaki
`branches: [main]` satırını değiştirin.

## Klasörün içi

| Yol | İçerik |
|---|---|
| `uret.py` | Bütün üretimi yapan betik |
| `stiller/pdf.css`, `epub.css`, `site.css` | Üç sürümün stilleri |
| `tema/` | Site şablonları: ana sayfa (`home.html`), sosyal medya etiketleri (`main.html`) |
| `sablonlar/kapak.html` | Kapak görselinin kaynağı |
| `varliklar/` | Kapak (`kapak-dik.png`, `kapak-genis.png`, `kapak-cizim.svg`), kısım görselleri, logo, yazı tipleri |

Kapak PNG'leri hazır gelir. `sablonlar/kapak.html` ya da `varliklar/kapak-cizim.svg`
değişirse Chromium ile yeniden çizin: `uv run python uret.py kapak`.

## Dönüştürürken yapılan düzeltmeler

Metne dokunulmaz; yalnızca biçim katmanında şu önlemler alınır:

- Kod yazı tipinin bitişik harfleri kapatılır: `->` okura `→` diye görünmez.
- Güvenlik ağı olarak iki Markdown tuzağı da yakalanır: `5. bölümde ...` gibi sayıyla
  başlayan paragrafların numaralı liste sanılması ve kod dışındaki `<ad soyad>` gibi
  metinlerin HTML etiketi sanılıp kaybolması. Bu ikisi 20 Aralık 2026'da `kaynak/` içinde
  de düzeltildi (bkz. YAZIM_PLANI.md, "Markdown tuzakları"); `uret.py` yeni bir örnek
  bulursa hangi metni düzelttiğini ekrana yazar.

## Yazı tipleri

Source Serif 4 (metin), Inter (başlıklar) ve JetBrains Mono (kod). Üçü de SIL Open Font
License 1.1 ile dağıtılır; lisans metinleri `varliklar/fontlar/` içindedir. PDF ve EPUB'a
yalnızca kitapta geçen karakterler gömülür. Site, yazı tiplerini Google Fonts'tan yükler.
