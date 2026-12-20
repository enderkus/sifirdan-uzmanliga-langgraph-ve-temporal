# Bölüm 16: Hafıza

Bir doktora her gittiğinizde, doktorun sizi ilk kez görüyormuş gibi davrandığını düşünün. Her seferinde adınızı, yaşınızı, alerjilerinizi, geçen ay yazılan ilacı baştan anlatmak zorundasınız. Gerçek bir muayenehanede böyle olmaz: Bir **hasta dosyanız** vardır. Doktor dosyayı açar, son ziyaretten bu yana neler olduğunu okur ve kaldığınız yerden devam eder. Dosyada yalnızca son durum değil, her ziyaretin kaydı da vardır; gerekirse doktor aylar önceki bir muayeneye dönüp bakabilir.

11\. bölümde dil modellerinin hafızasız olduğunu, 13. bölümde ise sohbet geçmişini her seferinde elle taşımamız gerektiğini görmüştük. Bu bölümde graflarımıza bir hasta dosyası vereceğiz. Şunları öğreneceksiniz:

- **Checkpointer** ve **thread** ile bir grafın durumunu çalıştırmalar arasında saklamak
- Durumu ve geçmişini incelemek
- **Zaman yolculuğu**: geçmiş bir noktaya dönüp yeniden oynatmak ya da farklı bir yoldan devam etmek
- Hafızayı bir veritabanında kalıcı hâle getirmek
- Bir hatadan sonra kalınan yerden devam etmek
- Uzayan konuşmaları kırpmak ve özetlemek
- **Store** ile konuşmalar arasında süren uzun süreli hafıza

## 16.1 Checkpointer ve thread

LangGraph'ta hafızayı sağlayan bileşene **checkpointer** (kontrol noktası kaydedici) denir. Grafı bir checkpointer ile derlediğinizde LangGraph her süper adımın sonunda durumun bir kopyasını, yani bir **kontrol noktasını** (checkpoint) kaydeder. Kontrol noktaları **thread** (iş parçacığı) adı verilen ayrı kayıtlar altında tutulur. Bir thread, tek bir konuşmanın ya da tek bir işin hasta dosyasıdır.

> **Terim notu:** LangGraph'taki "thread" ile 10. bölümde `asyncio.to_thread` ile karşılaştığımız işletim sistemi iş parçacığı (thread) farklı şeylerdir. LangGraph'ta thread, bir konuşmanın kimliğidir. Karışıklığı önlemek için bu bölümde çoğunlukla İngilizce "thread" kelimesini kullanacağım.

**Dosya:** `kod/bolum16/hafizali_sohbet.py`

```python
from langchain_anthropic import ChatAnthropic
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


def sohbet_et(state: MessagesState) -> dict:
    return {"messages": [model.invoke([("system", "Kısa yanıt ver, en fazla bir cümle.")] + state["messages"])]}


kurucu = StateGraph(MessagesState)
kurucu.add_node("sohbet_et", sohbet_et)
kurucu.add_edge(START, "sohbet_et")
kurucu.add_edge("sohbet_et", END)
graf = kurucu.compile(checkpointer=InMemorySaver())     # hafızayı ekleyen tek satır

elif_sohbeti = {"configurable": {"thread_id": "elif-1"}}
can_sohbeti = {"configurable": {"thread_id": "can-1"}}


def sor(soru, yapilandirma):
    sonuc = graf.invoke({"messages": [("user", soru)]}, yapilandirma)   # yalnızca yeni mesaj
    print(f"[{yapilandirma['configurable']['thread_id']}] Kullanıcı: {soru}")
    print(f"[{yapilandirma['configurable']['thread_id']}] Asistan : {sonuc['messages'][-1].text}")


sor("Merhaba, benim adım Elif ve kedim Pamuk'u çok seviyorum.", elif_sohbeti)
sor("Kedimin adı neydi?", elif_sohbeti)
sor("Kedimin adı neydi?", can_sohbeti)

print(f"\nelif-1 iş parçacığında {len(graf.get_state(elif_sohbeti).values['messages'])} mesaj var.")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
[elif-1] Kullanıcı: Merhaba, benim adım Elif ve kedim Pamuk'u çok seviyorum.
[elif-1] Asistan : Merhaba Elif, Pamuk'u da selamlıyorum! 🐱
[elif-1] Kullanıcı: Kedimin adı neydi?
[elif-1] Asistan : Kedinizin adı Pamuk'tu.
[can-1] Kullanıcı: Kedimin adı neydi?
[can-1] Asistan : Ben bir yapay zeka asistanıyım, kedimin adını bilemem. 😊

elif-1 iş parçacığında 4 mesaj var.
```

13\. bölümdeki sohbet grafıyla karşılaştırın; yalnızca iki şey değişti:

1. **`compile(checkpointer=InMemorySaver())`**: Grafı bir checkpointer ile derledik. `InMemorySaver`, kontrol noktalarını bilgisayarın belleğinde tutar; program kapanınca kaybolurlar. Geliştirme ve test için idealdir.
2. **`{"configurable": {"thread_id": "elif-1"}}`**: Her `invoke` çağrısına, hangi thread'in kullanılacağını söyleyen bir yapılandırma verdik.

Ve en önemlisi: **Her çağrıda yalnızca yeni mesajı gönderdik.** Geçmişi elle taşımadık. LangGraph, `elif-1` thread'inin son durumunu yükledi, yeni mesajı `add_messages` reducer'ıyla geçmişe ekledi ve grafı öyle çalıştırdı. Model kedinin adını, LangGraph geçmişi ona okuttuğu için bildi.

