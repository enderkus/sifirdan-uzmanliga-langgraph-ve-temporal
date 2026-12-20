# Yazım Planı — "Sıfırdan Uzmanlığa LangGraph ve Temporal"

Bu dosya yazarın (ve yardımcı araçların) çalışma notudur; okura yönelik değildir.

## Klasör düzeni

- `kaynak/` — bölümlerin kaynak metni (Markdown). Kod ve çıktılar yönergelerle eklenir.
- `kod/bolumNN/` — bölümlerdeki tüm örnekler (çalıştırılıp test edilir).
- `kod/cozumler/` — alıştırma çözümleri (test edilir).
- `kod/_ciktilar/` — `araclar/kontrol.py` tarafından kaydedilen gerçek çıktılar.
- `kitap/` — `araclar/derle.py` ile üretilen nihai kitap (Markdown + tek sayfa HTML).
- `araclar/` — kontrol (test) ve derleme betikleri.

## Kaynak metindeki yönergeler

- `<<<kod: bolum12/ilk_graf.py>>>` → dosyanın tamamını kod bloğu olarak ekler.
- `<<<kod: bolum12/ilk_graf.py#isim>>>` → yalnızca `# [isim]` ile `# [/isim]` işaretleri arası.
- `<<<cikti: bolum12/ilk_graf.py>>>` → kaydedilmiş gerçek çıktıyı ekler.
- `>>>` ile başlayan etkileşimli örnekler doctest ile denetlenir.

## Örnek dosyası yönergeleri (`# kontrol: ...`) — DOSYANIN SONUNA yazılır (satır numaraları kaymasın)

- `atla` — tek başına çalıştırma (yalnızca sözdizimi denetimi).
- `girdi: Ali\n25` — standart girdi.
- `hata-beklenir` — sıfırdan farklı çıkış kodu beklenir.
- `llm` — dil modeli gerekir. `kontrol.py --llm-url http://127.0.0.1:8083` ile yerel, Anthropic Messages API uyumlu sunucuya (ANTHROPIC_BASE_URL) yönlendirilir; kod değişmez.
- `sahte-llm` — ChatAnthropic yerine `<ad>.sahte.py` içindeki `YANITLAR` ile çalışır (deterministik akış gerektiğinde).
- `temporal` — localhost:7233'te geliştirme sunucusu gerekir.
- `worker: calisan.py` — önce bu dosyayı arka planda başlat.
- `zaman: 120` — zaman aşımı (saniye).
- `stderr` — standart hata çıktısını (uyarılar) da kaydet.
- `pytest` — dosyayı pytest ile çalıştır.
- `langfuse` — çalışan bir Langfuse sunucusu gerekir. Bağlantı bilgileri `kod/bolum20/langfuse/.env` dosyasından (yoksa `LANGFUSE_*` ortam değişkenlerinden) alınır; sunucu yoksa örnek atlanır. Başlatmak: o klasörde `docker compose up -d --wait`.
- `gecici-klasor` — örneği boş, geçici bir çalışma klasöründe çalıştır (ör. `.env` gibi dosyalar üreten betikler gerçek dosyalara dokunmasın).

## Test komutu

`.venv/bin/python araclar/kontrol.py [desen] --llm-url http://127.0.0.1:8083` ve ardından `.venv/bin/python araclar/derle.py`.
Yerel sunucu (kullanıcının makinesi) `qwen4-35b-a3b` modelini Anthropic biçiminde sunar; araç çağırma, json_schema yapısal çıktı ve akış çalışıyor.
LLM çıktıları her çalıştırmada değişir → metinde çıktının birebir cümlelerine dayanma, akışı anlat.

## Yazım kuralları

- Okura "siz" diye hitap. Sade, akıcı Türkçe; terim ilk geçtiğinde **kalın** + (İngilizcesi) + açıklama.
- Kendi tanımladığımız adlar Türkçe ve ASCII (ogrenci_adi), kütüphaneden gelenler İngilizce.
- Dizelerde ve yorumlarda Türkçe karakter serbest.
- Her bölüm: giriş (bu bölümde neler öğreneceksiniz) → konular → "Sık yapılan hatalar" (gerekirse) → Özet → Alıştırmalar.
- Model: `ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)`; metin için `yanit.text`.
- Kimlik doğrulama: önce `ant auth login`, sonra `ANTHROPIC_API_KEY`.
- Opus 5.5: temperature yok, zorunlu tool_choice yok, thinking kapatılamaz → yapısal çıktıda `method="json_schema"`.
- `create_react_agent` kullanımdan kalktı → `langchain.agents.create_agent`.
- Temporal + LangGraph: resmi `temporalio-langgraph` (from temporalio.langgraph import LangGraphPlugin, graph).
- Markdown tuzakları: Sayıyla başlayan paragrafta noktayı kaçırın (`5\. bölümde ...`), yoksa numaralı liste olur. Kod dışındaki açılı ayraçlı yer tutucuları `&lt;ad&gt;` diye yazın, yoksa HTML etiketi sanılıp kaybolur.

