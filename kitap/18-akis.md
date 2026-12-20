# Bölüm 18: Akış

Bir ajan bir soruyu yanıtlamak için birkaç araç çağırıp birkaç kez model çalıştırdığında, cevabın tamamı 10–20 saniye sürebilir. Bu sürede ekranda hiçbir şey olmazsa kullanıcı programın donduğunu düşünür. Oysa aynı 20 saniye, ekranda "hava durumu alınıyor...", "nüfus verileri karşılaştırılıyor..." gibi ara adımlar ve kelime kelime beliren bir cevapla geçtiğinde, bekleme çok daha kısa hissedilir. Kullanıcı ne olup bittiğini görür ve sisteme güvenir.

9\. bölümde üreteçlerle, 11. bölümde bir modelin yanıtını parça parça almakla tanışmıştık. Bu bölümde LangGraph'ın **akış** (streaming) yeteneklerini ele alacağız. Şunları öğreneceksiniz:

- Grafın durumunu adım adım akıtmak: `values` ve `updates` modları
- Model düğümlerinin ürettiği tokenları akıtmak: `messages` modu
- Düğümlerin içinden kendi ilerleme mesajlarınızı göndermek: `custom` modu
- Birden fazla modu birlikte kullanmak ve `version="v2"` biçimi
- Asenkron akış

## 18.1 Durumu akıtmak: `values` ve `updates`

12\. bölümden beri `stream_mode="updates"` ile her düğümün güncellemesini izliyoruz. Şimdi onun kardeşiyle karşılaştıralım:

**Dosya:** `kod/bolum18/akis_modlari.py`

```python
import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    siparis: str
    adimlar: Annotated[list[str], operator.add]


def onayla(state: Durum) -> dict:
    return {"adimlar": ["onaylandı"]}


def hazirla(state: Durum) -> dict:
    return {"adimlar": ["hazırlandı"]}


def kargola(state: Durum) -> dict:
    return {"adimlar": ["kargolandı"]}


kurucu = StateGraph(Durum)
kurucu.add_sequence([onayla, hazirla, kargola])
kurucu.add_edge(START, "onayla")
kurucu.add_edge("kargola", END)
graf = kurucu.compile()
girdi = {"siparis": "S-7", "adimlar": []}

print('stream_mode="values"  (her adımdan sonra durumun TAMAMI):')
for parca in graf.stream(girdi, stream_mode="values"):
    print(f"  {parca}")

print('\nstream_mode="updates" (her adımda yalnızca DEĞİŞEN kısım):')
for parca in graf.stream(girdi, stream_mode="updates"):
    print(f"  {parca}")
```

*Çıktı:*

```text
stream_mode="values"  (her adımdan sonra durumun TAMAMI):
  {'siparis': 'S-7', 'adimlar': []}
  {'siparis': 'S-7', 'adimlar': ['onaylandı']}
  {'siparis': 'S-7', 'adimlar': ['onaylandı', 'hazırlandı']}
  {'siparis': 'S-7', 'adimlar': ['onaylandı', 'hazırlandı', 'kargolandı']}

stream_mode="updates" (her adımda yalnızca DEĞİŞEN kısım):
  {'onayla': {'adimlar': ['onaylandı']}}
  {'hazirla': {'adimlar': ['hazırlandı']}}
  {'kargola': {'adimlar': ['kargolandı']}}
```

- **`values`**: Her adımdan sonra durumun **tamamını** verir. İlk parça başlangıç durumudur. Arayüzde her zaman durumun son hâlini göstermek istediğinizde kullanışlıdır. `invoke`'un varsayılan olarak döndürdüğü şey, aslında bu akışın son parçasıdır.
- **`updates`**: Her adımda yalnızca **değişen** kısmı, `{düğüm_adı: güncelleme}` biçiminde verir. Hangi düğümün ne yaptığını görmek istediğinizde idealdir; daha az veri taşır.

Durum büyüdükçe (yüzlerce mesajlık bir sohbet gibi) `values` modu her adımda bütün durumu tekrar tekrar gönderir. Bu yüzden ağ üzerinden bir istemciye akış yaparken genellikle `updates` tercih edilir.

## 18.2 Tokenları akıtmak: `messages`

Durum güncellemeleri ancak bir düğüm **bittiğinde** gelir. Bir model düğümü 10 saniye sürüyorsa, `updates` modunda 10 saniye hiçbir şey görmezsiniz. Modelin ürettiği metni **üretildiği anda** görmek için `messages` modunu kullanırsınız:

**Dosya:** `kod/bolum18/token_akisi.py`