`can-1` thread'i ise boş bir dosyayla başladı; aynı soru orada cevapsız kaldı. Thread'ler birbirinden tamamen yalıtılmıştır. Gerçek bir uygulamada her kullanıcının her konuşmasına ayrı bir thread kimliği verirsiniz (ör. bir veritabanı kimliği ya da rastgele üretilmiş bir UUID).

## 16.2 Durumu ve geçmişini incelemek

Checkpointer'lı bir grafın durumuna her an bakabilirsiniz. Model çağrısı içermeyen basit bir grafla inceleyelim:

**Dosya:** `kod/bolum16/durum_gecmisi.py`

```python
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    sayi: int


def bir_ekle(state: Durum) -> dict:
    return {"sayi": state["sayi"] + 1}


def ikiyle_carp(state: Durum) -> dict:
    return {"sayi": state["sayi"] * 2}


kurucu = StateGraph(Durum)
kurucu.add_sequence([bir_ekle, ikiyle_carp])
kurucu.add_edge(START, "bir_ekle")
kurucu.add_edge("ikiyle_carp", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "deneme"}}

print(graf.invoke({"sayi": 3}, yapilandirma))

anlik = graf.get_state(yapilandirma)
print(f"\nŞu anki durum : {anlik.values}")
print(f"Sıradaki düğüm: {anlik.next}")
print(f"Adım          : {anlik.metadata['step']}")

print("\nKontrol noktaları (en yeniden en eskiye):")
for k in graf.get_state_history(yapilandirma):
    print(f"  adım {k.metadata['step']:>2}  kaynak={k.metadata['source']:<6} "
          f"sıradaki={str(k.next):<18} durum={k.values}")
```

*Çıktı:*

```text
{'sayi': 8}

Şu anki durum : {'sayi': 8}
Sıradaki düğüm: ()
Adım          : 2

Kontrol noktaları (en yeniden en eskiye):
  adım  2  kaynak=loop   sıradaki=()                 durum={'sayi': 8}
  adım  1  kaynak=loop   sıradaki=('ikiyle_carp',)   durum={'sayi': 4}
  adım  0  kaynak=loop   sıradaki=('bir_ekle',)      durum={'sayi': 3}
  adım -1  kaynak=input  sıradaki=('__start__',)     durum={}
```

**`get_state(yapilandirma)`**, thread'in son kontrol noktasını bir `StateSnapshot` (durum fotoğrafı) nesnesi olarak döndürür. En kullanışlı alanları:

- **`values`**: O andaki durum.
- **`next`**: Sırada çalışmayı bekleyen düğümler. Graf bittiyse boş bir demettir. Bir graf yarıda kaldığında (bir hata ya da bir sonraki bölümde göreceğimiz bir duraklatma yüzünden) nerede kaldığını buradan anlarsınız.
- **`metadata`**: Adım numarası, kontrol noktasının kaynağı gibi ek bilgiler.
- **`config`**: Bu kontrol noktasını gösteren yapılandırma. İçinde `thread_id`'nin yanında bir `checkpoint_id` de bulunur.

**`get_state_history(yapilandirma)`** ise thread'in bütün kontrol noktalarını, en yeniden en eskiye doğru verir. Listeyi aşağıdan yukarıya okuyun: Adım -1'de graf girdiyi aldı (`kaynak=input`), adım 0'da `bir_ekle` çalışmaya hazırdı, adım 1'de `ikiyle_carp`, adım 2'de graf bitti. Her adımda durumun ne olduğunu ve sırada ne beklediğini görebiliyoruz. Bu, hata ayıklamak için bir hazinedir: Bir ajan beklenmedik bir şey yaptığında, adım adım geriye giderek nerede yanlış bir karar verdiğini bulabilirsiniz.

## 16.3 Zaman yolculuğu

Kontrol noktaları yalnızca geçmişe bakmak için değildir; geçmişe **dönmek** için de kullanılabilir. LangGraph buna **zaman yolculuğu** (time travel) der:

**Dosya:** `kod/bolum16/zaman_yolculugu.py`

```python
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

TARIFLER = {
    "menemen": ["yumurta", "domates", "biber"],
    "mercimek çorbası": ["mercimek", "soğan", "havuç"],
}
FIYATLAR = {"yumurta": 60, "domates": 35, "biber": 40, "mercimek": 55, "soğan": 20, "havuç": 25}


class Durum(TypedDict):
    yemek: str
    malzemeler: list[str]
    maliyet: int


def menu_sec(state: Durum) -> dict:
    return {"yemek": "menemen"}                      # varsayılan seçim


def liste_cikar(state: Durum) -> dict:
    return {"malzemeler": TARIFLER[state["yemek"]]}


def maliyet_hesapla(state: Durum) -> dict:
    return {"maliyet": sum(FIYATLAR[m] for m in state["malzemeler"])}


kurucu = StateGraph(Durum)
kurucu.add_sequence([menu_sec, liste_cikar, maliyet_hesapla])
kurucu.add_edge(START, "menu_sec")
kurucu.add_edge("maliyet_hesapla", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "aksam-yemegi"}}

print("İlk çalıştırma :", graf.invoke({}, yapilandirma))

# 1) Geçmişte menü seçildikten hemen sonraki kontrol noktasını bul
gecmis = list(graf.get_state_history(yapilandirma))
secim_sonrasi = next(k for k in gecmis if k.next == ("liste_cikar",))
print("Geri dönülen   :", secim_sonrasi.values, "| sıradaki:", secim_sonrasi.next)

# 2) Yeniden oynatma: o noktadan aynen devam et
print("Yeniden oynatma:", graf.invoke(None, secim_sonrasi.config))

# 3) Çatallanma: o noktadaki durumu değiştirip farklı bir yoldan devam et
catal = graf.update_state(secim_sonrasi.config, {"yemek": "mercimek çorbası"})
print("Çatallanma     :", graf.invoke(None, catal))

print("Son durum      :", graf.get_state(yapilandirma).values)
print("Toplam kontrol noktası:", len(list(graf.get_state_history(yapilandirma))))
```

