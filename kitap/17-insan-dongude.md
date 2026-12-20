# Bölüm 17: İnsan Döngüde

Bir hastanede, ilaç dozunu hesaplayan bir yazılım olduğunu düşünün. Yazılım hızlıdır, yorulmaz ve çoğu zaman doğru hesaplar. Ama hiçbir hastane, bir hemşire ya da eczacı kontrol etmeden o dozun hastaya verilmesine izin vermez. Hata olasılığı düşük olsa bile, bir hatanın bedeli çok yüksektir.

Yapay zekâ ajanları için de aynı ilke geçerlidir. Bir ajanın para göndermesi, bir müşteriye resmî bir e-posta yollaması, bir dosyayı silmesi ya da bir veritabanını güncellemesi gerektiğinde, son kararı bir insanın vermesini istersiniz. Bu yaklaşıma **insan döngüde** (human-in-the-loop) denir. Bu bölümde şunları öğreneceksiniz:

- `interrupt` ile bir grafı duraklatmak ve `Command(resume=...)` ile sürdürmek
- Duraklatılan düğümün **baştan** çalıştığını ve bunun ne anlama geldiğini
- Bir insanın modelin çıktısını onaylaması, düzenlemesi ya da reddetmesi
- Kullanıcıdan geçerli bir cevap alana kadar soru sormak
- Riskli araç çağrılarını onaya bağlamak; elle ve hazır bir ara katmanla
- Hata ayıklama için statik kesme noktaları

## 17.1 İlk kesinti

LangGraph'ta bir grafı duraklatmanın yolu, bir düğümün içinde **`interrupt`** (kesinti) fonksiyonunu çağırmaktır:

**Dosya:** `kod/bolum17/ilk_kesinti.py`

```python
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class Durum(TypedDict):
    taslak: str
    karar: str
    sonuc: str


def taslak_yaz(state: Durum) -> dict:
    return {"taslak": "Sayın Yılmaz, sözleşmenizi 1 Ocak itibarıyla feshediyoruz."}


def onay_iste(state: Durum) -> dict:
    karar = interrupt({"soru": "Bu e-posta gönderilsin mi?", "taslak": state["taslak"]})
    return {"karar": karar}


def gonder(state: Durum) -> dict:
    if state["karar"] == "evet":
        return {"sonuc": "e-posta gönderildi"}
    return {"sonuc": "gönderim iptal edildi"}


kurucu = StateGraph(Durum)
kurucu.add_sequence([taslak_yaz, onay_iste, gonder])
kurucu.add_edge(START, "taslak_yaz")
kurucu.add_edge("gonder", END)
graf = kurucu.compile(checkpointer=InMemorySaver())       # kesinti için checkpointer şart
yapilandirma = {"configurable": {"thread_id": "eposta-1"}}

# 1) Graf çalışır ve interrupt() noktasında durur
sonuc = graf.invoke({}, yapilandirma)
kesinti = sonuc["__interrupt__"][0]
print(f"Graf durdu. Sıradaki düğüm: {graf.get_state(yapilandirma).next}")
print(f"Soru  : {kesinti.value['soru']}")
print(f"Taslak: {kesinti.value['taslak']}")

# 2) Bir insan karar verir (burada klavyeden)
cevap = input("Cevabınız (evet/hayır): ")

# 3) Graf, insanın cevabıyla kaldığı yerden devam eder
sonuc = graf.invoke(Command(resume=cevap), yapilandirma)
print(f"Sonuç: {sonuc['sonuc']}")
```

*Çıktı:*

```text
Graf durdu. Sıradaki düğüm: ('onay_iste',)
Soru  : Bu e-posta gönderilsin mi?
Taslak: Sayın Yılmaz, sözleşmenizi 1 Ocak itibarıyla feshediyoruz.
Cevabınız (evet/hayır): hayır
Sonuç: gönderim iptal edildi
```

Akışı adım adım izleyelim:

1. **Duraklama.** `onay_iste` düğümü `interrupt(...)` çağırdığında graf orada durur. `interrupt`'a verdiğimiz değer (soru ve taslak içeren bir sözlük) dışarıya iletilir. Grafın o ana kadarki durumu checkpointer'a kaydedilir; bu yüzden kesintiler **checkpointer olmadan çalışmaz**.
2. **Bildirim.** `invoke` normal şekilde döner, ama sonuçta özel bir `__interrupt__` anahtarı bulunur. Bu anahtar, grafın neden durduğunu anlatan `Interrupt` nesnelerinin bir listesidir; her birinin `value` alanında `interrupt`'a verdiğimiz değer vardır. `get_state` ise sıradaki düğümün `onay_iste` olduğunu söyler: Graf, o düğümde bekliyor.
3. **Karar.** Bu noktada program istediği her şeyi yapabilir: kullanıcıya bir web sayfasında onay düğmesi göstermek, bir yöneticiye e-posta atmak, ya da örnekteki gibi klavyeden cevap beklemek. Grafın durumu güvenle saklandığı için bu bekleme saniyeler de sürebilir, günler de.
4. **Devam.** `graf.invoke(Command(resume=cevap), yapilandirma)` ile graf aynı thread'de sürdürülür. `interrupt(...)` çağrısı bu kez duraklamaz; `resume` ile verilen değeri **döndürür**. Düğüm bu değeri durumuna yazar ve graf normal akışına devam eder.

`interrupt`'ı, düğümün içinden dışarıya sorulan bir soru gibi düşünün: Soru `interrupt`'ın argümanıdır, cevap ise dönüş değeridir. Arada geçen sürede graf uyur.

Kesinti, 16. bölümdeki checkpointer'ın en güçlü uygulamalarından biridir. Uygulamanız onay beklerken yeniden başlatılsa bile (kalıcı bir checkpointer kullanıyorsanız) graf aynı thread kimliğiyle sürdürülebilir.

## 17.2 Düğüm baştan çalışır

Kesintilerle ilgili bilinmesi gereken en önemli kural şu: Graf sürdürüldüğünde, kesintinin olduğu düğüm **en baştan** yeniden çalışır. `interrupt` satırından değil, düğümün ilk satırından.

**Dosya:** `kod/bolum17/yeniden_calisma.py`

```python
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class Durum(TypedDict):
    tutar: int
    onay: bool


def odeme_onayi(state: Durum) -> dict:
    print(f"  [düğüm başladı] {state['tutar']} TL için SMS kodu gönderiliyor...")   # YAN ETKİ!
    onay = interrupt(f"{state['tutar']} TL'lik ödemeyi onaylıyor musunuz?")
    print(f"  [düğüm devam etti] onay = {onay}")
    return {"onay": onay}


kurucu = StateGraph(Durum)
kurucu.add_node("odeme_onayi", odeme_onayi)
kurucu.add_edge(START, "odeme_onayi")
kurucu.add_edge("odeme_onayi", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "odeme-1"}}

print("İlk çalıştırma:")
graf.invoke({"tutar": 500}, yapilandirma)
print("Devam:")
print(graf.invoke(Command(resume=True), yapilandirma))
```

*Çıktı:*

```text
İlk çalıştırma:
  [düğüm başladı] 500 TL için SMS kodu gönderiliyor...
Devam:
  [düğüm başladı] 500 TL için SMS kodu gönderiliyor...
  [düğüm devam etti] onay = True
{'tutar': 500, 'onay': True}
```

"SMS kodu gönderiliyor" satırı iki kez çalıştı: bir kez ilk çalıştırmada, bir kez de devam ederken. Gerçek bir uygulamada müşteri iki SMS alırdı. Bunun nedeni, LangGraph'ın düğümün yarısında kaldığı yeri (yerel değişkenleri, hangi satırda olduğunu) saklayamamasıdır; yalnızca durumu ve kesintiye verilen cevapları saklar. Devam ederken düğümü baştan çalıştırır ve `interrupt` satırına geldiğinde, bu sefer duraklamak yerine kayıtlı cevabı döndürür.

Bu davranıştan çıkan kurallar:

- **`interrupt`'tan önce yan etkisi olan iş yapmayın.** E-posta göndermek, ödeme almak, veritabanına yazmak gibi işleri `interrupt`'tan **sonraya** ya da ayrı bir düğüme koyun.
- **`interrupt`'tan önceki kod her seferinde aynı sonucu vermeli.** Rastgele bir sayı üretip onu kesintide göstermek, devam ederken farklı bir sayı üretilmesine yol açar.
- **Bir düğümde birden fazla `interrupt` varsa** LangGraph cevapları **sıralarına** göre eşleştirir. Bu yüzden `interrupt` çağrılarının sayısı ve sırası çalıştırmadan çalıştırmaya değişmemelidir.

Bu kurallar size tanıdık gelirse şaşırmayın: Temporal'ın iş akışı kodu için koyduğu "belirlenimcilik" kurallarının (10. bölümün sonunda kısaca değinmiştik) küçük bir provası. Temporal da kaldığı yerden devam etmek için iş akışını baştan yeniden oynatır ve kayıtlı sonuçları kullanır.

## 17.3 Onayla, düzenle, reddet

Bir insanın yapabileceği tek şey "evet" ya da "hayır" demek değildir. Çoğu zaman modelin ürettiği şeyi **düzeltmek** ister. `interrupt`'ın dönüş değeri herhangi bir Python değeri olabileceği için bunu kolayca destekleyebiliriz:

**Dosya:** `kod/bolum17/duzenleme.py`

```python
from typing import TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


class Durum(TypedDict):
    konu: str
    gonderi: str
    yayinlandi: bool


def gonderi_yaz(state: Durum) -> dict:
    yanit = model.invoke(
        f"Şirketimizin sosyal medya hesabı için '{state['konu']}' konulu, "
        "en fazla 25 kelimelik bir gönderi yaz. Yalnızca gönderiyi yaz."
    )
    return {"gonderi": yanit.text.strip()}


def editor_incelemesi(state: Durum) -> dict:
    karar = interrupt({"gonderi": state["gonderi"], "secenekler": ["onayla", "duzenle", "reddet"]})
    if karar["islem"] == "duzenle":
        return {"gonderi": karar["yeni_metin"], "yayinlandi": True}
    return {"yayinlandi": karar["islem"] == "onayla"}


kurucu = StateGraph(Durum)
kurucu.add_sequence([gonderi_yaz, editor_incelemesi])
kurucu.add_edge(START, "gonderi_yaz")
kurucu.add_edge("editor_incelemesi", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "gonderi-1"}}

sonuc = graf.invoke({"konu": "yeni şubemizin açılışı"}, yapilandirma)
print(f"Modelin taslağı:\n  {sonuc['__interrupt__'][0].value['gonderi']}\n")

# Editör metni beğenmedi ve kendisi düzeltti
duzeltme = {"islem": "duzenle", "yeni_metin": "Kadıköy şubemiz cumartesi açılıyor! İlk 100 misafirimize kahve bizden."}
sonuc = graf.invoke(Command(resume=duzeltme), yapilandirma)
print(f"Yayınlanan ({'evet' if sonuc['yayinlandi'] else 'hayır'}):\n  {sonuc['gonderi']}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Modelin taslağı:
  🎉 Müjde! Yeni şubemiz kapılarını açıyor! Size daha yakın, daha hızlı hizmet için hep birlikte bekliyoruz. Adresimiz: [Şube Adresi] 📍

Yayınlanan (evet):
  Kadıköy şubemiz cumartesi açılıyor! İlk 100 misafirimize kahve bizden.
```

Bu sefer kesintiye bir sözlükle cevap verdik: `{"islem": "duzenle", "yeni_metin": ...}`. Düğüm cevabın türüne göre davranıyor: Onaylanırsa modelin taslağı yayınlanıyor, düzenlenirse editörün metni modelin taslağının yerini alıyor, reddedilirse hiçbir şey yayınlanmıyor. Kesintiye verdiğimiz değerde de bir `secenekler` listesi var; bir arayüz bu listeyi okuyup kullanıcıya uygun düğmeleri gösterebilir.

Bu kalıp, insanın modelin işini denetlediği her yerde kullanılır: müşteri yanıtları, rapor taslakları, kod değişiklikleri, çeviriler...

