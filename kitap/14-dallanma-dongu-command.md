# Bölüm 14: Dallanma, Döngüler ve Paralel Kollar

Şimdiye kadar kurduğumuz bütün graflar düz bir çizgiydi: A'dan sonra B, B'den sonra C. Bu, bir trenin raylar üzerinde ilerlemesine benziyor; durakları önceden bellidir ve tren hiçbir zaman yolunu değiştirmez. Gerçek dünyadaki süreçler ise daha çok bir şehirdeki araç trafiğine benzer: Kavşaklarda koşullara göre yön değiştirilir, bazı yollar bir döngü hâlinde aynı yere geri döner, bazen de bir grup araç farklı yollara dağılıp ileride tekrar buluşur.

Bu bölümde graflarımıza bu yetenekleri kazandıracağız:

- **Koşullu kenarlar** ile duruma göre farklı düğümlere gitmek
- Yönlendirme kararını bir dil modeline vermek
- **Döngüler** kurmak ve onları güvenle sınırlamak
- **Paralel kollar** ile işleri aynı anda yapıp sonuçları birleştirmek
- **`Command`** ile durumu güncellemek ve yön seçmek işini tek adımda yapmak

Bu bölümün sonunda bir ajanın iskeletini oluşturan bütün yapı taşlarına sahip olacaksınız.

## 14.1 Koşullu kenarlar

Bir müşteri destek sistemi düşünün: Gelen mesaj fatura ile ilgiliyse muhasebeye, teknik bir sorunsa destek ekibine, diğer her şey için genel bir yanıta yönlendirilsin. Bunun için bir **koşullu kenar** (conditional edge) gerekir:

**Dosya:** `kod/bolum14/yonlendirme.py`

```python
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    mesaj: str
    kategori: str
    yanit: str


def siniflandir(state: Durum) -> dict:
    metin = state["mesaj"].lower()
    if "fatura" in metin or "ücret" in metin:
        kategori = "fatura"
    elif "çalışmıyor" in metin or "hata" in metin:
        kategori = "teknik"
    else:
        kategori = "genel"
    return {"kategori": kategori}


def fatura_ekibi(state: Durum) -> dict:
    return {"yanit": "Talebiniz muhasebe ekibine iletildi."}


def teknik_ekip(state: Durum) -> dict:
    return {"yanit": "Bir teknik destek kaydı açıldı."}


def genel_yanit(state: Durum) -> dict:
    return {"yanit": "Mesajınız için teşekkürler, en kısa sürede dönüş yapacağız."}


# Yönlendirme fonksiyonu: durumu okur, bir sonraki düğümün adını döndürür
def yonlendir(state: Durum) -> Literal["fatura_ekibi", "teknik_ekip", "genel_yanit"]:
    if state["kategori"] == "fatura":
        return "fatura_ekibi"
    if state["kategori"] == "teknik":
        return "teknik_ekip"
    return "genel_yanit"


kurucu = StateGraph(Durum)
kurucu.add_node("siniflandir", siniflandir)
kurucu.add_node("fatura_ekibi", fatura_ekibi)
kurucu.add_node("teknik_ekip", teknik_ekip)
kurucu.add_node("genel_yanit", genel_yanit)
kurucu.add_edge(START, "siniflandir")
kurucu.add_conditional_edges("siniflandir", yonlendir)
kurucu.add_edge("fatura_ekibi", END)
kurucu.add_edge("teknik_ekip", END)
kurucu.add_edge("genel_yanit", END)
graf = kurucu.compile()

for mesaj in ["Bu ayki faturam neden yüksek?", "Uygulama açılışta hata veriyor.", "Mağazanız kaçta açılıyor?"]:
    sonuc = graf.invoke({"mesaj": mesaj})
    print(f"{mesaj}\n  [{sonuc['kategori']}] {sonuc['yanit']}")

print("\nGrafın kenarları:")
for satir in graf.get_graph().draw_mermaid().splitlines():
    if "->" in satir:
        print(" ", satir.strip())
```

*Çıktı:*

```text
Bu ayki faturam neden yüksek?
  [fatura] Talebiniz muhasebe ekibine iletildi.
Uygulama açılışta hata veriyor.
  [teknik] Bir teknik destek kaydı açıldı.
Mağazanız kaçta açılıyor?
  [genel] Mesajınız için teşekkürler, en kısa sürede dönüş yapacağız.

Grafın kenarları:
  __start__ --> siniflandir;
  siniflandir -.-> fatura_ekibi;
  siniflandir -.-> genel_yanit;
  siniflandir -.-> teknik_ekip;
  fatura_ekibi --> __end__;
  genel_yanit --> __end__;
  teknik_ekip --> __end__;
```

