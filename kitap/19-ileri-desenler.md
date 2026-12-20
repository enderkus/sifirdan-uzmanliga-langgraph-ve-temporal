# Bölüm 19: İleri Desenler

Şimdiye kadar öğrendiklerinizle tek bir ajanı ya da tek bir iş akışını baştan sona kurabiliyorsunuz. Ama uygulamalar büyüdükçe yeni sorular ortaya çıkar: Yüzlerce düğümlük bir grafı nasıl düzenli tutarım? Sayısını önceden bilmediğim işleri nasıl paralel çalıştırırım? Tek bir ajanın kaldıramayacağı kadar geniş bir görevi birden fazla uzman ajana nasıl bölerim? Ve her şeyi graf olarak çizmek zorunda mıyım?

Bu bölümde bu soruların cevabı olan dört deseni öğreneceksiniz:

- **Alt graflar**: Büyük grafları küçük, yeniden kullanılabilir parçalara bölmek
- **`Send` ile map-reduce**: Sayısı çalışma anında belli olan işleri paralel yürütüp sonuçları birleştirmek
- **Çoklu ajan**: Bir yöneticinin uzman ajanlar arasında iş dağıttığı sistemler
- **Functional API**: Graf çizmeden, sıradan Python fonksiyonlarıyla LangGraph'ın bütün yeteneklerini kullanmak

## 19.1 Alt graflar

Büyük bir programı fonksiyonlara, modüllere ve paketlere ayırdığınız gibi (5. ve 6. bölümler), büyük bir grafı da daha küçük graflara ayırabilirsiniz. Derlenmiş bir graf da bir Runnable olduğu için (12. bölüm), onu başka bir grafa **doğrudan bir düğüm olarak** ekleyebilirsiniz:

**Dosya:** `kod/bolum19/alt_graf.py`

```python
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


# --- Alt graf: metin ön işleme ---
class OnIsleme(TypedDict):
    metin: str
    temiz_metin: str


def bosluklari_duzelt(state: OnIsleme) -> dict:
    return {"temiz_metin": " ".join(state["metin"].split())}


def noktalama_ekle(state: OnIsleme) -> dict:
    metin = state["temiz_metin"]
    return {"temiz_metin": metin if metin.endswith((".", "!", "?")) else metin + "."}


alt_kurucu = StateGraph(OnIsleme)
alt_kurucu.add_sequence([bosluklari_duzelt, noktalama_ekle])
alt_kurucu.add_edge(START, "bosluklari_duzelt")
alt_kurucu.add_edge("noktalama_ekle", END)
on_isleme_grafi = alt_kurucu.compile()


# --- Ana graf: alt grafı bir düğüm olarak kullanır ---
class Durum(TypedDict):
    metin: str
    temiz_metin: str          # alt grafla ortak alan
    kelime_sayisi: int


def say(state: Durum) -> dict:
    return {"kelime_sayisi": len(state["temiz_metin"].split())}


kurucu = StateGraph(Durum)
kurucu.add_node("on_isleme", on_isleme_grafi)       # derlenmiş graf = düğüm
kurucu.add_node("say", say)
kurucu.add_edge(START, "on_isleme")
kurucu.add_edge("on_isleme", "say")
kurucu.add_edge("say", END)
graf = kurucu.compile()

girdi = {"metin": "  alt   graflar  büyük   sistemleri  düzenler "}
print(graf.invoke(girdi))

print("\nAlt graf adımları da görünsün (subgraphs=True):")
for parca in graf.stream(girdi, stream_mode="updates", subgraphs=True, version="v2"):
    konum = " > ".join(ad.split(":")[0] for ad in parca["ns"]) or "ana graf"
    print(f"  [{konum}] {parca['data']}")
```

*Çıktı:*

```text
{'metin': '  alt   graflar  büyük   sistemleri  düzenler ', 'temiz_metin': 'alt graflar büyük sistemleri düzenler.', 'kelime_sayisi': 5}

Alt graf adımları da görünsün (subgraphs=True):
  [on_isleme] {'bosluklari_duzelt': {'temiz_metin': 'alt graflar büyük sistemleri düzenler'}}
  [on_isleme] {'noktalama_ekle': {'temiz_metin': 'alt graflar büyük sistemleri düzenler.'}}
  [ana graf] {'on_isleme': {'metin': '  alt   graflar  büyük   sistemleri  düzenler ', 'temiz_metin': 'alt graflar büyük sistemleri düzenler.'}}
  [ana graf] {'say': {'kelime_sayisi': 5}}
```