## 17.4 Geçerli cevap alana kadar sormak

Bazen kesinti bir onay değil, eksik bir bilginin istenmesidir. Ve kullanıcı her zaman geçerli bir cevap vermez:

**Dosya:** `kod/bolum17/dogrulama_dongusu.py`

```python
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class Durum(TypedDict):
    yas: int


def yas_sor(state: Durum) -> dict:
    soru = "Yaşınız kaç?"
    while True:
        cevap = interrupt(soru)
        if cevap.isdigit() and 0 < int(cevap) < 120:
            return {"yas": int(cevap)}
        soru = f"'{cevap}' geçerli bir yaş değil. Lütfen 1-119 arası bir sayı girin:"


kurucu = StateGraph(Durum)
kurucu.add_node("yas_sor", yas_sor)
kurucu.add_edge(START, "yas_sor")
kurucu.add_edge("yas_sor", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "form-1"}}

sonuc = graf.invoke({}, yapilandirma)
while "__interrupt__" in sonuc:                      # graf soru sordukça cevap ver
    cevap = input(sonuc["__interrupt__"][0].value + " ")
    sonuc = graf.invoke(Command(resume=cevap), yapilandirma)
print(f"Kaydedilen yaş: {sonuc['yas']}")
```

*Çıktı:*

```text
Yaşınız kaç? otuz
'otuz' geçerli bir yaş değil. Lütfen 1-119 arası bir sayı girin: 250
'250' geçerli bir yaş değil. Lütfen 1-119 arası bir sayı girin: 34
Kaydedilen yaş: 34
```

`yas_sor` düğümü bir döngü içinde `interrupt` çağırıyor. Geçersiz her cevapta soru değişiyor ve döngü yeniden `interrupt`'a geliyor. Dışarıdaki `while` döngüsü de sonuçta `__interrupt__` olduğu sürece kullanıcıya soruyu gösterip cevabını iletiyor.

17.2'deki kurala göre bu nasıl çalışıyor? Her devamda düğüm baştan çalışıyor ve döngü yeniden başlıyor. İlk `interrupt` çağrısı kayıtlı ilk cevabı ("otuz") döndürüyor, doğrulama başarısız oluyor; ikinci `interrupt` çağrısı kayıtlı ikinci cevabı ("250") döndürüyor; üçüncü çağrının ise kayıtlı bir cevabı yok, bu yüzden graf yeni soruyla duraklıyor. Cevaplar sırayla eşleştirildiği için her şey yerli yerine oturuyor.

## 17.5 Araç çağrılarını onaya bağlamak

15\. bölümde, dünyada bir şey değiştiren araçların onay gerektirdiğini söylemiştik. Şimdi bunu yapalım. Bir bankacılık asistanının iki aracı var: `bakiye_sorgula` (zararsız) ve `para_gonder` (riskli). Riskli araç çalışmadan önce bir insanın onayını alacağız:

**Dosya:** `kod/bolum17/arac_onayi.py`