```python
from typing import TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


class Durum(TypedDict):
    konu: str
    baslik: str
    paragraf: str


def baslik_yaz(state: Durum) -> dict:
    yanit = model.invoke(f"'{state['konu']}' için kısa bir blog başlığı yaz. Yalnızca başlığı yaz.")
    return {"baslik": yanit.text}


def paragraf_yaz(state: Durum) -> dict:
    yanit = model.invoke(f"'{state['baslik']}' başlıklı yazı için iki cümlelik bir giriş paragrafı yaz.")
    return {"paragraf": yanit.text}


kurucu = StateGraph(Durum)
kurucu.add_sequence([baslik_yaz, paragraf_yaz])
kurucu.add_edge(START, "baslik_yaz")
kurucu.add_edge("paragraf_yaz", END)
graf = kurucu.compile()

onceki_dugum = None
parca_sayisi = 0
for parca, bilgi in graf.stream({"konu": "evde ekşi maya"}, stream_mode="messages"):
    dugum = bilgi["langgraph_node"]          # parçayı üreten düğüm
    if dugum != onceki_dugum:
        print(f"\n[{dugum}] ", end="")
        onceki_dugum = dugum
    print(parca.text, end="", flush=True)
    parca_sayisi += 1
print(f"\n\n({parca_sayisi} parça alındı)")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text

[baslik_yaz] Evde Ekşi Maya: Sıfırdan Lezzetli Ekmek Rehberi
[paragraf_yaz] Yüzyıllardır sofralarımızın vazgeçilmezi olan ekşi maya, aslında marketten alabileceğiniz paket ürünlerin çok ötesinde, kendinizi geliştirerek evde sıfırdan oluşturabileceğiniz büyülü bir mayalandırıcıdır. Bu rehberle, un ve  …(satır kısaltıldı)

(164 parça alındı)
```

Bu örnekte dikkat çekici bir şey var: Düğümlerin içinde modeli `model.stream(...)` ile değil, sıradan `model.invoke(...)` ile çağırdık. Yine de tokenlar akış hâlinde geldi. LangGraph, `messages` modunda bir graf çalıştırıldığında, düğümlerin içindeki bütün model çağrılarını otomatik olarak izler ve ürettikleri parçaları akışa ekler. Düğüm kodunu değiştirmeden grafın tamamını akış yapar hâle getirebilirsiniz.

`messages` modunda her parça bir demettir: `(mesaj_parcasi, bilgi)`.

- **`mesaj_parcasi`**: Bir `AIMessageChunk`. Metnine her zaman `.text` ile ulaşın; Claude'un düşünme blokları gibi metin dışı parçalar için `.text` boş döner, böylece ekrana yalnızca cevap metni yazılır.
- **`bilgi`**: Parçanın nereden geldiğini anlatan bir sözlük. En önemlisi `langgraph_node`, yani parçayı üreten düğümün adı. Örnekte bunu, düğüm değiştiğinde yeni bir satır başlatmak için kullandık. Birden fazla model çağıran bir grafta yalnızca belirli bir düğümün (ör. son cevabı yazan düğümün) tokenlarını göstermek için bu alana göre süzersiniz.

Kendi bilgisayarınızda çalıştırdığınızda başlığın ve paragrafın kelime kelime belirdiğini göreceksiniz.

## 18.3 Kendi akış mesajlarınız: `custom`

Her uzun süren iş bir model çağrısı değildir. Yüz dosyayı işleyen, bir veritabanında arama yapan ya da bir web sayfasını indiren bir düğüm de kullanıcıyı bekletebilir. Böyle düğümlerin içinden kendi ilerleme mesajlarınızı akışa ekleyebilirsiniz:

**Dosya:** `kod/bolum18/ozel_akis.py`

```python
import time
from typing import TypedDict

from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    dosyalar: list[str]
    rapor: str


def dosyalari_isle(state: Durum) -> dict:
    yazici = get_stream_writer()
    toplam = len(state["dosyalar"])
    for sira, dosya in enumerate(state["dosyalar"], start=1):
        time.sleep(0.2)                                   # uzun süren bir iş
        yazici({"ilerleme": f"{sira}/{toplam}", "dosya": dosya})
    return {"rapor": f"{toplam} dosya işlendi"}


kurucu = StateGraph(Durum)
kurucu.add_node("dosyalari_isle", dosyalari_isle)
kurucu.add_edge(START, "dosyalari_isle")
kurucu.add_edge("dosyalari_isle", END)
graf = kurucu.compile()

girdi = {"dosyalar": ["ocak.csv", "subat.csv", "mart.csv"]}
for mod, veri in graf.stream(girdi, stream_mode=["custom", "updates"]):
    if mod == "custom":
        print(f"  ilerleme: {veri['ilerleme']} ({veri['dosya']})")
    else:
        print(f"  güncelleme: {veri}")
```