`on_isleme_grafi` kendi başına çalışabilen, iki düğümlü bir graf. Ana grafa `add_node("on_isleme", on_isleme_grafi)` ile eklediğimizde, ana grafın gözünde tek bir düğüm oluyor. Ana graf ve alt graf **ortak bir alanı** paylaşıyor: `temiz_metin`. Alt graf, ana grafın durumundan kendi şemasındaki alanları (`metin`, `temiz_metin`) okuyor; bittiğinde güncellediği ortak alanlar ana grafın durumuna yazılıyor. `kelime_sayisi` gibi yalnızca ana grafta olan alanlar alt grafa hiç gitmiyor.

Normalde akış, alt grafın içini bir "kara kutu" olarak gösterir: Yalnızca `on_isleme` düğümünün bittiğini görürsünüz. `stream(..., subgraphs=True)` ile alt grafın kendi adımları da akışa katılır. `version="v2"` biçiminde her parçanın `ns` (namespace, ad alanı) alanı, parçanın hangi alt graftan geldiğini söyler: Ana graf için boş bir demet, alt graf için `("on_isleme:<kimlik>",)` gibi bir yol. Örnekte kimlik kısmını atıp yalnızca adı yazdırdık.

Alt grafların faydaları, fonksiyonların faydalarıyla aynıdır: **düzen** (her alt graf tek bir işi yapar), **yeniden kullanım** (aynı ön işleme alt grafı birden fazla ana grafta kullanılabilir), **ayrı test** (alt grafı tek başına `invoke` edip deneyebilirsiniz) ve **ekip çalışması** (farklı kişiler farklı alt grafları geliştirebilir).

### Farklı şemalı alt graflar

Alt grafın durumu ana grafınkiyle hiç ortak alan paylaşmıyorsa ne olacak? O zaman alt grafı bir düğümün **içinden**, sıradan bir fonksiyon gibi çağırırsınız ve girdisini, çıktısını kendiniz dönüştürürsünüz:

**Dosya:** `kod/bolum19/farkli_durumlu_alt_graf.py`

```python
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


# --- Alt graf: kendi durum şeması olan bir "birim çevirici" ---
class Cevirici(TypedDict):
    deger: float
    birim: str
    sonuc: str


def cevir(state: Cevirici) -> dict:
    oranlar = {"mil": ("km", 1.609), "inç": ("cm", 2.54), "libre": ("kg", 0.4536)}
    hedef, oran = oranlar[state["birim"]]
    return {"sonuc": f"{state['deger'] * oran:.1f} {hedef}"}


alt_kurucu = StateGraph(Cevirici)
alt_kurucu.add_node("cevir", cevir)
alt_kurucu.add_edge(START, "cevir")
alt_kurucu.add_edge("cevir", END)
cevirici = alt_kurucu.compile()


# --- Ana graf: tamamen farklı alanlara sahip ---
class Urun(TypedDict):
    ad: str
    agirlik_libre: float
    ekran_inc: float
    etiket: str


def etiket_yaz(state: Urun) -> dict:
    # Alt grafı bir düğümün içinden, kendi şemasına uygun girdiyle çağırıyoruz
    agirlik = cevirici.invoke({"deger": state["agirlik_libre"], "birim": "libre"})["sonuc"]
    ekran = cevirici.invoke({"deger": state["ekran_inc"], "birim": "inç"})["sonuc"]
    return {"etiket": f"{state['ad']}: {agirlik}, ekran {ekran}"}


kurucu = StateGraph(Urun)
kurucu.add_node("etiket_yaz", etiket_yaz)
kurucu.add_edge(START, "etiket_yaz")
kurucu.add_edge("etiket_yaz", END)
graf = kurucu.compile()

print(graf.invoke({"ad": "Dizüstü X", "agirlik_libre": 3.3, "ekran_inc": 14})["etiket"])
```

*Çıktı:*

```text
Dizüstü X: 1.5 kg, ekran 35.6 cm
```

`etiket_yaz` düğümü, ana grafın durumundan alt grafın beklediği girdiyi (`deger`, `birim`) hazırlıyor, alt grafı iki kez çağırıyor ve sonuçlarını kendi alanına (`etiket`) yazıyor. Bu yaklaşım daha esnektir: Alt graf, ana grafın yapısından tamamen bağımsız kalır. Çoklu ajan sistemlerinde, her ajanın kendi özel mesaj geçmişine sahip olmasını istediğinizde tam olarak böyle yaparsınız; 19.3'te göreceğiz.

## 19.2 `Send` ile map-reduce