*Çıktı:*

```text
İlk çalıştırma : {'yemek': 'menemen', 'malzemeler': ['yumurta', 'domates', 'biber'], 'maliyet': 135}
Geri dönülen   : {'yemek': 'menemen'} | sıradaki: ('liste_cikar',)
Yeniden oynatma: {'yemek': 'menemen', 'malzemeler': ['yumurta', 'domates', 'biber'], 'maliyet': 135}
Çatallanma     : {'yemek': 'mercimek çorbası', 'malzemeler': ['mercimek', 'soğan', 'havuç'], 'maliyet': 100}
Son durum      : {'yemek': 'mercimek çorbası', 'malzemeler': ['mercimek', 'soğan', 'havuç'], 'maliyet': 100}
Toplam kontrol noktası: 11
```

Üç işlem yaptık:

1. **Geri dönmek.** Geçmişte, menü seçildikten hemen sonraki kontrol noktasını bulduk: Durumda yalnızca `yemek` var ve sırada `liste_cikar` bekliyor.
2. **Yeniden oynatmak** (replay). `graf.invoke(None, secim_sonrasi.config)`: Girdi olarak `None` verip bir kontrol noktasının yapılandırmasını gösterdiğimizde LangGraph, o noktadan itibaren grafı yeniden çalıştırır. Aynı yemekle aynı sonucu aldık.
3. **Çatallanmak** (fork). `graf.update_state(secim_sonrasi.config, {"yemek": "mercimek çorbası"})`: Geçmişteki o kontrol noktasının üzerine, durumu değiştiren **yeni** bir kontrol noktası ekler ve onun yapılandırmasını döndürür. Bu yeni noktadan devam ettiğimizde graf farklı bir yoldan ilerledi: Başka bir malzeme listesi ve başka bir maliyet.

Çatallanmanın geçmişi silmediğine dikkat edin. Toplam kontrol noktası sayısı 11'e çıktı; ilk çalıştırma, yeniden oynatma ve çatal, aynı thread'in geçmişinde yan yana duruyor. Thread'in "şu anki" durumu ise en son oluşturulan, yani çatallanmış daldır.

Zaman yolculuğunun pratik kullanımları çoktur: Bir ajanın yanlış bir karar verdiği noktaya dönüp durumu düzelterek devam etmek, "model burada farklı bir araç seçseydi ne olurdu?" sorusunu denemek, ya da bir kullanıcının "son mesajımı düzenle" isteğini karşılamak.

## 16.4 Kalıcı hafıza

`InMemorySaver` program kapanınca her şeyi unutur. Gerçek uygulamalarda kontrol noktalarının bir veritabanında saklanması gerekir. LangGraph'ın SQLite, PostgreSQL gibi veritabanları için checkpointer'ları vardır. SQLite, tek bir dosyada çalışan, kurulum gerektirmeyen bir veritabanıdır ve öğrenmek için mükemmeldir:

**Dosya:** `kod/bolum16/kalici_hafiza.py`

```python
from pathlib import Path
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

VERITABANI = "hafiza.sqlite"
Path(VERITABANI).unlink(missing_ok=True)            # örneği her seferinde temiz başlat


class Durum(TypedDict):
    ziyaret: int
    mesaj: str


def karsila(state: Durum) -> dict:
    ziyaret = state.get("ziyaret", 0) + 1
    if ziyaret == 1:
        return {"ziyaret": ziyaret, "mesaj": "İlk kez geldin, hoş geldin!"}
    return {"ziyaret": ziyaret, "mesaj": f"Tekrar hoş geldin! Bu {ziyaret}. ziyaretin."}


kurucu = StateGraph(Durum)
kurucu.add_node("karsila", karsila)
kurucu.add_edge(START, "karsila")
kurucu.add_edge("karsila", END)
yapilandirma = {"configurable": {"thread_id": "ziyaretci-42"}}

# Birinci oturum: program açılıyor, iki kez çalışıyor, kapanıyor
with SqliteSaver.from_conn_string(VERITABANI) as kaydedici:
    graf = kurucu.compile(checkpointer=kaydedici)
    print("Oturum 1:", graf.invoke({}, yapilandirma)["mesaj"])
    print("Oturum 1:", graf.invoke({}, yapilandirma)["mesaj"])

# İkinci oturum: yepyeni bir bağlantı ve yepyeni bir graf nesnesi
with SqliteSaver.from_conn_string(VERITABANI) as kaydedici:
    graf = kurucu.compile(checkpointer=kaydedici)
    print("Oturum 2:", graf.invoke({}, yapilandirma)["mesaj"])

print(f"Veritabanı dosyası: {VERITABANI} ({Path(VERITABANI).stat().st_size} bayt)")
```

*Çıktı:*