Koşullu kenarın iki parçası var:

1. **Yönlendirme fonksiyonu** (`yonlendir`): Durumu alır ve bir sonraki düğümün **adını** döndürür. Bir düğüme benzer, ama durumu güncellemez; yalnızca yön gösterir. Kavşaktaki trafik polisi gibidir.
2. **`add_conditional_edges("siniflandir", yonlendir)`**: "`siniflandir` düğümü bittikten sonra, nereye gidileceğine `yonlendir` fonksiyonu karar versin" der.

Yönlendirme fonksiyonunun dönüş tipine dikkat edin: `Literal["fatura_ekibi", "teknik_ekip", "genel_yanit"]`. 8. bölümde gördüğümüz `Literal`, fonksiyonun yalnızca bu üç değerden birini döndürebileceğini belirtir. LangGraph bu bilgiyi okuyarak koşullu kenarın hangi düğümlere gidebileceğini **önceden** bilir ve grafı doğru çizer. Çıktının sonundaki Mermaid satırlarına bakın: Normal kenarlar `-->` ile, koşullu kenarlar ise kesikli çizgiyle `-.->` gösteriliyor. Dönüş tipini yazmasaydınız graf yine çalışırdı, ama LangGraph olası hedefleri bilemeyeceği için çizim eksik kalırdı.

Yönlendirme fonksiyonu grafı bitirmek için `END` de döndürebilir. `END` aslında `"__end__"` metnidir; bu yüzden `Literal` içinde `"__end__"` olarak yazılır. Birazdan döngülerde bunu kullanacağız.

> **Alternatif:** `add_conditional_edges`'e üçüncü bir argüman olarak bir sözlük verebilirsiniz: `add_conditional_edges("siniflandir", yonlendir, {"fatura": "fatura_ekibi", "teknik": "teknik_ekip", "genel": "genel_yanit"})`. Bu durumda yönlendirme fonksiyonu düğüm adı yerine bir etiket döndürür ve sözlük etiketi düğüm adına çevirir. Eski örneklerde bu yazımı sık görürsünüz.

## 14.2 Kararı modele bırakmak

Önceki örnekteki anahtar kelime eşleştirmesi kırılgandır: "Kartımdan iki kez para çekilmiş" mesajı "fatura" kelimesini içermez, ama bir fatura sorunudur. Yönlendirme kararını bir dil modeline bırakalım. Yapı aynı kalıyor; değişen tek şey `siniflandir` düğümünün içi:

**Dosya:** `kod/bolum14/llm_yonlendirici.py`

```python
from typing import Literal, TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


class Karar(BaseModel):
    kategori: Literal["fatura", "teknik", "genel"] = Field(
        description="fatura: ödeme, ücret, fatura ve hesaptan para çekilmesiyle ilgili her şey; "
        "teknik: uygulama, site ya da cihaz arızaları; genel: diğer her şey"
    )
    gerekce: str = Field(description="Kararın tek cümlelik gerekçesi")


class Durum(TypedDict):
    mesaj: str
    kategori: str
    gerekce: str
    yanit: str


siniflandirici = model.with_structured_output(Karar, method="json_schema")


def siniflandir(state: Durum) -> dict:
    karar = siniflandirici.invoke(
        "Müşteri mesajını sınıflandır. Para, ödeme ve ücretle ilgili her şey 'fatura' "
        f"kategorisindedir; sorun teknik görünse bile.\n\nMesaj: {state['mesaj']}"
    )
    return {"kategori": karar.kategori, "gerekce": karar.gerekce}


def fatura_ekibi(state: Durum) -> dict:
    return {"yanit": "Talebiniz muhasebe ekibine iletildi."}


def teknik_ekip(state: Durum) -> dict:
    return {"yanit": "Bir teknik destek kaydı açıldı."}


def genel_yanit(state: Durum) -> dict:
    return {"yanit": "Mesajınız için teşekkürler, en kısa sürede dönüş yapacağız."}


def yonlendir(state: Durum) -> Literal["fatura_ekibi", "teknik_ekip", "genel_yanit"]:
    return {"fatura": "fatura_ekibi", "teknik": "teknik_ekip"}.get(state["kategori"], "genel_yanit")


kurucu = StateGraph(Durum)
kurucu.add_node("siniflandir", siniflandir)
kurucu.add_node("fatura_ekibi", fatura_ekibi)
kurucu.add_node("teknik_ekip", teknik_ekip)
kurucu.add_node("genel_yanit", genel_yanit)
kurucu.add_edge(START, "siniflandir")
kurucu.add_conditional_edges("siniflandir", yonlendir)
for dugum in ["fatura_ekibi", "teknik_ekip", "genel_yanit"]:
    kurucu.add_edge(dugum, END)
graf = kurucu.compile()

mesajlar = [
    "Kartımdan aynı ay için iki kez para çekilmiş, ne oldu?",
    "Şifremi sıfırlamak istiyorum ama gelen bağlantı sayfayı açmıyor.",
    "Yeni şubeniz Kadıköy'de mi açılacak?",
]
for mesaj in mesajlar:
    sonuc = graf.invoke({"mesaj": mesaj})
    print(f"{mesaj}\n  [{sonuc['kategori']}] {sonuc['gerekce']}\n  -> {sonuc['yanit']}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Kartımdan aynı ay için iki kez para çekilmiş, ne oldu?
  [fatura] Mesajda kart üzerinden çift para çekilmesi (çift ödeme/üçlü çekim) söz konusu; bu doğrudan ödeme ve ücret işlemine ilişkin bir sorun olduğu için 'fatura' kategorisindedir.
  -> Talebiniz muhasebe ekibine iletildi.
Şifremi sıfırlamak istiyorum ama gelen bağlantı sayfayı açmıyor.
  [teknik] Mesajda şifre sıfırlama ve bağlantı/sayfa açma sorunu anlatılıyor; para, ödeme veya ücretle ilgili hiçbir ifade yok.
  -> Bir teknik destek kaydı açıldı.
Yeni şubeniz Kadıköy'de mi açılacak?
  [genel] Mesaj, yeni bir şube açılışı hakkında bilgi soruyor; para, ödeme veya ücretle ilgili herhangi bir unsur içermiyor.
  -> Mesajınız için teşekkürler, en kısa sürede dönüş yapacağız.
```