```python
from typing import Literal

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import Command, interrupt

BAKIYE = {"tutar": 12_500}


@tool
def bakiye_sorgula() -> str:
    """Hesaptaki güncel bakiyeyi döndürür."""
    return f"{BAKIYE['tutar']} TL"


@tool
def para_gonder(alici: str, tutar: int) -> str:
    """Belirtilen kişiye belirtilen tutarda (TL) para gönderir."""
    BAKIYE["tutar"] -= tutar
    return f"{alici} kişisine {tutar} TL gönderildi. Kalan bakiye: {BAKIYE['tutar']} TL"


ARACLAR = [bakiye_sorgula, para_gonder]
ONAY_GEREKENLER = {"para_gonder"}
model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000).bind_tools(ARACLAR)


def asistan(state: MessagesState) -> dict:
    return {"messages": [model.invoke([("system", "Sen bir bankacılık asistanısın. Kısa yanıt ver.")]
                                      + state["messages"])]}


def yonlendir(state: MessagesState) -> Literal["onay", "__end__"]:
    return "onay" if state["messages"][-1].tool_calls else END


def onay(state: MessagesState) -> Command[Literal["araclar", "asistan"]]:
    istekler = state["messages"][-1].tool_calls
    riskli = [c for c in istekler if c["name"] in ONAY_GEREKENLER]
    if not riskli:
        return Command(goto="araclar")             # okuma işlemleri onaysız geçer
    karar = interrupt([f"{c['name']}({c['args']})" for c in riskli])
    if karar == "onayla":
        return Command(goto="araclar")
    # Reddedildi: her araç isteğine "reddedildi" sonucu yazıp modele geri dön
    reddler = [ToolMessage(content="Kullanıcı bu işlemi reddetti.", tool_call_id=c["id"]) for c in istekler]
    return Command(update={"messages": reddler}, goto="asistan")


kurucu = StateGraph(MessagesState)
kurucu.add_node("asistan", asistan)
kurucu.add_node("onay", onay)
kurucu.add_node("araclar", ToolNode(ARACLAR))
kurucu.add_edge(START, "asistan")
kurucu.add_conditional_edges("asistan", yonlendir)
kurucu.add_edge("araclar", "asistan")
graf = kurucu.compile(checkpointer=InMemorySaver())


def konus(mesaj, thread, karar=None):
    yapilandirma = {"configurable": {"thread_id": thread}}
    print(f"Kullanıcı: {mesaj}")
    sonuc = graf.invoke({"messages": [("user", mesaj)]}, yapilandirma)
    while "__interrupt__" in sonuc:
        print(f"  ONAY BEKLENİYOR: {sonuc['__interrupt__'][0].value} -> kullanıcının kararı: {karar}")
        sonuc = graf.invoke(Command(resume=karar), yapilandirma)
    print(f"Asistan: {sonuc['messages'][-1].text}\n")


konus("Bakiyem ne kadar?", "t1")
konus("Annem Ayten Hanım'a 2000 TL gönder.", "t2", karar="onayla")
konus("Kuzenim Murat'a 9000 TL gönder.", "t3", karar="reddet")
print(f"Son bakiye: {BAKIYE['tutar']} TL")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Kullanıcı: Bakiyem ne kadar?
Asistan: Güncel bakiyeniz **12.500 TL**'dir.

Kullanıcı: Annem Ayten Hanım'a 2000 TL gönder.
  ONAY BEKLENİYOR: ["para_gonder({'alici': 'Ayten Hanım', 'tutar': 2000})"] -> kullanıcının kararı: onayla
Asistan: Ayten Hanım'a 2000 TL gönderildi. Güncel bakiyeniz: 10.500 TL.

Kullanıcı: Kuzenim Murat'a 9000 TL gönder.
  ONAY BEKLENİYOR: ["para_gonder({'alici': 'Murat', 'tutar': 9000})"] -> kullanıcının kararı: reddet
Asistan: Murat'a gönderilecek 9000 TL tutarındaki para işlemi onayınız için bekliyor. Onaylarsanız gönderim yapılacaktır.

Son bakiye: 10500 TL
```

15\. bölümdeki ajan grafına, asistan ile araçlar arasına bir **`onay` düğümü** ekledik:

```text
START → asistan ─┬─(araç istedi)→ onay ─┬─(onaylandı ya da riskli değil)→ araclar ─→ asistan
          ↑      └─(cevap verdi)→ END   └─(reddedildi)────────────────────────────→ asistan
```

`onay` düğümü modelin araç isteklerine bakıyor:

- İstekler arasında riskli bir araç yoksa (bakiye sorgusu) doğrudan araçlara geçiyor; kullanıcı gereksiz onaylarla yorulmuyor.
- Riskli bir araç varsa `interrupt` ile insanın kararını istiyor.
- **Onaylanırsa** araçlara geçiyor.
- **Reddedilirse** araçları hiç çalıştırmadan, her araç isteği için "Kullanıcı bu işlemi reddetti" diyen bir `ToolMessage` ekleyip asistana dönüyor. Bu adım önemli: 15. bölümde gördüğümüz gibi her araç isteğinin bir sonucu olmalıdır. Model ret mesajını okuyup kullanıcıya durumu açıklıyor.