```text
Oturum 1: İlk kez geldin, hoş geldin!
Oturum 1: Tekrar hoş geldin! Bu 2. ziyaretin.
Oturum 2: Tekrar hoş geldin! Bu 3. ziyaretin.
Veritabanı dosyası: hafiza.sqlite (28672 bayt)
```

`SqliteSaver.from_conn_string("hafiza.sqlite")` bir **bağlam yöneticisidir** (9. bölüm): `with` bloğuna girerken veritabanı bağlantısını açar, çıkarken kapatır. İkinci oturumda yepyeni bir bağlantı ve yepyeni bir graf nesnesi oluşturduk; tıpkı programı kapatıp yeniden açmışız gibi. Yine de graf, ziyaretçinin daha önce iki kez geldiğini hatırladı; çünkü durum `hafiza.sqlite` dosyasındaydı.

Bu checkpointer ayrı bir pakettedir (`langgraph-checkpoint-sqlite`); kendi projenizde `uv add langgraph-checkpoint-sqlite` ile eklersiniz. Asenkron graflar için aynı paketteki `AsyncSqliteSaver` kullanılır. Birden fazla sunucunun aynı anda eriştiği üretim ortamlarında ise genellikle PostgreSQL checkpointer'ı (`langgraph-checkpoint-postgres`) tercih edilir. Hangisini kullanırsanız kullanın, graf kodunuz değişmez; yalnızca `compile`'a verdiğiniz checkpointer değişir.

## 16.5 Hatadan sonra devam etmek

Kontrol noktalarının bir başka değerli yan etkisi daha var: Bir graf yarıda bir hatayla durursa, son başarılı adıma kadar yapılan iş kaybolmaz.

**Dosya:** `kod/bolum16/hatadan_devam.py`

```python
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    adimlar: list[str]


deneme_sayisi = 0


def veri_topla(state: Durum) -> dict:
    print("  veri_topla çalıştı")
    return {"adimlar": state["adimlar"] + ["veri toplandı"]}


def rapor_gonder(state: Durum) -> dict:
    global deneme_sayisi
    deneme_sayisi += 1
    print(f"  rapor_gonder çalıştı ({deneme_sayisi}. deneme)")
    if deneme_sayisi == 1:
        raise ConnectionError("e-posta sunucusuna ulaşılamadı")
    return {"adimlar": state["adimlar"] + ["rapor gönderildi"]}


def arsivle(state: Durum) -> dict:
    print("  arsivle çalıştı")
    return {"adimlar": state["adimlar"] + ["arşivlendi"]}


kurucu = StateGraph(Durum)
kurucu.add_sequence([veri_topla, rapor_gonder, arsivle])
kurucu.add_edge(START, "veri_topla")
kurucu.add_edge("arsivle", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "gunluk-rapor"}}

print("Birinci çalıştırma:")
try:
    graf.invoke({"adimlar": []}, yapilandirma)
except ConnectionError as hata:
    print(f"  HATA: {hata}")

print(f"Kalınan yer: {graf.get_state(yapilandirma).next}")

print("Devam (girdi olarak None):")
print(f"  Sonuç: {graf.invoke(None, yapilandirma)}")
```

*Çıktı:*

```text
Birinci çalıştırma:
  veri_topla çalıştı
  rapor_gonder çalıştı (1. deneme)
  HATA: e-posta sunucusuna ulaşılamadı
Kalınan yer: ('rapor_gonder',)
Devam (girdi olarak None):
  rapor_gonder çalıştı (2. deneme)
  arsivle çalıştı
  Sonuç: {'adimlar': ['veri toplandı', 'rapor gönderildi', 'arşivlendi']}
```

`rapor_gonder` ilk denemede bir bağlantı hatası verdi ve graf durdu. `get_state` bize grafın `rapor_gonder`'de kaldığını söyledi. Aynı thread ile `invoke(None, ...)` çağırdığımızda graf **kaldığı yerden** devam etti: `veri_topla` tekrar çalışmadı (sonucu kontrol noktasında kayıtlıydı), yalnızca başarısız olan `rapor_gonder` yeniden denendi ve ardından `arsivle` çalıştı.

Bu, uzun süren ve pahalı adımlar içeren ajanlar için çok önemlidir. Beş dakikalık bir araştırmanın son adımında bir ağ hatası olduğunda her şeyi baştan yapmak istemezsiniz.

Ama bir şeye dikkat edin: Hatayı **biz** yakaladık ve grafı **biz** yeniden başlattık. Peki program o sırada tamamen çökseydi? Ya da sunucu yeniden başlatılsaydı? Birinin, yarıda kalan bütün thread'leri bulup onları devam ettirmesi gerekirdi. Hata geçici miydi, kaç kez yeniden denenmeli, denemeler arasında ne kadar beklenmeli? Bu soruların cevabı LangGraph'ın değil, kitabın Üçüncü Kısmı'nda tanışacağımız **Temporal**'ın uzmanlık alanı. Checkpointer'ın sağladığı "kaldığı yerden devam edebilme" yeteneği ile Temporal'ın "devam ettirmeyi garanti etme" yeteneği, Dördüncü Kısım'da bir araya gelecek.

## 16.6 Uzayan konuşmalar

Hafızalı bir sohbet büyüdükçe her model çağrısına giden mesaj sayısı da büyür. Bu hem maliyeti artırır hem de sonunda bağlam penceresini doldurur. Ayrıca çok uzun bağlamlarda modelin dikkati dağılabilir. İki temel çözüm vardır: kırpmak ve özetlemek.

### Kırpmak

**Dosya:** `kod/bolum16/mesaj_kirpma.py`

