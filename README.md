# Sıfırdan Uzmanlığa LangGraph ve Temporal

*Python bilmeden başlayıp dayanıklı yapay zekâ ajanları kurmaya*

![Kitabın kapağı](yayin/varliklar/kapak-genis.png)

Python'u hiç bilmeyen bir okurdan başlayıp dil modelleriyle çalışan ajanları **LangGraph** ile
kurmayı ve onları **Temporal** ile çökmelere dayanıklı hâle getirmeyi adım adım anlatan Türkçe
bir kitap. Kitaptaki kod örnekleri yazım sırasında çalıştırıldı; çıktı blokları bu
çalıştırmalardan alındı.

**Çevrimiçi okuyun:** <https://enderkus.github.io/sifirdan-uzmanliga-langgraph-ve-temporal/>
PDF ve EPUB sürümleri sitenin ana sayfasından indirilebilir.

| Kısım | Bölümler | Konu |
|---|---|---|
| I. Python Temelleri | 1–10 | Sıfırdan Python; LangGraph ve Temporal'ın ihtiyaç duyduğu ileri konular dahil |
| II. LangGraph | 11–20 | Grafik tabanlı yapay zekâ ajanları kurmak, test etmek ve Langfuse ile izlemek |
| III. Temporal | 21–26 | Dayanıklı iş akışları yazmak, test etmek |
| IV. Birlikte | 27–29 | İkisini birleştirmek, bitirme projesi, üretime çıkış |
| Ekler | A–C | Terimler sözlüğü, sorun giderme rehberi, kaynaklar |

## Depodaki klasörler

| Klasör | İçerik |
|---|---|
| [`kitap/`](kitap/README.md) | Derlenmiş kitap: bölüm bölüm Markdown ve tek sayfalık HTML |
| `kaynak/` | Bölümlerin kaynak metni |
| `kod/` | Bölümlerdeki bütün örnekler (`kod/bolumNN/`) ve alıştırma çözümleri (`kod/cozumler/`) |
| `araclar/` | Örnekleri çalıştırıp denetleyen (`kontrol.py`) ve kitabı derleyen (`derle.py`) betikler |
| [`yayin/`](yayin/README.md) | PDF, EPUB ve web sitesi sürümlerini üreten araçlar |

## Örnekleri çalıştırmak

Kurulum 1. bölümde adım adım anlatılıyor. Kısaca, [uv](https://docs.astral.sh/uv/) kuruluyken:

```bash
uv sync                                   # kitapta kullanılan sürümlerle ortamı kurar
uv run python kod/bolum01/merhaba.py      # bir örneği çalıştırır
```

Dil modeli kullanan örnekler için bir Claude API hesabı gerekir (11. bölüm): `ant auth login`
ile oturum açın ya da `ANTHROPIC_API_KEY` ortam değişkenini ayarlayın. Temporal örnekleri için
Temporal CLI'ın geliştirme sunucusu gerekir (21. bölüm). Langfuse örnekleri (20. ve 29. bölüm) için
Docker gerekir; Langfuse'u kitaptaki ayarlarla şöyle başlatırsınız (20. bölüm):

```bash
cd kod/bolum20/langfuse
uv run python ayarlari_olustur.py         # .env dosyasına rastgele parolalar ve anahtarlar yazar
docker compose up -d --wait               # Langfuse: http://localhost:3000
```

Bütün örnekleri denetlemek ve kitabı yeniden derlemek için:

```bash
uv run python araclar/kontrol.py          # örnekleri çalıştırır, çıktıları kaydeder
uv run python araclar/derle.py            # kaynak/ + kod/ → kitap/
```