Yön seçimini 14. bölümde öğrendiğimiz `Command` ile yaptık, çünkü `onay` düğümü hem karar veriyor hem de (ret durumunda) durumu güncelliyor. Son bakiyenin yalnızca onaylanan işlem kadar azaldığına dikkat edin.

## 17.6 Hazır ara katman

Araç onayı o kadar yaygın bir ihtiyaç ki `create_agent` bunun için hazır bir **ara katman** (middleware) sunar. Ara katmanlar, 15. bölümde değindiğimiz gibi, ajanın döngüsüne ek davranışlar takmanın yoludur:

**Dosya:** `kod/bolum17/hazir_onay.py`

```python
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command


@tool
def dosya_sil(yol: str) -> str:
    """Verilen yoldaki dosyayı siler."""
    return f"{yol} silindi"


ajan = create_agent(
    model=ChatAnthropic(model="claude-opus-5-5", max_tokens=16000),
    tools=[dosya_sil],
    middleware=[HumanInTheLoopMiddleware(interrupt_on={"dosya_sil": True})],
    checkpointer=InMemorySaver(),
)
yapilandirma = {"configurable": {"thread_id": "temizlik"}}

sonuc = ajan.invoke({"messages": [("user", "raporlar/eski_taslak.docx dosyasını sil.")]}, yapilandirma)
istek = sonuc["__interrupt__"][0].value["action_requests"][0]
print(f"Onay isteniyor: {istek['name']}({istek['args']})")

# İnsan, isteği düzenleyerek onaylıyor: yanlış dosya yerine yedeğini sildirsin
karar = {"decisions": [{"type": "edit",
                        "edited_action": {"name": "dosya_sil", "args": {"yol": "raporlar/eski_taslak.bak"}}}]}
sonuc = ajan.invoke(Command(resume=karar), yapilandirma)
arac_sonucu = [m for m in sonuc["messages"] if m.type == "tool"][-1]
print(f"Araç sonucu: {arac_sonucu.content}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Onay isteniyor: dosya_sil({'yol': 'raporlar/eski_taslak.docx'})
Araç sonucu: Note: a human reviewer replaced this tool call before it ran. The call recorded in your message is the one you produced, not the one that executed. This was intentional and authorized. Do not re-issue your original call. Executed instead: dosya_sil with arguments {"yol": "raporlar/eski_taslak.bak"}.

Tool response:
raporlar/eski_taslak.bak silindi
```

`HumanInTheLoopMiddleware(interrupt_on={"dosya_sil": True})`, `dosya_sil` aracı her istendiğinde ajanı duraklatır. Kesintinin değeri, onay bekleyen araç isteklerini içeren `action_requests` listesine sahip bir sözlüktür. Devam ederken her istek için bir **karar** verilir:

- `{"type": "approve"}`: isteği olduğu gibi onayla.
- `{"type": "edit", "edited_action": {...}}`: isteği değiştirerek onayla.
- `{"type": "reject", "message": "..."}`: reddet ve modele bir gerekçe bildir.

Örnekte insan, isteği **düzenleyerek** onayladı: Model `eski_taslak.docx`'i silmek istedi, ama insan yedek dosyanın silinmesine karar verdi. Araç sonucunun başındaki uzun not, ara katmanın modele "çağrın bir insan tarafından değiştirildi, bu bilinçli bir karardı, isteğini tekrarlama" dediği kısımdır. Model böylece kendi isteğiyle gerçekte çalışan istek arasındaki farkı anlar ve onu tekrar denemeye kalkmaz.

Elle kurulmuş bir onay düğümü mü, hazır ara katman mı? 15. bölümdeki kural burada da geçerli: `create_agent` ile kurulmuş standart bir ajan için ara katman hem kısa hem sağlamdır. Onay mantığınız özelse (ör. "5.000 TL üzerindeki transferler için onay iste, altını doğrudan gönder") kendi düğümünüzü yazarsınız.

## 17.7 Statik kesme noktaları