```python
from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage, SystemMessage, trim_messages
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

# --- Yöntem 1: Modele göndermeden önce kırpmak (durum değişmez) ---
sohbet = [SystemMessage("Sen yardımsever bir asistansın.")]
for i in range(1, 6):
    sohbet += [HumanMessage(f"soru {i}"), AIMessage(f"cevap {i}")]

kirpilmis = trim_messages(
    sohbet,
    max_tokens=5,             # en fazla 5 "birim"
    token_counter=len,        # burada her mesajı 1 birim sayıyoruz
    strategy="last",          # en yenileri tut
    start_on="human",         # kırpılmış geçmiş bir kullanıcı mesajıyla başlasın
    include_system=True,      # sistem mesajını her zaman koru
)
print("Kırpılmış:", [m.content for m in kirpilmis])


# --- Yöntem 2: Eski mesajları durumdan silmek ---
def cevapla(state: MessagesState) -> dict:
    return {"messages": [AIMessage(f"{len(state['messages'])} mesaj görüyorum")]}


def temizle(state: MessagesState) -> dict:
    eskiler = state["messages"][:-4]                  # son 4 mesaj dışındakiler
    return {"messages": [RemoveMessage(id=m.id) for m in eskiler]}


kurucu = StateGraph(MessagesState)
kurucu.add_sequence([cevapla, temizle])
kurucu.add_edge(START, "cevapla")
kurucu.add_edge("temizle", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "kirpma"}}

for i in range(1, 5):
    sonuc = graf.invoke({"messages": [HumanMessage(f"mesaj {i}")]}, yapilandirma)
    print(f"Tur {i}: {sonuc['messages'][-1].content!r:>22} | durumda: {[m.content for m in sonuc['messages']]}")
```

*Çıktı:*

```text
Kırpılmış: ['Sen yardımsever bir asistansın.', 'soru 4', 'cevap 4', 'soru 5', 'cevap 5']
Tur 1:    '1 mesaj görüyorum' | durumda: ['mesaj 1', '1 mesaj görüyorum']
Tur 2:    '3 mesaj görüyorum' | durumda: ['mesaj 1', '1 mesaj görüyorum', 'mesaj 2', '3 mesaj görüyorum']
Tur 3:    '5 mesaj görüyorum' | durumda: ['mesaj 2', '3 mesaj görüyorum', 'mesaj 3', '5 mesaj görüyorum']
Tur 4:    '5 mesaj görüyorum' | durumda: ['mesaj 3', '5 mesaj görüyorum', 'mesaj 4', '5 mesaj görüyorum']
```

**Yöntem 1**, LangChain'in `trim_messages` fonksiyonuyla mesajları **modele göndermeden hemen önce** kırpar; durumdaki geçmiş olduğu gibi kalır. `max_tokens` sınırı, `token_counter` ise mesajların nasıl sayılacağını belirler. Örnekte her mesajı bir birim saydık (`len`); gerçek kullanımda `langchain_core.messages.utils` içindeki `count_tokens_approximately` gibi, token sayısını tahmin eden bir sayıcı verirsiniz. `start_on="human"` önemli bir ayrıntıdır: Kırpılmış geçmişin bir asistan mesajıyla ya da sonucu olmayan bir araç çağrısıyla başlamasını engeller.

**Yöntem 2**, 13. bölümde tanıştığımız `RemoveMessage` ile eski mesajları **durumdan siler**. `temizle` düğümü her turda son dört mesaj dışındakileri siliyor; tur 3'ten itibaren `mesaj 1`'in kaybolduğunu görüyorsunuz. Bu yöntem kalıcıdır: Silinen mesajlar bir daha geri gelmez (tabii zaman yolculuğuyla eski kontrol noktalarına dönmezseniz).

### Özetlemek

Kırpmanın bedeli, eski bilgilerin tamamen kaybolmasıdır. Kullanıcı konuşmanın başında adını söylediyse ve o mesaj kırpıldıysa, model artık adını bilmez. Daha akıllıca bir yol, eski mesajları silmeden önce onları bir **özete** dönüştürmektir:

**Dosya:** `kod/bolum16/ozetleme.py`