Model, yapılandırılmış çıktı sayesinde kategoriyi her zaman üç geçerli değerden biri olarak döndürüyor; `yonlendir` fonksiyonu da bu değeri bir düğüm adına çeviriyor. Ayrıca modelden kararının **gerekçesini** de istedik. Gerekçe, yanlış yönlendirmelerin nedenini anlamanızı sağlar ve küçük bir bonusu daha vardır: Modelden gerekçe istemek, onu kararı vermeden önce durumu değerlendirmeye yönlendirir.

Bu örneği hazırlarken, test için kullandığım modelle öğretici bir şey yaşadım. İlk sürümde model, "iki kez para çekilmiş" mesajını, gerekçesinde "sistem hatası olabilir" diyerek "teknik" olarak sınıflandırdı. Model aslında haksız değildi; mesaj gerçekten iki kategoriye de uyuyordu. Sorun, **bizim** kuralımızın belirsiz olmasıydı. İsteme "Para, ödeme ve ücretle ilgili her şey 'fatura' kategorisindedir; sorun teknik görünse bile" cümlesini ekleyince doğru yönlendirdi. Bir sınıflandırıcı yanlış karar verdiğinde ilk sorulacak soru şudur: Bir insan bu talimatla doğru kararı verebilir miydi?

Bu kalıba **yönlendirme** (routing) denir ve 11. bölümde bahsettiğimiz iş akışı kalıplarından biridir: Model yalnızca bir karar verir; o kararın ardından ne olacağını kod belirler.

## 14.3 Döngüler

Koşullu bir kenar, daha önce çalışmış bir düğümü gösterebilir. İşte bu kadar: Bir **döngü** kurdunuz. 12. bölümün sonunda söz verdiğim yeniden yazma döngüsünü şimdi kuralım. Model bir slogan yazacak, kod kuralları denetleyecek, kurallara uymayan slogan geri bildirimle birlikte yeniden yazılacak:

**Dosya:** `kod/bolum14/yeniden_yazma.py`