14\. bölümde paralel kolları `add_edge` ile, yani **önceden** çizerek kurmuştuk: Hava durumu, otel ve etkinlik için üç ayrı düğüm. Peki kaç paralel iş olacağını önceden bilmiyorsanız? Kullanıcı bazen iki, bazen yirmi belge yükleyebilir ve her belgenin ayrı ayrı işlenmesini isteyebilirsiniz.

Bunun için **`Send`** kullanılır. Bir yönlendirme fonksiyonu tek bir düğüm adı yerine bir `Send` nesneleri listesi döndürebilir. Her `Send`, belirli bir düğüme, **kendine özel bir durumla** gönderilen bir görevdir:

**Dosya:** `kod/bolum19/send_temel.py`

```python
import operator
import time
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send


class Durum(TypedDict):
    dosyalar: list[str]
    sonuclar: Annotated[list[str], operator.add]


class DosyaDurumu(TypedDict):      # her işçinin kendi küçük durumu
    dosya: str


def dagit(state: Durum) -> list[Send]:
    # Her dosya için 'isle' düğümüne ayrı bir görev gönder
    return [Send("isle", {"dosya": d}) for d in state["dosyalar"]]


def isle(state: DosyaDurumu) -> dict:
    time.sleep(0.5)                                  # yavaş bir iş
    return {"sonuclar": [f"{state['dosya']}: {len(state['dosya'])} karakter"]}


def raporla(state: Durum) -> dict:
    print(f"  raporla: {len(state['sonuclar'])} sonuç toplandı")
    return {}


kurucu = StateGraph(Durum)
kurucu.add_node("isle", isle)
kurucu.add_node("raporla", raporla)
kurucu.add_conditional_edges(START, dagit, ["isle"])
kurucu.add_edge("isle", "raporla")
kurucu.add_edge("raporla", END)
graf = kurucu.compile()

for dosyalar in (["a.txt", "rapor.pdf"], ["1.csv", "2.csv", "3.csv", "4.csv", "5.csv"]):
    bas = time.perf_counter()
    sonuc = graf.invoke({"dosyalar": dosyalar, "sonuclar": []})
    print(f"{len(dosyalar)} dosya, {time.perf_counter() - bas:.1f} sn: {sonuc['sonuclar']}")
```

*Çıktı:*

```text
  raporla: 2 sonuç toplandı
2 dosya, 0.5 sn: ['a.txt: 5 karakter', 'rapor.pdf: 9 karakter']
  raporla: 5 sonuç toplandı
5 dosya, 0.5 sn: ['1.csv: 5 karakter', '2.csv: 5 karakter', '3.csv: 5 karakter', '4.csv: 5 karakter', '5.csv: 5 karakter']
```

- `dagit` yönlendirme fonksiyonu, her dosya için `Send("isle", {"dosya": d})` üretiyor. Böylece `isle` düğümü, dosya sayısı kadar **paralel** çalışıyor.
- Her `isle` çağrısı ana grafın durumunu değil, kendisine gönderilen küçük durumu (`DosyaDurumu`) alıyor. Bir işçinin yalnızca kendi işine ait bilgiyi görmesi hem kodu sadeleştirir hem de gereksiz veri taşımayı önler.
- İşçilerin sonuçları, `operator.add` reducer'ı sayesinde `sonuclar` listesinde toplanıyor.
- `raporla` düğümü, bütün `isle` görevleri bittikten sonra **bir kez** çalışıyor.
- `add_conditional_edges(START, dagit, ["isle"])` çağrısındaki liste, 16. bölümde gördüğümüz gibi olası hedefleri LangGraph'a bildiriyor.

Süreye dikkat edin: İki dosya da beş dosya da yarım saniyede işlendi. İş sayısı arttıkça kazanç da artıyor.

Bu desenin genel adı **map-reduce**'tur (eşle-indirge): Önce bir işi parçalara bölüp her parçaya aynı işlemi uygularsınız (**map**), sonra sonuçları tek bir sonuçta birleştirirsiniz (**reduce**). Dil modelleriyle çok sık kullanılır: uzun bir belgenin bölümlerini ayrı ayrı özetleyip özetleri birleştirmek, yüzlerce müşteri yorumunu tek tek analiz edip bir rapor çıkarmak gibi:

**Dosya:** `kod/bolum19/map_reduce.py`