```python
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, RemoveMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)
ESIK = 6                                             # bu kadar mesajı geçince özetle


class Durum(MessagesState):
    ozet: str


def sohbet_et(state: Durum) -> dict:
    sistem = "Kısa yanıt ver, en fazla bir cümle."
    if state.get("ozet"):
        sistem += f"\nKonuşmanın önceki kısmının özeti: {state['ozet']}"
    return {"messages": [model.invoke([SystemMessage(sistem)] + state["messages"])]}


def ozet_gerekli_mi(state: Durum) -> str:
    return "ozetle" if len(state["messages"]) > ESIK else END


def ozetle(state: Durum) -> dict:
    eski_ozet = state.get("ozet", "")
    istem = "Bu konuşmayı, önemli bilgileri (adlar, tercihler, kararlar) koruyarak 2 cümlede özetle."
    if eski_ozet:
        istem += f" Önceki özeti de dahil et: {eski_ozet}"
    yeni_ozet = model.invoke(state["messages"] + [HumanMessage(istem)]).text
    silinecekler = [RemoveMessage(id=m.id) for m in state["messages"][:-2]]   # son 2 mesaj kalsın
    return {"ozet": yeni_ozet, "messages": silinecekler}


kurucu = StateGraph(Durum)
kurucu.add_node("sohbet_et", sohbet_et)
kurucu.add_node("ozetle", ozetle)
kurucu.add_edge(START, "sohbet_et")
kurucu.add_conditional_edges("sohbet_et", ozet_gerekli_mi, ["ozetle", END])
kurucu.add_edge("ozetle", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "ozet-denemesi"}}

sorular = [
    "Merhaba, ben Barış. Eylülde Japonya'ya gitmeyi planlıyorum.",
    "Bütçem kişi başı 3000 avro civarı.",
    "Tapınakları ve doğayı seviyorum, büyük şehirleri pek sevmem.",
    "Sence kaç gün yeterli olur?",
    "Bir de vejetaryenim, yemek konusunda zorlanır mıyım?",
    "Peki adımı ve bütçemi hatırlıyor musun?",
]
for soru in sorular:
    durum = graf.invoke({"messages": [HumanMessage(soru)]}, yapilandirma)
    print(f"Kullanıcı: {soru}\nAsistan : {durum['messages'][-1].text}")
    print(f"  (durumda {len(durum['messages'])} mesaj, özet {'var' if durum.get('ozet') else 'yok'})")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Kullanıcı: Merhaba, ben Barış. Eylülde Japonya'ya gitmeyi planlıyorum.
Asistan : Merhaba Barış, harika bir plan — Eylül Japonya için hafif bir mevsim geçişi yaşandığından hava ve kalabalık açısından keyifli bir dönemdir.
  (durumda 2 mesaj, özet yok)
Kullanıcı: Bütçem kişi başı 3000 avro civarı.
Asistan : 3000 avro, iki haftalık bir Japonya gezisi için rahatça yeterli bir bütçedir; konaklama, yemek ve ulaşım açısından geniş bir seçenek sunabilir.
  (durumda 4 mesaj, özet yok)
Kullanıcı: Tapınakları ve doğayı seviyorum, büyük şehirleri pek sevmem.
Asistan : Kyoto, Nara ve Kumamoto gibi kırsal bölgeler tam sana göre — kalabalıktan uzak, tarih ve doğa iç içe.
  (durumda 6 mesaj, özet yok)
Kullanıcı: Sence kaç gün yeterli olur?
Asistan : 10–14 gün, Kyoto–Nara–Osaka bölgesi ile Kyushu'yu rahatça gezmen için idealdir.
  (durumda 2 mesaj, özet var)
Kullanıcı: Bir de vejetaryenim, yemek konusunda zorlanır mıyım?
Asistan : Büyük şehirlerde vejetaryen seçenekler mevcut, ancak kırsal bölgelerde sınırlı olabilir; vegan/vejetaryen dostu restoranları önceden araştırmanda fayda var.
  (durumda 4 mesaj, özet var)
Kullanıcı: Peki adımı ve bütçemi hatırlıyor musun?
Asistan : Evet, adım Barış ve kişi başı bütçen 3000 avro.
  (durumda 6 mesaj, özet var)
```

Graf şöyle çalışıyor: Mesaj sayısı eşiği aştığında koşullu kenar `ozetle` düğümüne gidiyor. Bu düğüm, modelden konuşmanın bir özetini istiyor, özeti durumdaki `ozet` alanına yazıyor ve son iki mesaj dışındaki bütün mesajları siliyor. `sohbet_et` düğümü ise her çağrıda (varsa) özeti sistem mesajına ekliyor.

Çıktıdaki parantez içi notları izleyin: Dördüncü turda mesaj sayısı eşiği geçti, eski mesajlar özetlenip silindi ve durumda yalnızca 2 mesaj kaldı. Son soruda model, adın ve bütçenin geçtiği mesajlar çoktan silinmiş olmasına rağmen ikisini de hatırladı; çünkü özette yer alıyorlardı.

İki yaklaşımın arasında bir yerde durmak da mümkündür: Son birkaç mesajı olduğu gibi tutup daha eskilerini özetlemek. Özetin kendisi de zamanla güncellenir; `ozetle` düğümünün önceki özeti yeni özete dahil ettiğine dikkat edin.

> **Not:** `add_conditional_edges`'e üçüncü argüman olarak bir liste (`["ozetle", END]`) verdik. Bu, yönlendirme fonksiyonunun dönüş tipini `Literal` ile yazmanın bir alternatifidir: LangGraph'a olası hedefleri bildirir.

## 16.7 Uzun süreli hafıza: Store

Checkpointer'lar **thread'e bağlı** hafızadır: Bir konuşmanın içinde olup biteni hatırlar. Ama bazı bilgiler bütün konuşmalarda geçerlidir. Kullanıcı pazartesi günü vejetaryen olduğunu söylediyse, cuma günü başlattığı yeni bir konuşmada bunu tekrar söylemek zorunda kalmamalı. Hasta dosyası benzetmemizde bu, her ziyaretin notlarından ayrı tutulan "kronik hastalıklar ve alerjiler" sayfasıdır.

LangGraph bunun için **Store** (depo) adlı ikinci bir hafıza türü sunar. Store, thread'lerden bağımsız bir anahtar-değer deposudur; bilgiler **ad alanları** (namespace) altında düzenlenir:

**Dosya:** `kod/bolum16/uzun_sureli_hafiza.py`