*Çıktı:*

```text
  ilerleme: 1/3 (ocak.csv)
  ilerleme: 2/3 (subat.csv)
  ilerleme: 3/3 (mart.csv)
  güncelleme: {'dosyalari_isle': {'rapor': '3 dosya işlendi'}}
```

`get_stream_writer()` bir **yazıcı** fonksiyon döndürür; ona verdiğiniz her değer, `custom` modunda dinleyen herkese anında iletilir. Değerin biçimi tamamen size kalmış: bir metin, bir sözlük, bir yüzde...

Bu örnekte ayrıca `stream_mode`'a bir **liste** verdik: `["custom", "updates"]`. Birden fazla mod istendiğinde her parça `(mod, veri)` biçiminde bir demet olur; hangi modun parçası olduğuna bakarak farklı davranırsınız. İlerleme mesajları düğüm çalışırken, durum güncellemesi ise düğüm bittiğinde geldi.

## 18.4 Hepsi bir arada: Bir ajanın akışı

Gerçek bir sohbet arayüzü genellikle birkaç modu birden kullanır: Araç çağrılarını ve sonuçlarını küçük bilgi satırları olarak, modelin cevabını ise kelime kelime gösterir. 15. bölümde gördüğümüz `create_agent` ile kurulan bir ajan için bunu yapalım:

**Dosya:** `kod/bolum18/ajan_akisi.py`

```python
from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool


@tool
def nufus_getir(sehir: str) -> str:
    """Verilen şehrin yaklaşık nüfusunu döndürür."""
    anahtar = sehir.replace("İ", "i").replace("I", "ı").lower()     # Türkçe küçük harf (15. bölüm)
    return {"izmir": "4,5 milyon", "bursa": "3,2 milyon"}.get(anahtar, "bilinmiyor")


ajan = create_agent(
    model=ChatAnthropic(model="claude-opus-5-5", max_tokens=16000),
    tools=[nufus_getir],
    system_prompt="Kısa yanıt ver.",
)

soru = {"messages": [("user", "İzmir ve Bursa'nın nüfuslarını karşılaştır.")]}
for parca in ajan.stream(soru, stream_mode=["updates", "messages"], version="v2"):
    if parca["type"] == "updates":
        for dugum, guncelleme in parca["data"].items():
            for mesaj in guncelleme["messages"]:
                if mesaj.type == "ai" and mesaj.tool_calls:
                    print(f"\n[araç isteği] {[c['args']['sehir'] for c in mesaj.tool_calls]}")
                elif mesaj.type == "tool":
                    print(f"[araç sonucu] {mesaj.content}")
    elif parca["type"] == "messages":
        mesaj_parcasi, bilgi = parca["data"]
        if bilgi["langgraph_node"] == "model" and mesaj_parcasi.text:
            print(mesaj_parcasi.text, end="", flush=True)
print()
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text

[araç isteği] ['İzmir', 'Bursa']
[araç sonucu] 4,5 milyon
[araç sonucu] 3,2 milyon
**İzmir** (~4,5 milyon) ile **Bursa**'nın (~3,2 milyon) nüfus karşılaştırması:

- İzmir, Bursa'dan yaklaşık **1,3 milyon** daha kalabalık bir şehirdir.
- İzmir, Türkiye'nin üç büyük şehriden biridir; Bursa ise beşinci en büyük şehirdir.
```

Bu sefer `stream`'e `version="v2"` parametresini de verdik. Bu sürümde her parça, birden fazla mod kullanılsa da kullanılmasa da aynı biçimde bir sözlüktür:

- **`type`**: Parçanın modu (`"updates"`, `"messages"`, `"custom"`...).
- **`data`**: Modun verisi; eski biçimdekiyle aynı.
- **`ns`**: Parçanın hangi alt graftan geldiği (19. bölümde alt grafları göreceğiz; ana graf için boştur).

Tek bir biçimle çalışmak, akışı işleyen kodu sadeleştirir: `if parca["type"] == ...` ile her türü ayrı ele alırsınız. Yeni kodlarda `version="v2"` kullanmanızı öneririm.