```python
from typing import Literal, TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)

KURALLAR = ("boşluklar dahil 20 ile 22 karakter arasında olmalı, 'kahve' kelimesini içermeli "
            "ve ünlem işaretiyle bitmeli")
EN_FAZLA_DENEME = 3


class Durum(TypedDict):
    urun: str
    slogan: str
    geri_bildirim: str
    deneme: int


def yaz(state: Durum) -> dict:
    istem = f"'{state['urun']}' için bir slogan yaz. Slogan {KURALLAR}. Yalnızca sloganı yaz."
    if state.get("geri_bildirim"):
        istem += f"\nÖnceki denemen: {state['slogan']}\nSorunlar: {state['geri_bildirim']}"
    slogan = model.invoke(istem).text.strip().strip('"')
    deneme = state.get("deneme", 0) + 1
    print(f"  {deneme}. deneme: {slogan}")
    return {"slogan": slogan, "deneme": deneme}


def denetle(state: Durum) -> dict:
    slogan = state["slogan"]
    sorunlar = []
    if not 20 <= len(slogan) <= 22:
        sorunlar.append(f"{len(slogan)} karakter, 20 ile 22 arasında olmalı")
    if "kahve" not in slogan.lower():
        sorunlar.append("'kahve' kelimesi yok")
    if not slogan.endswith("!"):
        sorunlar.append("ünlem işaretiyle bitmiyor")
    print(f"     denetim: {'; '.join(sorunlar) or 'geçti'}")
    return {"geri_bildirim": "; ".join(sorunlar)}


def devam_mi(state: Durum) -> Literal["yaz", "__end__"]:
    if not state["geri_bildirim"]:
        return END                       # denetimden geçti
    if state["deneme"] >= EN_FAZLA_DENEME:
        return END                       # deneme hakkı bitti
    return "yaz"                         # geri bildirimle yeniden yaz


kurucu = StateGraph(Durum)
kurucu.add_node("yaz", yaz)
kurucu.add_node("denetle", denetle)
kurucu.add_edge(START, "yaz")
kurucu.add_edge("yaz", "denetle")
kurucu.add_conditional_edges("denetle", devam_mi)
graf = kurucu.compile()

sonuc = graf.invoke({"urun": "mahalle kahvecisi"})
durum = "kabul edildi" if not sonuc["geri_bildirim"] else "deneme hakkı bitti"
print(f"Sonuç ({sonuc['deneme']} deneme, {durum}): {sonuc['slogan']}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
  1. deneme: Her yudumda kahve keyfi!
     denetim: 24 karakter, 20 ile 22 arasında olmalı
  2. deneme: Mahallede kahve molası!
     denetim: 23 karakter, 20 ile 22 arasında olmalı
  3. deneme: Her yudumda kahve keyfi!
     denetim: 24 karakter, 20 ile 22 arasında olmalı
Sonuç (3 deneme, deneme hakkı bitti): Her yudumda kahve keyfi!
```

Grafın yapısı şöyle:

```text
START → yaz → denetle ─┬─(geçti)──────────→ END
          ↑            ├─(deneme hakkı bitti)→ END
          └────────────┴─(sorun var)
```

- `yaz` düğümü, eğer durumda bir geri bildirim varsa onu istemine ekliyor. Böylece model ikinci denemede ilk denemesini ve neyin yanlış olduğunu görüyor.
- `denetle` düğümü kuralları **Python koduyla** denetliyor ve bulduğu sorunları `geri_bildirim` alanına yazıyor.
- `devam_mi` yönlendirme fonksiyonu üç durumdan birine karar veriyor: Sorun yoksa `END`, deneme hakkı bittiyse yine `END`, aksi hâlde `yaz`'a geri dön.

Kitabı hazırlarken aldığım çıktıda model üç denemede de karakter sınırını tutturamadı ve döngü, deneme sınırına ulaşınca durdu. Sizin çalıştırmanızda model ilk denemede de başarılı olabilir. Ama çıktı öğretici: Dil modelleri metni token olarak gördüğü için (11. bölüm) karakter saymakta zorlanır. Kesin, ölçülebilir kuralları modelin "dikkatine" bırakmak yerine kodla denetlemenin nedeni budur. Geri bildirimin somut olduğuna da dikkat edin: "çok uzun" değil, "23 karakter, 20 ile 22 arasında olmalı".

Bu kalıba **değerlendirici-iyileştirici** (evaluator-optimizer) denir: Bir adım üretir, bir başka adım değerlendirir ve geri bildirim verir; döngü sonuç yeterince iyi olana kadar sürer. Değerlendirmeyi burada kod yaptı; açık uçlu kriterler için (ör. "metin samimi mi?") değerlendirici olarak ikinci bir model çağrısı da kullanabilirsiniz.

### Her döngünün bir çıkışı olmalı

`devam_mi` içindeki `EN_FAZLA_DENEME` kontrolü, bu örneğin en önemli satırıdır. Onsuz, kuralları hiç tutturamayan bir model grafı sonsuza kadar döndürür ve her turda token harcar. Peki bir döngünün çıkış koşulunu yanlış yazarsanız ne olur?

**Dosya:** `kod/bolum14/sonsuz_dongu.py`