```python
from dataclasses import dataclass

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from pydantic import BaseModel, Field

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


@dataclass
class Baglam:                    # her çalıştırmaya özel bilgi
    kullanici_id: str


class Bilgiler(BaseModel):
    bilgiler: list[str] = Field(
        description="Kullanıcının son mesajında kendisi hakkında verdiği kalıcı bilgiler "
        "(ör. 'vejetaryen', 'Ankara'da yaşıyor'). Yoksa boş liste."
    )


def hatirla_ve_cevapla(state: MessagesState, runtime: Runtime[Baglam]) -> dict:
    ad_alani = ("kullanicilar", runtime.context.kullanici_id)
    anilar = [oge.value["bilgi"] for oge in runtime.store.search(ad_alani)]
    sistem = "Kısa yanıt ver, en fazla iki cümle."
    if anilar:
        sistem += f"\nKullanıcı hakkında bildiklerin: {'; '.join(anilar)}"
    return {"messages": [model.invoke([SystemMessage(sistem)] + state["messages"])]}


def ogren(state: MessagesState, runtime: Runtime[Baglam]) -> dict:
    cikarici = model.with_structured_output(Bilgiler, method="json_schema")
    son_mesaj = [m for m in state["messages"] if m.type == "human"][-1]
    sonuc = cikarici.invoke(f"Kullanıcının mesajı: {son_mesaj.text}")
    ad_alani = ("kullanicilar", runtime.context.kullanici_id)
    for bilgi in sonuc.bilgiler:
        runtime.store.put(ad_alani, bilgi, {"bilgi": bilgi})   # anahtar olarak bilginin kendisi
    return {}


kurucu = StateGraph(MessagesState, context_schema=Baglam)
kurucu.add_sequence([hatirla_ve_cevapla, ogren])
kurucu.add_edge(START, "hatirla_ve_cevapla")
kurucu.add_edge("ogren", END)
depo = InMemoryStore()
graf = kurucu.compile(checkpointer=InMemorySaver(), store=depo)

baglam = Baglam(kullanici_id="kullanici-7")

# Pazartesi: birinci konuşma
graf.invoke(
    {"messages": [("user", "Merhaba! Vejetaryenim ve Eskişehir'de yaşıyorum.")]},
    {"configurable": {"thread_id": "pazartesi"}},
    context=baglam,
)
print("Depodaki bilgiler:", [oge.value["bilgi"] for oge in depo.search(("kullanicilar", "kullanici-7"))])

# Cuma: yepyeni bir konuşma (yeni thread), aynı kullanıcı
sonuc = graf.invoke(
    {"messages": [("user", "Bu akşam ne pişirsem?")]},
    {"configurable": {"thread_id": "cuma"}},
    context=baglam,
)
print(f"Cuma sohbetindeki mesaj sayısı: {len(sonuc['messages'])}")
print(f"Asistan: {sonuc['messages'][-1].text}")
```

*Örnek çıktı (dil modelinin yanıtları her çalıştırmada değişir; sizin ekranınızdaki cümleler farklı olacaktır):*

```text
Depodaki bilgiler: ['vegetarian', 'eskisehir']
Cuma sohbetindeki mesaj sayısı: 2
Asistan: Eskişehir'den sevgiler, vegetarian misafirsin diye düşündüm: mercimek köftesi ya da sebeli bir kurryi tercih edebilirsin. Yanına da ev yapımı bir cacık ya da yoğurt eşlik etsin, hem hafif hem doyurucu olur.
```

Bu örnekte üç yeni kavram var.

**Store.** `InMemoryStore()` ile bir depo oluşturup grafı `compile(..., store=depo)` ile derledik. Depoya `put(ad_alani, anahtar, deger)` ile yazılır, `search(ad_alani)` ile o ad alanındaki bütün öğeler, `get(ad_alani, anahtar)` ile tek bir öğe okunur. Ad alanı bir demettir; burada `("kullanicilar", "kullanici-7")` kullandık, böylece her kullanıcının bilgileri kendi "klasöründe" duruyor.

**Çalışma bağlamı** (runtime context). Bir düğüm, hangi kullanıcı için çalıştığını nereden bilecek? Kullanıcı kimliği durumun bir parçası değil; çalıştırmaya özel bir bilgi. Bunun için grafa bir **bağlam şeması** verdik (`context_schema=Baglam`) ve her `invoke` çağrısında `context=baglam` ile bu bilgiyi geçtik. Bağlam, veritabanı bağlantısı, kullanıcı kimliği, dil tercihi gibi çalıştırma boyunca değişmeyen bilgiler için idealdir.

**`Runtime` parametresi.** Düğüm fonksiyonlarına ikinci bir parametre olarak `runtime: Runtime[Baglam]` ekledik. LangGraph bu parametreyi görünce düğüme bir `Runtime` nesnesi verir. `runtime.context` çalıştırma bağlamına, `runtime.store` ise depoya erişim sağlar.

Graf iki düğümden oluşuyor: `hatirla_ve_cevapla` depodaki bilgileri okuyup sistem mesajına ekliyor ve modeli çağırıyor; `ogren` ise kullanıcının son mesajından kalıcı bilgileri yapılandırılmış çıktıyla çıkarıp depoya yazıyor. Pazartesi konuşmasından sonra depoda iki bilgi vardı. Cuma günü **yepyeni bir thread** başlattık; konuşmada yalnızca iki mesaj vardı, ama model kullanıcının vejetaryen olduğunu ve nerede yaşadığını biliyordu.

`InMemoryStore` da `InMemorySaver` gibi geçicidir; üretimde PostgreSQL tabanlı bir store kullanılır. Store'lar anlamsal arama da destekleyebilir: Bilgileri anlamlarına göre arayıp ("yemek tercihleri" sorgusuyla "vejetaryen" bilgisini bulmak gibi) yalnızca ilgili olanları modele vermek. Bu, bilgi sayısı büyüdüğünde önem kazanır.