`interrupt` fonksiyonu, kesintiyi düğümün **içinden**, koşula bağlı olarak tetikler. LangGraph'ın bir de **statik kesme noktaları** (breakpoint) vardır: Grafı derlerken belirli düğümlerden önce ya da sonra her zaman durmasını söylersiniz:

**Dosya:** `kod/bolum17/kesme_noktasi.py`

```python
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    adimlar: list[str]


def hazirla(state: Durum) -> dict:
    return {"adimlar": state["adimlar"] + ["hazırlandı"]}


def yayinla(state: Durum) -> dict:
    return {"adimlar": state["adimlar"] + ["yayınlandı"]}


kurucu = StateGraph(Durum)
kurucu.add_sequence([hazirla, yayinla])
kurucu.add_edge(START, "hazirla")
kurucu.add_edge("yayinla", END)
graf = kurucu.compile(checkpointer=InMemorySaver(), interrupt_before=["yayinla"])
yapilandirma = {"configurable": {"thread_id": "hata-ayiklama"}}

graf.invoke({"adimlar": []}, yapilandirma)
anlik = graf.get_state(yapilandirma)
print(f"Durdu. Durum: {anlik.values}, sıradaki: {anlik.next}")

print(f"Devam: {graf.invoke(None, yapilandirma)}")
```

*Çıktı:*

```text
Durdu. Durum: {'adimlar': ['hazırlandı']}, sıradaki: ('yayinla',)
Devam: {'adimlar': ['hazırlandı', 'yayınlandı']}
```

`compile(..., interrupt_before=["yayinla"])` ile graf `yayinla` düğümünden hemen önce durdu. Bu noktada durumu inceleyebilir, isterseniz `update_state` ile değiştirebilir ve `invoke(None, yapilandirma)` ile devam ettirebilirsiniz (`interrupt_after` da aynı şekilde, düğümden sonra durur). Statik kesme noktaları, bir hata ayıklayıcıdaki kesme noktaları gibi, en çok geliştirme sırasında grafın adım adım nasıl ilerlediğini incelemek için kullanılır. Kullanıcıdan onay almak gibi uygulama mantığının parçası olan duraklamalar için `interrupt` tercih edilir.

## 17.8 İnsan ne zaman döngüde olmalı?

Her adımı onaya bağlamak ajanı kullanışsız hâle getirir; hiçbir adımı onaya bağlamamak ise riskli. Karar verirken şu soruları sorun:

- **İşlem geri alınabilir mi?** Bir taslak kaydetmek geri alınabilir; para göndermek, e-posta yollamak, bir kaydı silmek genellikle alınamaz.
- **Hatanın bedeli ne?** Yanlış bir film önerisinin bedeli düşük; yanlış bir ilaç dozunun bedeli çok yüksek.
- **Model ne kadar emin?** Bazı sistemler modelin kendi güven düzeyine ya da işlemin büyüklüğüne göre onay ister: Küçük işlemler otomatik, büyükleri onaylı.
- **Kim sorumlu?** Bazı kararlar, hukuki ya da etik nedenlerle bir insanın vermesini gerektirir.

Unutmayın: Onay mekanizması, ancak onaylayan kişi neyi onayladığını anlayabiliyorsa işe yarar. Kesinti değerine, insanın karar verebilmesi için gereken bilgiyi (taslağın tamamı, işlemin tutarı, alıcı) açık bir biçimde koyun.

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `interrupt` çalışmıyor, hata veriyor | Graf checkpointer olmadan derlenmiş | `compile(checkpointer=...)` ve bir `thread_id` |
| Yan etki (SMS, e-posta) iki kez gerçekleşiyor | İşlem, `interrupt`'tan önce yapılmış; devam ederken düğüm baştan çalıştı | Yan etkili işleri `interrupt`'tan sonraya ya da ayrı bir düğüme taşıyın |
| Graf sürdürülünce baştan başlıyor | `Command(resume=...)` yerine yeni bir girdi gönderilmiş ya da farklı `thread_id` kullanılmış | Aynı yapılandırmayla `graf.invoke(Command(resume=deger), yapilandirma)` |
| Devam ederken cevaplar yanlış kesintilere gidiyor | Bir düğümdeki `interrupt` çağrılarının sayısı ya da sırası çalıştırmadan çalıştırmaya değişiyor | Kesintilerden önceki kodu belirlenimci tutun |
| Ret sonrası API hatası | Reddedilen araç istekleri için `ToolMessage` eklenmemiş | Her araç isteğine bir sonuç (ör. "reddedildi") yazın |
| Kesinti `invoke` sonucunda görünmüyor | Sonuç `__interrupt__` anahtarı için kontrol edilmemiş ya da `stream` kullanılıyor | `"__interrupt__" in sonuc` ya da `graf.get_state(...).interrupts` |