```python
from typing import Literal, TypedDict

from langgraph.errors import GraphRecursionError
from langgraph.graph import START, StateGraph


class Durum(TypedDict):
    tur: int


def dusun(state: Durum) -> dict:
    return {"tur": state["tur"] + 1}


def devam_mi(state: Durum) -> Literal["dusun"]:
    return "dusun"                      # HATA: hiçbir zaman END'e gitmiyor


kurucu = StateGraph(Durum)
kurucu.add_node("dusun", dusun)
kurucu.add_edge(START, "dusun")
kurucu.add_conditional_edges("dusun", devam_mi)
graf = kurucu.compile()

try:
    graf.invoke({"tur": 0}, {"recursion_limit": 10})
except GraphRecursionError as hata:
    print(f"Durduruldu: {str(hata).splitlines()[0]}")
```

*Çıktı:*

```text
Durduruldu: Recursion limit of 10 reached without hitting a stop condition. You can increase the limit by setting the `recursion_limit` config key.
```

LangGraph, bir çalıştırmada atılabilecek adım sayısını **`recursion_limit`** ayarıyla sınırlar. Sınıra ulaşılınca bir `GraphRecursionError` fırlatılır ve graf durdurulur. `invoke`'un ikinci argümanı, çalıştırmaya özel ayarları içeren bir **yapılandırma** (config) sözlüğüdür; sınırı orada belirledik.

Bu güvenlik ağını hafife almayın. LangGraph'ın bu sürümünde varsayılan sınır 10.007 adım gibi çok yüksek bir değer. Model çağıran döngülerde bu, ciddi bir faturaya dönüşebilir. Model çağıran her döngüde iki önlem alın: Durumda bir sayaçla kendi mantıksal sınırınızı koyun (yukarıdaki `deneme` gibi) ve `recursion_limit`'i makul bir değere indirin.

## 14.4 Paralel kollar

Bir seyahat planlayıcısı, hava durumunu, otelleri ve etkinlikleri araştırmalı. Bu üç iş birbirinden bağımsız; birinin sonucu diğerini etkilemiyor. Onları sırayla yapmak yerine aynı anda yapalım:

**Dosya:** `kod/bolum14/paralel_dallar.py`

```python
import operator
import time
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    sehir: str
    bilgiler: Annotated[list[str], operator.add]
    plan: str


def hava_durumu(state: Durum) -> dict:
    time.sleep(0.5)                                 # yavaş bir servis çağrısı
    return {"bilgiler": ["hava: 24°C, güneşli"]}


def oteller(state: Durum) -> dict:
    time.sleep(0.5)
    return {"bilgiler": ["otel: 3 uygun seçenek"]}


def etkinlikler(state: Durum) -> dict:
    time.sleep(0.5)
    return {"bilgiler": ["etkinlik: caz festivali"]}


def plani_yaz(state: Durum) -> dict:
    return {"plan": f"{state['sehir']} planı -> " + " | ".join(sorted(state["bilgiler"]))}


kurucu = StateGraph(Durum)
for dugum in [hava_durumu, oteller, etkinlikler, plani_yaz]:
    kurucu.add_node(dugum)
for kol in ["hava_durumu", "oteller", "etkinlikler"]:
    kurucu.add_edge(START, kol)                     # dağıl (fan-out)
kurucu.add_edge(["hava_durumu", "oteller", "etkinlikler"], "plani_yaz")   # birleş (fan-in)
kurucu.add_edge("plani_yaz", END)
graf = kurucu.compile()

bas = time.perf_counter()
sonuc = graf.invoke({"sehir": "İzmir", "bilgiler": []})
print(sonuc["plan"])
print(f"Süre: {time.perf_counter() - bas:.1f} sn")
```

*Çıktı:*

```text
İzmir planı -> etkinlik: caz festivali | hava: 24°C, güneşli | otel: 3 uygun seçenek
Süre: 0.5 sn
```

Her kol yarım saniye sürüyor, ama toplam süre bir buçuk değil yarım saniye. İki yapı taşı kullandık:

- **Dağılma** (fan-out): `START`'tan üç ayrı kenar çıkardık. LangGraph bu üç düğümü aynı süper adımda (13. bölüm), paralel olarak çalıştırdı. Bu bir düğümden de yapılabilir: Bir düğümden birden fazla kenar çıkarsa, gösterdikleri düğümler birlikte çalışır.
- **Birleşme** (fan-in): `add_edge(["hava_durumu", "oteller", "etkinlikler"], "plani_yaz")`. İlk argümanın bir **liste** olduğuna dikkat edin. Bu yazım, "`plani_yaz` düğümü, listedeki düğümlerin **hepsi** bittiğinde çalışsın" demektir.

