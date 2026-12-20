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
# kontrol: llm