```python
import operator
from typing import Annotated, TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)

YORUMLAR = [
    "Kargo çok hızlı geldi ama kutu ezilmişti.",
    "Ürün harika, tam beklediğim gibi. Tekrar alırım!",
    "İki hafta sonra bozuldu, müşteri hizmetlerine ulaşamadım.",
    "Fiyatına göre gayet iyi, sadece rengi fotoğraftakinden biraz farklı.",
]


class Durum(TypedDict):
    yorumlar: list[str]
    analizler: Annotated[list[str], operator.add]
    rapor: str


class YorumDurumu(TypedDict):
    yorum: str


def dagit(state: Durum) -> list[Send]:
    return [Send("analiz_et", {"yorum": y}) for y in state["yorumlar"]]


def analiz_et(state: YorumDurumu) -> dict:                    # "map" adımı
    yanit = model.invoke(
        "Bu müşteri yorumunun duygusunu (olumlu/olumsuz/karışık) ve ana konusunu "
        f"'duygu - konu' biçiminde, tek satırda yaz:\n{state['yorum']}"
    )
    return {"analizler": [yanit.text.strip()]}


def raporla(state: Durum) -> dict:                            # "reduce" adımı
    liste = "\n".join(f"- {a}" for a in state["analizler"])
    yanit = model.invoke(f"Bu yorum analizlerinden iki cümlelik bir yönetici özeti çıkar:\n{liste}")
    return {"rapor": yanit.text.strip()}


kurucu = StateGraph(Durum)
kurucu.add_node("analiz_et", analiz_et)
kurucu.add_node("raporla", raporla)
kurucu.add_conditional_edges(START, dagit, ["analiz_et"])
kurucu.add_edge("analiz_et", "raporla")
kurucu.add_edge("raporla", END)
graf = kurucu.compile()

sonuc = graf.invoke({"yorumlar": YORUMLAR, "analizler": []})
print("Analizler:")
for analiz in sonuc["analizler"]:
    print(f"  - {analiz}")
print(f"\nYönetici özeti:\n{sonuc['rapor']}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Analizler:
  - karışık - kargo hızı ve paket hasarı
  - olumlu - ürün memnuniyeti
  - olumsuz - ürün kalitesi ve müşteri hizmetleri erişimi
  - karışık - ürün renginin fotoğraftan farklı olması

Yönetici özeti:
Müşteri memnuniyeti ürün genelinde olumlu olsa da, kargo hızı ve paket hasarı gibi lojistik sorunlar ile ürün renginin fotoğraftan farklı olması karışık geri bildirimlere yol açmaktadır. Ayrıca ürün kalitesi ve müşteri hizmetlerine erişim konularındaki şikayetlerin giderilmesi, genel deneyimi iyileştirmek için önceliklendirilmelidir.
```

Her yorum ayrı bir model çağrısıyla, kendi küçük bağlamında analiz edildi; `raporla` ise yalnızca kısa analizleri görerek özeti yazdı. Bin yorumu tek bir model çağrısına sığdırmaya çalışmak yerine bu yolu izlemek hem bağlam penceresini korur hem de her analizin kalitesini artırır: Model her seferinde tek bir yoruma odaklanır.

> **Not:** Paralel model çağrıları, kullandığınız API'nin **hız sınırlarına** (rate limit) takılabilir. Çok sayıda `Send` ile çalışırken hata alırsanız, yeniden deneme ayarlarına (11. bölüm) ve eşzamanlılığı sınırlamaya (`invoke`'un yapılandırmasındaki `max_concurrency` anahtarı) bakın. Kitabın Üçüncü Kısmı'nda Temporal ile bu tür sınırları çok daha sağlam biçimde yöneteceğiz.

## 19.3 Çoklu ajan sistemleri

Tek bir ajana çok fazla araç ve çok geniş bir görev verdiğinizde performansı düşer: Hangi aracı ne zaman kullanacağını şaşırır, sistem istemi uzayıp karmaşıklaşır, bağlam penceresi alakasız bilgilerle dolar. Bir şirkette her işi tek bir kişiye yaptırmadığınız gibi, karmaşık görevleri de **uzman ajanlara** bölebilirsiniz.

En yaygın çoklu ajan desenlerinden biri **yönetici** (supervisor) desenidir: Bir yönetici ajan isteği değerlendirir, hangi uzmanın çalışması gerektiğine karar verir, uzmana bir görev verir, raporunu alır ve iş bitene kadar bunu tekrarlar:

**Dosya:** `kod/bolum19/yonetici_ajan.py`