## Özet

- **İnsan döngüde**, ajanın kritik kararlarında bir insanın onayını, düzeltmesini ya da girdisini almaktır.
- `interrupt(deger)` grafı duraklatır ve değeri dışarıya iletir; sonuçta `__interrupt__` anahtarı belirir. `invoke(Command(resume=cevap), yapilandirma)` grafı sürdürür ve `interrupt` bu kez cevabı döndürür. Kesintiler checkpointer gerektirir.
- Sürdürülen düğüm **baştan** çalışır. `interrupt`'tan önce yan etki olmamalı; kesintilerin sayısı ve sırası belirlenimci olmalı.
- Kesinti cevabı herhangi bir değer olabilir: onay, düzenlenmiş metin, ret gerekçesi. Bir döngü içindeki `interrupt` ile geçerli cevap alınana kadar soru sorulabilir.
- Riskli araçlar için ajan grafına bir **onay düğümü** eklenir; reddedilen istekler için `ToolMessage` yazılır. `create_agent` ile kurulan ajanlarda **`HumanInTheLoopMiddleware`** aynı işi onay, düzenleme ve ret kararlarıyla yapar.
- `interrupt_before` / `interrupt_after` ile derleme sırasında **statik kesme noktaları** tanımlanır; en çok hata ayıklamada kullanılır.

## Alıştırmalar

1. **İki aşamalı onay.** Bir satın alma talebi grafı kurun: `talep_olustur` düğümü bir talep (ürün, tutar) oluştursun. Tutar 1.000 TL'nin altındaysa yalnızca bir onay (`yonetici_onayi`), üstündeyse ardışık iki onay (`yonetici_onayi` ve `finans_onayi`) gereksin. Her onay ayrı bir düğümde `interrupt` ile istensin; herhangi bir ret talebi iptal etsin. 600 TL ve 5.000 TL'lik iki talebi, cevapları `input()` ile alarak çalıştırın.
2. **Eksik bilgi tamamlama.** Bir otel rezervasyon grafında `bilgi_topla` düğümü durumda `sehir`, `giris_tarihi` ve `kisi_sayisi` alanlarından eksik olanları tek tek `interrupt` ile sorsun. Graf yalnızca `sehir` ile başlatıldığında diğer iki bilgiyi sırayla sorup rezervasyon özetini yazdırmalı.
3. **Tutara göre onay.** 17.5'teki bankacılık asistanını değiştirin: 1.000 TL ve altındaki transferler onaysız gerçekleşsin, üstündekiler onay istesin. "Ali'ye 500 TL, Veli'ye 3000 TL gönder" gibi tek mesajda iki transfer isteyen bir durumda yalnızca büyük transferin onaya düştüğünü gösterin. (İpucu: Onaylanmayan bir isteği reddederken diğerinin çalışmasına izin vermek için reddedilen isteği mesajdan çıkarmanız ya da yalnızca onun için ret mesajı yazıp diğerini `ToolNode`'a bırakmanız gerekir; ikinci yol için onaylı istekleri çalıştıran küçük bir yardımcı yazabilirsiniz.)
4. **Ara katmanla ret.** 17.6'daki örneği bir ret kararıyla çalıştırın: `{"type": "reject", "message": "Bu dosya hâlâ kullanılıyor."}`. Modelin son yanıtında ret gerekçesini kullanıcıya nasıl aktardığını yazdırın.

Çözümler: `kod/cozumler/bolum17.py`