Akışın iki katmanını birlikte kullandık: `updates` ile ajanın **ne yaptığını** (hangi aracı hangi argümanlarla çağırdığını, ne sonuç aldığını), `messages` ile **ne söylediğini** gösterdik. `messages` parçalarını `langgraph_node == "model"` ile süzdük, çünkü yalnızca modelin cevabını kelime kelime göstermek istiyoruz.

Bu örneği ilk çalıştırdığımda araç İzmir için "bilinmiyor" döndürdü. Neden olduğunu tahmin edebilirsiniz: 15. bölümde anlattığım Türkçe "İ" tuzağı, bu kez de `sehir.lower()` satırında karşıma çıktı. İlginç olan modelin davranışıydı: Araç "bilinmiyor" dedikten sonra model, İzmir'in nüfusunu kendi bilgisinden tahmin edip cevaba ekledi. Akış sayesinde araç sonucunu ve modelin cevabını yan yana gördüğüm için hatayı ve modelin onu nasıl "örttüğünü" hemen fark ettim. Ajanların ara adımlarını görünür kılmanın değeri budur: Son cevap makul görünse bile, ona nasıl ulaşıldığını görmek istersiniz.

## 18.5 Asenkron akış

10\. ve 12. bölümlerde gördüğümüz gibi, bir sunucu aynı anda çok sayıda kullanıcıya hizmet verecekse asenkron çalışmak gerekir. Akışın asenkron karşılığı `astream`'dir ve `async for` ile dolaşılır:

**Dosya:** `kod/bolum18/asenkron_akis.py`

```python
import asyncio

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, MessagesState, StateGraph

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


async def cevapla(state: MessagesState) -> dict:
    return {"messages": [await model.ainvoke(state["messages"])]}


kurucu = StateGraph(MessagesState)
kurucu.add_node("cevapla", cevapla)
kurucu.add_edge(START, "cevapla")
kurucu.add_edge("cevapla", END)
graf = kurucu.compile()


async def akit(etiket: str, soru: str) -> str:
    metin = ""
    async for parca, _ in graf.astream({"messages": [("user", soru)]}, stream_mode="messages"):
        metin += parca.text
    return f"[{etiket}] {metin.strip()}"


async def main():
    sonuclar = await asyncio.gather(
        akit("A", "Tek cümleyle: Ay neden evre değiştirir?"),
        akit("B", "Tek cümleyle: Gökkuşağı nasıl oluşur?"),
    )
    for sonuc in sonuclar:
        print(sonuc)


asyncio.run(main())
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
[A] Ay'ın evre değiştirmesi, Ay'ın Dünya etrafındaki yörüngesindeki konumuna bağlı olarak Güneş ışığının Ay'ın hangi kısmını aydınlattığının ve bu aydınlık kısmın Dünya'dan görülen oranının değişmesinden kaynaklanır.
[B] Güneş ışığına düşen su damlalarında ışığın kırılması, iç yüzeylerden yansıması ve tekrar dışarı çıkarken ayrışmasıyla (renklerin spektrumuna bölünmesiyle) gökyüzünde renkli bir kavis olarak appearance göstermesiyle oluşur.
```

İki soru eşzamanlı olarak akıtıldı; her `akit` çağrısı kendi parçalarını topladı. Gerçek bir web sunucusunda her parçayı toplamak yerine, onu geldiği anda kullanıcının tarayıcısına iletirsiniz. Bunun için yaygın kullanılan yöntemlerden biri **SSE**'dir (server-sent events, "sunucu tarafından gönderilen olaylar"): Sunucunun, açık bir HTTP bağlantısı üzerinden istemciye art arda küçük mesajlar göndermesini sağlayan basit bir web standardı. Sohbet uygulamalarındaki "yazıyor" efekti çoğu zaman bu şekilde yapılır.

## 18.6 Hangi mod, ne zaman?

| Mod | Ne verir? | Ne zaman? |
|---|---|---|
| `values` | Her adımdan sonra durumun tamamı | Arayüzde durumun son hâlini göstermek |
| `updates` | Her adımda düğümün güncellemesi | Ajanın adımlarını izlemek, hata ayıklamak |
| `messages` | Model tokenları ve kaynak bilgisi | Cevabı kelime kelime göstermek |
| `custom` | Düğümlerin `get_stream_writer` ile gönderdiği değerler | Uzun işlerde ilerleme bildirmek |

Bu dördünün yanında hata ayıklama için daha ayrıntılı modlar da (`debug`, `tasks`, `checkpoints`) vardır; ihtiyaç duyduğunuzda belgelere bakabilirsiniz.

