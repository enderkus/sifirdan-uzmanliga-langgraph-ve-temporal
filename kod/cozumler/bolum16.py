# Bölüm 16 — Alıştırma çözümleri
import operator
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, TypedDict

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, trim_messages
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from pydantic import BaseModel

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


# --- Alıştırma 1: Kalıcı yapılacaklar listesi ---
print("=== Alıştırma 1 ===")
VT = "gorev_listesi.sqlite"
Path(VT).unlink(missing_ok=True)


class Liste(TypedDict, total=False):
    yeni_gorev: str
    gorevler: Annotated[list[str], operator.add]


def ekle(state: Liste) -> Liste:
    return {"gorevler": [state["yeni_gorev"]]}


kurucu = StateGraph(Liste)
kurucu.add_node("ekle", ekle)
kurucu.add_edge(START, "ekle")
kurucu.add_edge("ekle", END)
ev = {"configurable": {"thread_id": "ev"}}
is_ = {"configurable": {"thread_id": "is"}}

with SqliteSaver.from_conn_string(VT) as kaydedici:
    graf = kurucu.compile(checkpointer=kaydedici)
    graf.invoke({"yeni_gorev": "süt al"}, ev)
    graf.invoke({"yeni_gorev": "faturayı öde"}, ev)

with SqliteSaver.from_conn_string(VT) as kaydedici:
    graf = kurucu.compile(checkpointer=kaydedici)
    print("ev :", graf.invoke({"yeni_gorev": "çiçekleri sula"}, ev)["gorevler"])
    print("iş :", graf.invoke({"yeni_gorev": "raporu bitir"}, is_)["gorevler"])
Path(VT).unlink()


# --- Alıştırma 2: Geri al düğmesi ---
print("\n=== Alıştırma 2 ===")


class Sayac(TypedDict):
    sayi: int


kurucu = StateGraph(Sayac)
kurucu.add_node("artir", lambda state: {"sayi": state.get("sayi", 0) + 1})
kurucu.add_edge(START, "artir")
kurucu.add_edge("artir", END)
sayac = kurucu.compile(checkpointer=InMemorySaver())
cfg = {"configurable": {"thread_id": "sayac"}}
for _ in range(3):
    sayac.invoke({}, cfg)
print("Şu an:", sayac.get_state(cfg).values)

# Bitmiş çalıştırmaların son kontrol noktaları: sıradaki düğümü olmayanlar
bitisler = [k for k in sayac.get_state_history(cfg) if not k.next]
onceki = bitisler[1]                     # [0] şu anki, [1] bir önceki çalıştırmanın sonu
sayac.update_state(cfg, onceki.values)
print("Geri alındı:", sayac.get_state(cfg).values)


# --- Alıştırma 3: Kırpmalı sohbet ---
print("\n=== Alıştırma 3 ===")


def kirpmali_sohbet(state: MessagesState) -> dict:
    son_mesajlar = trim_messages(state["messages"], max_tokens=4, token_counter=len,
                                 strategy="last", start_on="human")
    sistem = SystemMessage("Kısa yanıt ver, en fazla bir cümle.")
    return {"messages": [model.invoke([sistem] + son_mesajlar)]}


kurucu = StateGraph(MessagesState)
kurucu.add_node("sohbet", kirpmali_sohbet)
kurucu.add_edge(START, "sohbet")
kurucu.add_edge("sohbet", END)
sohbet = kurucu.compile(checkpointer=InMemorySaver())
cfg = {"configurable": {"thread_id": "kirpma"}}
for soru in ["Benim adım Oya.", "En sevdiğim renk yeşil.", "En sevdiğim meyve incir.", "Adım neydi?"]:
    s = sohbet.invoke({"messages": [("user", soru)]}, cfg)
    print(f"{soru} -> {s['messages'][-1].text}")
print(f"Durumdaki mesaj sayısı: {len(s['messages'])} (modele en fazla 4'ü gitti)")
# Not: Model adı hatırladıysa bunun nedeni çoğu zaman kendi yanıtlarında adı tekrarlamış
# olmasıdır ("Yeşil çok güzel bir renk, Oya!"); ilk mesaj kırpılsa da ad son 4 mesajda kalır.
# Bu tesadüfe güvenmek yerine önemli bilgileri özetlemek (16.6) ya da Store'a yazmak (16.7) gerekir.


# --- Alıştırma 4: Tercih hafızası ---
print("\n=== Alıştırma 4 ===")


@dataclass
class Baglam:
    kullanici_id: str


class Guncelleme(BaseModel):
    eklenecekler: list[str]
    silinecekler: list[str]


def hafizayi_guncelle(state: MessagesState, runtime: Runtime[Baglam]) -> dict:
    ad_alani = ("kullanicilar", runtime.context.kullanici_id)
    mevcut = [oge.key for oge in runtime.store.search(ad_alani)]
    karar = model.with_structured_output(Guncelleme, method="json_schema").invoke(
        f"Kayıtlı bilgiler: {mevcut}\nKullanıcının mesajı: {state['messages'][-1].text}\n"
        "Kullanıcı hakkında eklenecek yeni kalıcı bilgileri ve artık geçerli olmayan kayıtlı "
        "bilgileri (kayıtlı listedeki yazılışıyla) belirle."
    )
    for bilgi in karar.eklenecekler:
        runtime.store.put(ad_alani, bilgi, {"bilgi": bilgi})
    for bilgi in karar.silinecekler:
        if bilgi in mevcut:
            runtime.store.delete(ad_alani, bilgi)
    return {}


kurucu = StateGraph(MessagesState, context_schema=Baglam)
kurucu.add_node("hafizayi_guncelle", hafizayi_guncelle)
kurucu.add_edge(START, "hafizayi_guncelle")
kurucu.add_edge("hafizayi_guncelle", END)
depo = InMemoryStore()
hafiza = kurucu.compile(store=depo)
baglam = Baglam(kullanici_id="k1")
for mesaj in ["Vejetaryenim ve kedim var.", "Artık vejetaryen değilim."]:
    hafiza.invoke({"messages": [("user", mesaj)]}, context=baglam)
    print(f"{mesaj} -> depoda: {[o.key for o in depo.search(('kullanicilar', 'k1'))]}")
# kontrol: llm