Üç kol da aynı `bilgiler` alanına yazdığı için alanın bir reducer'ı (`operator.add`) var. 13. bölümde gördüğünüz gibi, reducer olmasaydı LangGraph hata verirdi. Paralel kolların sonuçları reducer'a hangi sırayla ulaşacağına güvenmemek için de `plani_yaz` içinde listeyi sıraladık.

> **Not:** Örnekteki düğümler senkron (`time.sleep`) olmasına rağmen paralel çalıştı; LangGraph senkron düğümleri ayrı iş parçacıklarında yürütür. Gerçek ağ çağrıları yapan düğümleri ise 12. bölümde gördüğünüz gibi asenkron yazıp grafı `ainvoke` ile çalıştırmak daha verimlidir.

### Birleşme tuzağı

Kollar farklı uzunluktaysa birleşmeyi doğru yazmak önemlidir. Bir kolun tek, diğerinin iki düğümden oluştuğu bir grafta iki yazımı karşılaştıralım:

**Dosya:** `kod/bolum14/birlesme_tuzagi.py`

```python
import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    adimlar: Annotated[list[str], operator.add]


def kisa_kol(state: Durum) -> dict:
    return {"adimlar": ["kısa kol"]}


def uzun_kol_1(state: Durum) -> dict:
    return {"adimlar": ["uzun kol 1"]}


def uzun_kol_2(state: Durum) -> dict:
    return {"adimlar": ["uzun kol 2"]}


def birlestir(state: Durum) -> dict:
    print(f"    birlestir çalıştı, o ana kadar: {state['adimlar']}")
    return {"adimlar": ["birleştir"]}


def graf_kur(liste_ile: bool):
    kurucu = StateGraph(Durum)
    for dugum in [kisa_kol, uzun_kol_1, uzun_kol_2, birlestir]:
        kurucu.add_node(dugum)
    kurucu.add_edge(START, "kisa_kol")
    kurucu.add_edge(START, "uzun_kol_1")
    kurucu.add_edge("uzun_kol_1", "uzun_kol_2")
    if liste_ile:
        kurucu.add_edge(["kisa_kol", "uzun_kol_2"], "birlestir")   # ikisini de bekle
    else:
        kurucu.add_edge("kisa_kol", "birlestir")                  # ayrı ayrı kenarlar
        kurucu.add_edge("uzun_kol_2", "birlestir")
    kurucu.add_edge("birlestir", END)
    return kurucu.compile()


print("Ayrı kenarlarla:")
graf_kur(liste_ile=False).invoke({"adimlar": []})
print("Liste ile:")
graf_kur(liste_ile=True).invoke({"adimlar": []})
```

*Çıktı:*

```text
Ayrı kenarlarla:
    birlestir çalıştı, o ana kadar: ['kısa kol', 'uzun kol 1']
    birlestir çalıştı, o ana kadar: ['kısa kol', 'uzun kol 1', 'birleştir', 'uzun kol 2']
Liste ile:
    birlestir çalıştı, o ana kadar: ['kısa kol', 'uzun kol 1', 'uzun kol 2']
```

**Ayrı kenarlarla** (`add_edge("kisa_kol", "birlestir")` ve `add_edge("uzun_kol_2", "birlestir")`), `birlestir` düğümü **iki kez** çalıştı: Önce kısa kol bittiğinde (uzun kol henüz yarıdayken), sonra uzun kol bittiğinde. Çünkü ayrı kenarlar "bu düğümlerden **herhangi biri** bittiğinde çalış" anlamına gelir. **Liste ile** yazıldığında ise `birlestir`, iki kolun da bitmesini bekleyip bir kez çalıştı.

Bir birleştirme düğümünün bütün kolların sonucunu görmesi gerekiyorsa her zaman liste yazımını kullanın. (Bir diğer yol, düğümü `add_node(birlestir, defer=True)` ile eklemektir; `defer`, düğümün çalışmasını bekleyen bütün diğer işler bitene kadar erteler.)

## 14.5 `Command`: Güncelle ve yönlendir

Şimdiye kadar iki ayrı mekanizma kullandık: Düğümler durumu güncelledi, yönlendirme fonksiyonları yön seçti. Bazen bu ikisini aynı yerde yapmak daha doğaldır. Bir ödeme kontrolü düşünün: Bakiye yetersizse hem bir açıklama yazmak hem de "reddet" yoluna gitmek istersiniz. **`Command`** (komut) bunu sağlar:

**Dosya:** `kod/bolum14/command_ornegi.py`

```python
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class Durum(TypedDict):
    tutar: float
    bakiye: float
    sonuc: str


def odeme_kontrol(state: Durum) -> Command[Literal["odemeyi_al", "reddet"]]:
    if state["tutar"] <= state["bakiye"]:
        return Command(goto="odemeyi_al")
    eksik = state["tutar"] - state["bakiye"]
    return Command(update={"sonuc": f"{eksik:.2f} TL eksik"}, goto="reddet")


def odemeyi_al(state: Durum) -> dict:
    return {"bakiye": state["bakiye"] - state["tutar"], "sonuc": "ödeme alındı"}


def reddet(state: Durum) -> dict:
    return {"sonuc": f"reddedildi ({state['sonuc']})"}


kurucu = StateGraph(Durum)
kurucu.add_node("odeme_kontrol", odeme_kontrol)
kurucu.add_node("odemeyi_al", odemeyi_al)
kurucu.add_node("reddet", reddet)
kurucu.add_edge(START, "odeme_kontrol")
kurucu.add_edge("odemeyi_al", END)
kurucu.add_edge("reddet", END)
graf = kurucu.compile()

print(graf.invoke({"tutar": 250, "bakiye": 1000, "sonuc": ""}))
print(graf.invoke({"tutar": 1250, "bakiye": 1000, "sonuc": ""}))
print([s.strip() for s in graf.get_graph().draw_mermaid().splitlines() if "-.->" in s])
```

*Çıktı:*

```text
{'tutar': 250, 'bakiye': 750, 'sonuc': 'ödeme alındı'}
{'tutar': 1250, 'bakiye': 1000, 'sonuc': 'reddedildi (250.00 TL eksik)'}
['odeme_kontrol -.-> odemeyi_al;', 'odeme_kontrol -.-> reddet;']
```

`odeme_kontrol` düğümü bir sözlük yerine bir `Command` nesnesi döndürüyor:

- **`update`**: Duruma uygulanacak güncelleme (bir düğümün normalde döndürdüğü sözlük).
- **`goto`**: Bir sonraki düğümün adı.

Grafa `odeme_kontrol`'den çıkan hiçbir kenar eklemediğimize dikkat edin; yönü `Command` belirliyor. Dönüş tipindeki `Command[Literal["odemeyi_al", "reddet"]]`, koşullu kenarlardaki `Literal` ile aynı işi görür: LangGraph'a olası hedefleri bildirir. Çıktının son satırında kesikli kenarların doğru çizildiğini görüyorsunuz.

Ne zaman koşullu kenar, ne zaman `Command`? Basit bir kural: Yön kararı, düğümün yaptığı işin doğal bir parçasıysa ve düğüm aynı anda bir şeyler de yazıyorsa `Command` daha okunaklıdır. Yönlendirme, düğümlerden bağımsız bir karar mantığıysa (ve onu ayrıca test etmek istiyorsanız) koşullu kenar daha temizdir. `Command` ile 17. bölümde bir kez daha karşılaşacağız: Duraklatılmış bir grafı bir insanın kararıyla sürdürmek için.

## 14.6 Büyük resim: Ajanın iskeleti

Bu bölümde öğrendiklerinizi bir araya getirin: Bir düğüm modeli çağırıyor, bir koşullu kenar modelin yanıtına bakıp "araç mı istedi, yoksa cevap mı verdi?" diye karar veriyor; araç istediyse bir başka düğüm aracı çalıştırıyor ve bir kenar tekrar modele dönüyor. Model cevap verdiğinde döngü `END` ile bitiyor.

```text
START → model ─┬─(araç istedi)→ araçlar ─┐
         ↑     └─(cevap verdi)→ END      │
         └───────────────────────────────┘
```

Bu, 11. bölümde tarif ettiğimiz ajan döngüsünün ta kendisi. Bir sonraki bölümde bu iskelete gerçek araçlar takacağız.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| Grafın çizimi koşullu kenarın hedeflerini göstermiyor | Yönlendirme fonksiyonunun dönüş tipi belirtilmemiş | Dönüş tipini `Literal[...]` ile yazın (ya da bir yol sözlüğü verin) |
| `GraphRecursionError: Recursion limit of N reached` | Döngünün çıkış koşulu hiç sağlanmıyor | Çıkış koşulunu kontrol edin; durumda bir sayaçla mantıksal sınır koyun |
| Model çağıran döngü beklenenden çok uzun sürüyor ve pahalıya patlıyor | Varsayılan `recursion_limit` çok yüksek, mantıksal sınır yok | `{"recursion_limit": 25}` gibi bir değer verin; deneme sayacı ekleyin |
| Birleştirme düğümü birden fazla kez çalışıyor | Kollar ayrı `add_edge` çağrılarıyla bağlanmış | `add_edge(["kol1", "kol2"], "birlestir")` liste yazımı |
| `InvalidUpdateError` paralel kollarda | Kollar reducer'sız bir alana aynı adımda yazıyor | Alana reducer ekleyin |
| `Command` döndüren düğümden sonra graf beklenmedik bir yere gidiyor | Düğümden çıkan ayrıca bir normal kenar da var | `Command` kullanan düğüme ayrıca kenar eklemeyin |