Son bir not: Kesintiler (17. bölüm) akışla da çalışır. Bir graf `interrupt` ile durduğunda, `updates` modunda `{"__interrupt__": (Interrupt(...),)}` biçiminde özel bir parça gelir ve akış sona erer. Grafı yine `Command(resume=...)` ile, istersek yine `stream` kullanarak sürdürürüz. Akış bittikten sonra `graf.get_state(yapilandirma).interrupts` ile de kontrol edebilirsiniz.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| Tokenlar akmıyor, cevap tek seferde geliyor | `messages` yerine `updates` ya da `values` modu kullanılmış | `stream_mode="messages"` (ya da listede `"messages"`) |
| Ekrana `[{'type': 'thinking', ...}]` gibi yapılar yazılıyor | Parçanın `.content`'i yazdırılmış | `parca.text` kullanın |
| Ekranda kelimeler alt alta çıkıyor ya da gecikmeli geliyor | `print`'e `end=""` ve `flush=True` verilmemiş | `print(parca.text, end="", flush=True)` |
| Araç çağrısı argümanları parça parça, anlamsız görünüyor | `messages` modundaki araç isteği parçaları yazdırılmış | Araç isteklerini `updates` modundan okuyun |
| `ValueError: too many values to unpack` | Birden fazla mod istenmiş ama parça tek değer gibi açılmış (ya da tersi) | Çoklu modda `for mod, veri in ...`; ya da `version="v2"` ile `parca["type"]` |
| `get_stream_writer` çağrısı hata veriyor | Graf dışında, düğüm olmayan bir yerden çağrılmış | Yalnızca düğümlerin (ve araçların) içinde kullanın |

## Özet

- Akış, uzun süren ajan çalıştırmalarında kullanıcının neler olduğunu görmesini sağlar.
- `values` her adımdan sonra durumun tamamını, `updates` yalnızca düğüm güncellemelerini verir.
- `messages` modu, düğümlerin içindeki model çağrılarının tokenlarını (`invoke` ile çağrılsalar bile) `(parça, bilgi)` demetleri olarak akıtır; `bilgi["langgraph_node"]` parçanın kaynağını söyler; metin için `.text` kullanılır.
- `get_stream_writer()` ile düğümlerden `custom` modunda kendi mesajlarınızı gönderirsiniz.
- `stream_mode` bir liste olabilir; parçalar `(mod, veri)` olur. `version="v2"` her parçayı `{"type", "ns", "data"}` sözlüğü olarak verir.
- `astream` ve `async for` ile asenkron akış yapılır; web uygulamalarında parçalar genellikle SSE ile tarayıcıya iletilir.
- Ara adımları görünür kılmak, ajanın son cevabının arkasındaki hataları fark etmenizi sağlar.

## Alıştırmalar

1. **Yüzdeli ilerleme çubuğu.** 18.3'teki örneği, `custom` modunda yüzde değeri (`{"yuzde": 33}`) gönderecek şekilde değiştirin ve terminalde `[######    ] %60` gibi bir çubuk çizin. (İpucu: Satır başına dönmek için `print("\r...", end="", flush=True)`.)
2. **Yalnızca son cevap.** 12. bölümdeki üç düğümlü istem zincirini (`ozellik_cikar`, `tanitim_yaz`, `denetle`) `messages` modunda çalıştırın, ama ekrana yalnızca `tanitim_yaz` düğümünün tokenlarını yazdırın. Diğer düğümler çalışırken ekranda "(özellikler çıkarılıyor...)" gibi tek satırlık bir bilgi gösterin.
3. **Akış günlüğü.** Bir ajan çalıştırmasının bütün `updates` parçalarını bir JSON Lines dosyasına (her satıra bir JSON nesnesi) yazan bir program yazın. Her satırda düğüm adı, mesaj türü ve kısa bir içerik bulunsun. Mesaj nesnelerini JSON'a çevirmek için `mesaj.type` ve `mesaj.text` gibi alanları kullanın. Bu tür günlükler, üretimde ajanların davranışını sonradan incelemek için çok değerlidir.
4. **Eşzamanlı akışları birleştirmek.** 18.5'teki örneği, iki akışın parçalarını geldikleri sırayla, önlerine etiketleriyle (`[A] `, `[B] `) **anında** yazdıracak şekilde değiştirin (toplamadan). İki cevabın parçaları birbirine karışıyor mu? Kaç kez bir akıştan diğerine geçildiğini sayın. (Hiç karışmıyorsa, kullandığınız model sunucusu istekleri aynı anda değil sırayla işliyor olabilir; Claude API istekleri eşzamanlı işler.)

Çözümler: `kod/cozumler/bolum18.py`