## Test edilen sürümler

Python 3.13, langgraph 1.3.5, langchain 1.7.0, langchain-core 1.9.5, langchain-anthropic 1.9.1,
anthropic 2.23.0, temporalio 1.38.0, temporalio-langgraph 1.0.0, pydantic 2.14.4, Temporal CLI 1.11.0.

## Bölümler ve durum

KISIM I — Python
01 Yola çıkmadan önce (program, kurulum, terminal, uv, ilk betik)
02 Değerler, değişkenler, tipler
03 Karar vermek ve tekrarlamak
04 Veri yapıları
05 Fonksiyonlar
06 Modüller, paketler, hatalar, dosyalar
07 Sınıflar ve nesneler
08 Tip ipuçları ve veri doğrulama (TypedDict, Annotated, Pydantic)
09 Dekoratörler, üreteçler, bağlam yöneticileri
10 Eşzamansız Python (async/await)

KISIM II — LangGraph
11 LLM'ler ve ajanlar: kavram haritası + ilk Claude çağrısı
12 İlk grafınız
13 State derinlemesine (reducer, mesajlar)
14 Dallanma ve döngüler (koşullu kenar, Command)
15 Araç kullanan ajanlar (ToolNode, create_agent)
16 Hafıza: checkpointer, thread, zaman yolculuğu, Store
17 İnsan döngüde (interrupt)
18 Akış (streaming)
19 İleri desenler (alt graf, Send, çoklu ajan, Functional API)
20 Test, hata ayıklama, gözlemlenebilirlik

KISIM III — Temporal
21 Dayanıklı yürütme: neden Temporal?
22 İlk Temporal uygulaması
23 Activity'ler, hatalar, yeniden denemeler
24 Signal, Query, Update, zamanlayıcılar
25 İleri Temporal (child, continue-as-new, saga, versiyonlama)
26 Temporal'ı test etmek

KISIM IV — Birlikte
27 LangGraph + Temporal
28 Bitirme projesi
29 Üretime giden yol

Ekler: A Sözlük, B Sorun giderme, C Kaynaklar
- Yerel model iç içe Pydantic şemalarında ($defs) bazen bozuk alan değeri üretiyor (llama.cpp dilbilgisi sorunu); gerçek Claude'da sorun yok. Gerekirse yeniden çalıştır.
- Düğüm fonksiyonlarının parametresi her zaman `state` (LangGraph'ın tip tanımları bu adı bekliyor; başka ad mypy'de add_node hatası verir). Kısmi güncelleme döndüren düğümlerde mypy için durum TypedDict'i total=False + dönüş tipi -> Durum.
- Yerel model, araçlar + output_config (create_agent response_format / ProviderStrategy) birlikteyken döngüye giriyor; bu yüzden response_format kitapta test edilmedi, yalnızca anıldı.
- Yerel sunucu istekleri sırayla işliyor (eşzamanlı akışlar karışmıyor); süre karşılaştırmalı eşzamanlılık örneklerinde LLM yerine asyncio.sleep kullan.

## Durum notu (2026-12-20)

- Bütün bölümler (1–29) ve ekler (A Sözlük, B Sorun giderme, C Kaynaklar) yazıldı; kod ve çözümler test edildi.
- 29. bölümdeki `postgres_hafiza.py`, PostgreSQL ister: `docker run -d --name kitap-postgres -e POSTGRES_PASSWORD=kitap -e POSTGRES_DB=langgraph -p 127.0.0.1:5439:5432 postgres:17-alpine`
  (kontrol.py bunu kendisi başlatmaz). 29. bölüm için eklenen paketler: cryptography, langgraph-checkpoint-postgres, psycopg[binary,pool].
- Tam kontrolden önce Temporal sunucusunu temiz durumla başlat (REJECT_DUPLICATE kullanan 22. bölüm örneği ikinci çalıştırmada farklı çıktı verir).
- 28. bölüm (bitirme projesi) çıktıları LLM'e bağlı; metin yalnızca politikanın belirlenimci kararlarına dayanıyor.