## Özet

- **Koşullu kenar**, bir yönlendirme fonksiyonunun durumu okuyup bir sonraki düğümün adını (ya da `END`) döndürmesiyle çalışır: `add_conditional_edges(kaynak, fonksiyon)`. Dönüş tipini `Literal` ile yazmak, LangGraph'ın olası hedefleri bilmesini sağlar.
- **Yönlendirme** kalıbında karar bir modele bırakılabilir; yapılandırılmış çıktı, kararın her zaman geçerli olmasını sağlar. Belirsiz kararlar çoğu zaman belirsiz talimatlardan kaynaklanır.
- Koşullu bir kenar daha önceki bir düğüme dönerse **döngü** oluşur. **Değerlendirici-iyileştirici** kalıbı, üretimi geri bildirimle tekrarlar. Her döngünün mantıksal bir çıkışı olmalıdır; `recursion_limit` son güvenlik ağıdır (varsayılanı çok yüksektir).
- Bir düğümden birden fazla kenar çıkarsa hedefler **paralel** çalışır (dağılma). `add_edge([...], hedef)` liste yazımı, hedefin bütün kolları beklemesini sağlar (birleşme). Aynı alana yazan paralel kollar reducer gerektirir.
- **`Command(update=..., goto=...)`**, bir düğümün durumu güncellemesini ve yönü seçmesini tek adımda yapar.
- Model düğümü + koşullu kenar + araç düğümü + geri dönen kenar = **ajan döngüsü**.

## Alıştırmalar

1. **Sayı tahmin oyunu.** 3. bölümdeki tahmin oyununu bir LangGraph döngüsü olarak yeniden yazın. Durumda gizli sayı, son tahmin, ipucu ve deneme sayısı olsun. `tahmin_et` düğümü, ikili arama mantığıyla (alt ve üst sınırın ortası) bir tahmin üretsin; `degerlendir` düğümü "büyük", "küçük" ya da "doğru" ipucu versin; bir yönlendirme fonksiyonu doğru tahminde ya da 10 denemede `END`'e gitsin. Gizli sayı 37 iken kaç denemede bulunduğunu yazdırın.
2. **Dil algılayıcı.** Gelen bir metnin dilini bir modelle (yapılandırılmış çıktı) `"türkçe"`, `"ingilizce"` ya da `"diğer"` olarak sınıflandıran ve buna göre üç farklı düğüme yönlendiren bir graf kurun: Türkçe metinler olduğu gibi özetlensin, İngilizce metinler önce Türkçeye çevrilsin sonra özetlensin, diğer diller için "desteklenmeyen dil" yanıtı verilsin. (İpucu: İngilizce yolunda `cevir` düğümünden `ozetle` düğümüne normal bir kenar gider.)
3. **Paralel değerlendirme.** Bir ürün açıklaması metnini aynı anda üç farklı açıdan değerlendiren bir graf kurun: `dilbilgisi`, `ton` ve `uzunluk` düğümleri paralel çalışsın. İlk ikisi modeli kullanarak 1–10 arası bir puan ve kısa bir yorum versin (yapılandırılmış çıktı), `uzunluk` ise kodla kelime sayısını değerlendirsin. Bir `rapor` düğümü üç değerlendirmeyi birleştirsin. Değerlendirmeleri bir sözlük reducer'ıyla toplayın.
4. **`Command` ile onay akışı.** Bir izin talebi grafı kurun: `kontrol` düğümü talep edilen gün sayısına bakarak `Command` ile yön seçsin: 0 veya daha az gün geçersizdir (`reddet`, gerekçeyle), 3 güne kadar otomatik onaylanır (`onayla`), daha fazlası yönetici onayına gider (`yoneticiye_gonder`). Her yol durumda bir `sonuc` alanı yazsın. Grafın Mermaid çiziminde kesikli kenarları kontrol edin.

Çözümler: `kod/cozumler/bolum14.py`