```python
import operator
from typing import Annotated, Literal, TypedDict

from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command
from pydantic import BaseModel, Field

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


# --- Uzmanların araçları ---
@tool
def hava_tahmini(sehir: str) -> str:
    """Bir şehrin önümüzdeki hafta sonu için hava tahminini döndürür."""
    return "Cumartesi 22°C güneşli, pazar 19°C hafif yağmurlu"


@tool
def otel_fiyati(sehir: str) -> str:
    """Bir şehirdeki ortalama bir otelin gecelik fiyatını (TL) döndürür."""
    return "gecelik ortalama 3.200 TL"


# --- Uzman ajanlar: her biri kendi araçlarıyla, kendi görevine odaklı ---
KURAL = " Yalnızca sana verilen görevi yap; araç sonucuna dayan. Tek cümle yaz, biçimlendirme kullanma."
hava_uzmani = create_agent(model, [hava_tahmini], system_prompt="Hava durumu uzmanısın." + KURAL)
butce_uzmani = create_agent(model, [otel_fiyati], system_prompt="Konaklama bütçesi uzmanısın." + KURAL)
UZMANLAR = {"hava_uzmani": hava_uzmani, "butce_uzmani": butce_uzmani}


class Durum(TypedDict):
    istek: str
    gorev: str                                      # yöneticinin sıradaki uzmana verdiği görev
    raporlar: Annotated[list[str], operator.add]
    cevap: str


class Karar(BaseModel):
    sonraki: Literal["hava_uzmani", "butce_uzmani", "bitir"]
    gorev: str = Field(description="Seçilen uzmana verilecek tek cümlelik görev; bitir ise boş")


def yonetici(state: Durum) -> Command[Literal["hava_uzmani", "butce_uzmani", "sonuc_yaz"]]:
    raporlar = "\n".join(state["raporlar"]) or "(henüz rapor yok)"
    karar = model.with_structured_output(Karar, method="json_schema").invoke(
        "Sen bir seyahat ekibinin yöneticisisin. Ekibin:\n"
        "- hava_uzmani: hava tahmini verir\n"
        "- butce_uzmani: konaklama fiyatlarını verir\n"
        f"Kullanıcının isteği: {state['istek']}\n"
        f"Şu ana kadar gelen raporlar:\n{raporlar}\n"
        "İsteğin henüz karşılanmamış bir kısmı varsa onu ilgili uzmana görev olarak ver; "
        "zaten rapor vermiş bir uzmanı aynı konu için tekrar çağırma. "
        "İsteğin bütün kısımları karşılandıysa 'bitir' de."
    )
    print(f"[yönetici] {karar.sonraki}: {karar.gorev}")
    if karar.sonraki == "bitir" or len(state["raporlar"]) >= 4:   # güvenlik sınırı
        return Command(goto="sonuc_yaz")
    return Command(update={"gorev": karar.gorev}, goto=karar.sonraki)


def uzman_dugumu(ad: str):
    def dugum(state: Durum) -> Command[Literal["yonetici"]]:
        sonuc = UZMANLAR[ad].invoke({"messages": [("user", state["gorev"])]})
        rapor = sonuc["messages"][-1].text.strip()
        print(f"[{ad}] {rapor}")
        return Command(update={"raporlar": [f"{ad}: {rapor}"]}, goto="yonetici")
    return dugum


def sonuc_yaz(state: Durum) -> dict:
    yanit = model.invoke(
        f"Kullanıcının isteği: {state['istek']}\nUzman raporları:\n" + "\n".join(state["raporlar"])
        + "\nBu raporlara dayanarak kullanıcıya iki cümlelik bir öneri yaz."
    )
    return {"cevap": yanit.text.strip()}


kurucu = StateGraph(Durum)
kurucu.add_node("yonetici", yonetici)
kurucu.add_node("hava_uzmani", uzman_dugumu("hava_uzmani"))
kurucu.add_node("butce_uzmani", uzman_dugumu("butce_uzmani"))
kurucu.add_node("sonuc_yaz", sonuc_yaz)
kurucu.add_edge(START, "yonetici")
kurucu.add_edge("sonuc_yaz", END)
graf = kurucu.compile()

sonuc = graf.invoke(
    {"istek": "Bu hafta sonu iki gece Çanakkale'ye gitmek istiyorum. Hava nasıl, konaklama kaç para tutar?",
     "raporlar": []},
    {"recursion_limit": 15},
)
print(f"\nCevap: {sonuc['cevap']}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
[yönetici] hava_uzmani: Çanakkale'ye bu hafta sonu gidilecek. Bu hafta sonu Çanakkale'de hava durumu nasıl olacak? İki günlük hava tahmini ver.
[hava_uzmani] Cumartesi günü Çanakkale'de hava güneşli ve 22 derece olacak, pazar günü ise hafif yağmurlu geçecek ve sıcaklık 19 dereceye düşecek.
[yönetici] butce_uzmani: Kullanıcı bu hafta sonu iki gece Çanakkale'ye gitmek istiyor. Çanakkale'de iki gecelik konaklama fiyatlarını öğrenip raporla.
[butce_uzmani] Çanakkale'de iki gecelik konaklama için ödeyeceğiniz ortalama tutar 6.400 TL'dir.
[yönetici] bitir: Tüm kısımlar karşılandı.

Cevap: Hafta sonu Çanakkale'ye gitmeyi planlıyorsanız, Cumartesi güneşli ve 22 derecelik havasıyla dışarıyı keşfetmek için ideal bir gün olacak; ancak Pazar günü hafif yağmurlu geçtiği için yanınıza yağmurluk almayı unutmayın. İki gecelik konaklama için ortalama 6.400 TL gibi bir bütçe ayırmanız gerekecek, bu nedenle erken rezervasyon yaparak daha uygun fiyatlar bulabilirsiniz.
```