### Hangi hafıza, ne zaman?

| | Checkpointer | Store |
|---|---|---|
| Kapsam | Tek bir thread (konuşma) | Bütün thread'ler |
| Ne saklar? | Grafın tam durumu, her adımda | Sizin seçtiğiniz bilgiler |
| Kim yazar? | LangGraph, otomatik olarak | Sizin kodunuz, açıkça |
| Tipik kullanım | Sohbet geçmişi, yarıda kalan işler, zaman yolculuğu | Kullanıcı tercihleri, öğrenilmiş bilgiler |

## Sık yapılan hatalar

| Belirti | Neden | Çözüm |
|---|---|---|
| `ValueError: Checkpointer requires one or more of the following 'configurable' keys: thread_id, ...` | Checkpointer'lı graf, `thread_id` verilmeden çalıştırılmış | `{"configurable": {"thread_id": "..."}}` yapılandırmasını verin |
| Graf önceki konuşmayı hatırlamıyor | Graf checkpointer olmadan derlenmiş ya da her çağrıda farklı `thread_id` kullanılmış | `compile(checkpointer=...)`; aynı konuşma için aynı `thread_id` |
| Mesajlar iki kez görünüyor | Checkpointer varken geçmiş elle de gönderilmiş | Checkpointer'lı grafa yalnızca yeni mesajları gönderin |
| Program yeniden başlayınca hafıza kayboluyor | `InMemorySaver` kullanılıyor | `SqliteSaver` ya da PostgreSQL checkpointer'ı |
| Kırpılmış geçmiş API hatasına yol açıyor | Kırpma, bir araç çağrısını sonucundan ayırmış ya da geçmiş bir asistan mesajıyla başlıyor | `trim_messages(..., start_on="human")`; araç çağrısı ve sonucunu birlikte tutun |
| Düğümde `runtime.context` `None` | `invoke`'a `context=` verilmemiş ya da grafa `context_schema` tanımlanmamış | `StateGraph(..., context_schema=...)` ve `invoke(..., context=...)` |

## Özet

- **Checkpointer**, grafın durumunu her süper adımın sonunda bir **kontrol noktası** olarak kaydeder. Kontrol noktaları **thread**'ler altında tutulur; her `invoke` çağrısına `{"configurable": {"thread_id": ...}}` verilir. Checkpointer'lı bir grafa yalnızca yeni girdiyi gönderirsiniz.
- `get_state` son durumu (`values`, `next`, `metadata`, `config`), `get_state_history` bütün kontrol noktalarını verir.
- **Zaman yolculuğu**: `invoke(None, kontrol_noktasi.config)` o noktadan yeniden oynatır; `update_state` geçmişteki bir noktanın üzerine değiştirilmiş bir kontrol noktası ekleyerek çatallanmayı sağlar. Geçmiş silinmez.
- `InMemorySaver` geçicidir; `SqliteSaver` ve PostgreSQL checkpointer'ı kalıcıdır. Graf kodu değişmez.
- Bir hata sonrası `invoke(None, yapilandirma)` grafı kaldığı yerden sürdürür; başarılı adımlar tekrarlanmaz. Bunu otomatik ve garantili hâle getirmek Temporal'ın işidir.
- Uzun konuşmalar `trim_messages` ile modele gönderilmeden kırpılabilir, `RemoveMessage` ile durumdan silinebilir ya da **özetlenebilir**.
- **Store**, thread'lerden bağımsız uzun süreli hafızadır: `put`, `get`, `search`, ad alanlarıyla. Düğümler `runtime: Runtime[Baglam]` parametresiyle depoya (`runtime.store`) ve çalıştırma bağlamına (`runtime.context`) erişir.

## Alıştırmalar

1. **Kalıcı yapılacaklar listesi.** Durumunda `gorevler: Annotated[list[str], operator.add]` bulunan bir graf kurun. Graf, girdideki `yeni_gorev` alanını listeye eklesin. `SqliteSaver` ile iki ayrı `with` bloğunda (iki "oturum") farklı görevler ekleyin; ikinci oturumun sonunda bütün görevlerin listede olduğunu gösterin. Ardından aynı veritabanında farklı bir `thread_id` ile ayrı bir liste tuttuğunuzu gösterin.
2. **Geri al düğmesi.** 16.2'deki gibi bir sayaç grafını checkpointer ile üç kez çalıştırın (her seferinde sayıyı artırsın). Sonra `get_state_history` ile bir önceki çalıştırmanın sonundaki kontrol noktasını bulun ve `update_state` ile o değere "geri alın". Durumun gerçekten geri alındığını gösterin.
3. **Kırpmalı sohbet.** Hafızalı bir sohbet grafında, model düğümünün içinde `trim_messages` kullanarak modele en fazla son 4 mesajı gönderin (durumu değiştirmeden). Konuşmanın başında adınızı söyleyip birkaç tur sonra sorun. Model adınızı hatırlıyor mu? Durumda kaç mesaj var? Bu sonucu, 16.6'daki özetleme yaklaşımıyla karşılaştırın.
4. **Tercih hafızası.** 16.7'deki örneği genişletin: Kullanıcı "Artık vejetaryen değilim" dediğinde ilgili bilginin depodan silinmesini sağlayın. İpucu: Bilgi çıkarma şemasına `silinecekler: list[str]` alanını ekleyin ve depodaki mevcut bilgileri modele gösterin; depodan silmek için `store.delete(ad_alani, anahtar)` kullanılır.

Çözümler: `kod/cozumler/bolum16.py`