Bu sistemde bu bölüme kadar öğrendiğiniz neredeyse her şey bir arada:

- **Uzmanlar**, 15. bölümdeki `create_agent` ile kurulmuş, her biri yalnızca kendi araçlarına sahip küçük ajanlar. Her uzman ana grafa bir düğümün içinden, kendi mesaj geçmişiyle çağrılıyor; yani 19.1'deki "farklı şemalı alt graf" deseni. Uzmanın kendi içinde yaptığı araç çağrıları ana grafın durumunu kirletmiyor; ana grafa yalnızca son raporu dönüyor.
- **Yönetici**, kararını yapılandırılmış çıktıyla (11. bölüm) veriyor ve yönü `Command` ile seçiyor (14. bölüm). Uzmanlar da işleri bitince `Command(goto="yonetici")` ile kontrolü yöneticiye geri veriyor.
- **Raporlar**, reducer'lı bir listede birikiyor (13. bölüm).
- **Güvenlik sınırları**: Kodda en fazla dört rapor kontrolü ve çalıştırmada `recursion_limit` (14. bölüm). Bir yöneticinin uzmanları sonsuz bir döngüde birbirine yönlendirmesi, çoklu ajan sistemlerinin bilinen bir sorunudur.

Bu örneğin ilk sürümü öğretici biçimde başarısız oldu. Yöneticiye uzmanları tanıtmamış ve uzmanlara kullanıcının isteğini **olduğu gibi** iletmiştim. Sonuç: Hava uzmanı, otel fiyatlarını da kendi bildiğince "tahmin ederek" uzun bir rapor yazdı, yönetici de bütçe uzmanını hiç çağırmadan aynı hava uzmanını üç kez çalıştırdı. Düzeltmek için iki şey yaptım. Birincisi, yöneticinin istemine ekibi ve görevlerini yazıp "zaten rapor vermiş bir uzmanı tekrar çağırma" dedim. İkincisi, yöneticinin her uzmana **kendine özel, tek cümlelik bir görev** vermesini sağladım (`gorev` alanı) ve uzmanlara "yalnızca sana verilen görevi yap, araç sonucuna dayan" talimatını ekledim. Ders şu: Çoklu ajan sistemlerinde her ajanın **neyi bildiği** ve **neyi bilmediği** dikkatle tasarlanmalıdır. Uzmanı odakta tutmanın en iyi yolu, ona yalnızca işini yapmak için gereken bilgiyi vermektir.

### Ne zaman çoklu ajan?

Çoklu ajan sistemleri etkileyicidir, ama her zaman doğru seçim değildir. Daha fazla model çağrısı, daha fazla maliyet ve gecikme, daha fazla hata noktası demektir. 11. bölümdeki ilke burada da geçerli: **Problemi çözen en basit yapıyla başlayın.** Tek bir ajan iyi araçlarla işi görüyorsa onu bölmeyin. Çoklu ajana şu durumlarda başvurun: Görev doğal olarak birbirinden bağımsız uzmanlık alanlarına ayrılıyorsa, tek bir ajanın araç sayısı ve talimatları yönetilemez hâle geldiyse, ya da alt görevler paralel yürütülebiliyorsa.

> **Devretme deseni:** Yönetici deseninin yanında bir de **devretme** (handoff) deseni vardır: Merkezi bir yönetici yerine, her ajan gerektiğinde kontrolü doğrudan başka bir ajana devreder. Örneğin bir karşılama ajanı, kullanıcının sorunu teknikse konuşmayı teknik destek ajanına devreder. LangGraph'ta bu genellikle, ajana verilen ve bir `Command(goto=...)` döndüren özel "devret" araçlarıyla yapılır.

## 19.4 Functional API

Şimdiye kadar her şeyi düğümler ve kenarlarla, yani bir **graf** olarak çizdik. Bu, karmaşık akışları görselleştirmek ve anlamak için güçlü bir yaklaşım. Ama bazen akışınız sıradan Python koduyla çok daha doğal ifade edilir: birkaç adım, bir `if`, bir döngü... LangGraph'ın **Functional API**'si (fonksiyonel arayüz), checkpointer, kesintiler ve akış gibi bütün yetenekleri, graf çizmeden, iki dekoratörle kullanmanızı sağlar:

**Dosya:** `kod/bolum19/fonksiyonel_api.py`

```python
import time

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import entrypoint, task
from langgraph.types import Command, interrupt


@task
def fiyat_getir(urun: str) -> float:
    print(f"  [görev] {urun} fiyatı getiriliyor")
    time.sleep(0.5)                                   # yavaş bir servis
    return {"kahve": 180.0, "çay": 95.0, "kurabiye": 60.0}[urun]


@entrypoint(checkpointer=InMemorySaver())
def siparis_akisi(urunler: list[str]) -> dict:
    # Görevler hemen başlar ve paralel çalışır; .result() sonucu bekler
    gelecekler = [fiyat_getir(u) for u in urunler]
    toplam = sum(g.result() for g in gelecekler)

    onay = interrupt(f"Toplam {toplam:.2f} TL. Sipariş onaylansın mı?")
    return {"toplam": toplam, "durum": "onaylandı" if onay == "evet" else "iptal"}


yapilandirma = {"configurable": {"thread_id": "siparis-1"}}

bas = time.perf_counter()
sonuc = siparis_akisi.invoke(["kahve", "çay", "kurabiye"], yapilandirma)
print(f"Durdu ({time.perf_counter() - bas:.1f} sn): {sonuc['__interrupt__'][0].value}")

print("Devam ediliyor (görevler yeniden çalışmayacak):")
print(siparis_akisi.invoke(Command(resume="evet"), yapilandirma))
```

*Çıktı:*

```text
  [görev] kahve fiyatı getiriliyor
  [görev] çay fiyatı getiriliyor  [görev] kurabiye fiyatı getiriliyor

Durdu (0.5 sn): Toplam 335.00 TL. Sipariş onaylansın mı?
Devam ediliyor (görevler yeniden çalışmayacak):
{'toplam': 335.0, 'durum': 'onaylandı'}
```

İki yapı taşı var:

- **`@task`** (görev): Bir iş birimini işaretler. Bir görev çağrıldığında hemen çalışmaz; arka planda başlatılır ve bir **gelecek** (future) nesnesi döndürür. Sonucuna `.result()` ile ulaşırsınız; sonuç hazır değilse beklenir. Örnekte üç fiyat görevini önce başlattık, sonra sonuçlarını topladık; görevler paralel çalıştığı için üç yarım saniyelik iş toplam yarım saniye sürdü.
- **`@entrypoint`** (giriş noktası): İş akışının ana fonksiyonunu işaretler. `checkpointer` parametresi alır; dekoratörün ürettiği nesne, derlenmiş bir graf gibi `invoke`, `stream` ve `get_state` metotlarına sahiptir.

En ilginç kısım, kesintiden sonra olanlar: Graf sürdürüldüğünde giriş noktası fonksiyonu **baştan** çalıştı (17. bölümdeki kural), ama fiyat görevleri **yeniden çalışmadı**: "fiyatı getiriliyor" satırları ikinci kez yazılmadı. Çünkü tamamlanmış görevlerin sonuçları checkpointer'a kaydedilmişti; fonksiyon yeniden çalışırken görev çağrıları bu kayıtlı sonuçları döndürdü. Yani yan etkili ya da pahalı işleri `@task` içine koymak, onları yeniden çalıştırmalardan korur.

Bu mekanizmayı aklınızın bir köşesine yazın: **Kodu baştan çalıştır, ama tamamlanmış adımların sonuçlarını kayıttan oku.** Kitabın Üçüncü Kısmı'nda Temporal'ın çalışma prensibini öğrendiğinizde aynı fikirle, çok daha güçlü bir biçimde, yeniden karşılaşacaksınız.

### Graf mı, fonksiyon mu?

İki arayüz aynı altyapı üzerinde çalışır ve aynı yetenekleri sunar; birbirlerinin içinde de kullanılabilirler (bir `@task` içinden bir graf çağırabilir, bir grafın düğümünde bir giriş noktası kullanabilirsiniz). Seçim çoğunlukla bir zevk ve okunabilirlik meselesidir:

- **Graph API**: Akış dallanıyor, döngüye giriyor ve birden fazla yoldan birleşiyorsa; akışı görselleştirmek ve ekiple paylaşmak istiyorsanız; durumun her adımda nasıl değiştiğini açıkça modellemek istiyorsanız.
- **Functional API**: Akış doğrusal ya da basit koşullardan ibaretse; mevcut bir Python kodunu az değişiklikle hafıza ve insan onayı yetenekleriyle donatmak istiyorsanız.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| Alt grafın yazdığı alan ana grafta görünmüyor | Alan yalnızca alt grafın şemasında var, ana grafta yok | Alanı ana grafın şemasına da ekleyin ya da alt grafı bir düğüm içinden çağırıp sonucu dönüştürün |
| Akışta alt grafın adımları görünmüyor | `subgraphs=True` verilmemiş | `stream(..., subgraphs=True)` |
| `Send` ile gönderilen işçi `KeyError` veriyor | İşçi düğümü ana grafın alanlarını okumaya çalışıyor, oysa yalnızca `Send` ile gönderilen durumu alır | İşçinin ihtiyaç duyduğu her şeyi `Send`'in durumuna koyun |
| Paralel işçilerin sonuçları birbirini siliyor | Sonuç alanında reducer yok | `Annotated[list, operator.add]` |
| Yönetici aynı uzmanı tekrar tekrar çağırıyor | Yönetici ekibi ve gelen raporları yeterince net görmüyor | Ekibi istemde tanıtın, raporları gösterin, kodda bir tekrar/sayı sınırı koyun |
| Uzman ajan görev alanı dışında "tahmin" yürütüyor | Uzmana bütün istek olduğu gibi verilmiş | Uzmana yalnızca kendi görevini verin; araç sonuçlarına dayanmasını isteyin |
| `@task` sonucu yerine bir gelecek nesnesi kullanılıyor | `.result()` çağrılmamış | `sonuc = gorev(x).result()` |

## Özet

- **Alt graflar** büyük grafları düzenler. Derlenmiş bir graf, ortak alanları paylaşıyorsa doğrudan düğüm olarak eklenir; şemalar farklıysa bir düğümün içinden çağrılıp girdisi ve çıktısı dönüştürülür. `stream(..., subgraphs=True)` alt grafların adımlarını da akıtır; `ns` alanı kaynağı söyler.
- **`Send`**, sayısı çalışma anında belli olan işleri paralel başlatır; her `Send` hedef düğüme kendine özel bir durum taşır. Sonuçlar reducer ile toplanır. Bu, **map-reduce** desenidir ve büyük veriyi dil modelleriyle işlemenin temel yoludur.
- **Çoklu ajan** sistemlerinde bir **yönetici**, uzman ajanlara görev dağıtır ve raporlarını toplar. Her ajanın bağlamını dar ve odaklı tutun; döngülere sınır koyun; gerekmedikçe çoklu ajana başvurmayın.
- **Functional API**, `@entrypoint` ve `@task` ile graf çizmeden LangGraph yeteneklerini sunar. Görevler paralel çalışır ve sonuçları kaydedilir; sürdürülen bir giriş noktası baştan çalışır ama tamamlanmış görevler yeniden çalışmaz.

## Alıştırmalar

1. **Yeniden kullanılabilir doğrulama alt grafı.** Bir e-posta adresini ve bir telefon numarasını doğrulayan, kendi şeması olan (`deger`, `tur`, `gecerli`, `mesaj`) bir alt graf yazın. Bir "üye kaydı" ana grafında bu alt grafı bir düğümün içinden iki kez (e-posta ve telefon için) çağırın ve iki sonucu birleştirip kaydın geçerli olup olmadığına karar verin.
2. **Paralel çeviri.** Bir cümleyi `Send` ile aynı anda beş farklı dile (İngilizce, Almanca, Fransızca, İspanyolca, Japonca) çeviren bir graf kurun. Her işçi `{"dil": ..., "metin": ...}` durumunu alsın. Sonuçları `dil: çeviri` biçiminde bir sözlük reducer'ında toplayın ve dillere göre alfabetik sırayla yazdırın.
3. **Üç uzmanlı yönetici.** 19.3'teki seyahat ekibine üçüncü bir uzman ekleyin: `etkinlik_uzmani` (bir `etkinlik_ara(sehir)` aracıyla). Kullanıcı yalnızca hava ve etkinlik sorduğunda yöneticinin bütçe uzmanını çağırmadığını, üçünü birden sorduğunda üçünü de çağırdığını gösterin.
4. **Functional API ile değerlendirici döngü.** 14. bölümdeki slogan yazma döngüsünü Functional API ile yeniden yazın: `slogan_yaz` ve `denetle` birer `@task` olsun, giriş noktası bir `for` döngüsüyle en fazla üç deneme yapsın. Graph API sürümüyle karşılaştırın: Hangisi size daha okunaklı geldi?

Çözümler: `kod/cozumler/bolum19.py`
