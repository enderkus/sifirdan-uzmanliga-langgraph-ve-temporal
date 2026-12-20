# Bölüm 17 — Alıştırma çözümleri
from typing import Literal, TypedDict

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.types import Command, interrupt

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


def calistir_ve_cevapla(graf, girdi, yapilandirma):
    """Grafı çalıştırır; kesinti oldukça soruyu gösterip klavyeden cevap alır."""
    sonuc = graf.invoke(girdi, yapilandirma)
    while "__interrupt__" in sonuc:
        cevap = input(f"  {sonuc['__interrupt__'][0].value} ")
        sonuc = graf.invoke(Command(resume=cevap), yapilandirma)
    return sonuc


# --- Alıştırma 1: İki aşamalı onay ---
print("=== Alıştırma 1 ===")


class Talep(TypedDict, total=False):
    urun: str
    tutar: int
    durum: str


def talep_olustur(state: Talep) -> Talep:
    return {"durum": "beklemede"}


def yonetici_onayi(state: Talep) -> Command[Literal["finans_onayi", "__end__"]]:
    cevap = interrupt(f"[Yönetici] {state['urun']} ({state['tutar']} TL) onaylıyor musunuz?")
    if cevap != "evet":
        return Command(update={"durum": "yönetici reddetti"}, goto=END)
    if state["tutar"] < 1000:
        return Command(update={"durum": "onaylandı"}, goto=END)
    return Command(goto="finans_onayi")


def finans_onayi(state: Talep) -> Talep:
    cevap = interrupt(f"[Finans] {state['urun']} ({state['tutar']} TL) onaylıyor musunuz?")
    return {"durum": "onaylandı" if cevap == "evet" else "finans reddetti"}


kurucu = StateGraph(Talep)
kurucu.add_node(talep_olustur)
kurucu.add_node(yonetici_onayi)
kurucu.add_node(finans_onayi)
kurucu.add_edge(START, "talep_olustur")
kurucu.add_edge("talep_olustur", "yonetici_onayi")
kurucu.add_edge("finans_onayi", END)
talep_grafi = kurucu.compile(checkpointer=InMemorySaver())

for no, talep in enumerate([{"urun": "klavye", "tutar": 600}, {"urun": "dizüstü bilgisayar", "tutar": 5000}]):
    sonuc = calistir_ve_cevapla(talep_grafi, talep, {"configurable": {"thread_id": f"talep-{no}"}})
    print(f"{talep['urun']}: {sonuc['durum']}")


# --- Alıştırma 2: Eksik bilgi tamamlama ---
print("\n=== Alıştırma 2 ===")


class Rezervasyon(TypedDict, total=False):
    sehir: str
    giris_tarihi: str
    kisi_sayisi: str


SORULAR = {"sehir": "Hangi şehir?", "giris_tarihi": "Giriş tarihi?", "kisi_sayisi": "Kaç kişi?"}


def bilgi_topla(state: Rezervasyon) -> Rezervasyon:
    guncelleme: Rezervasyon = {}
    for alan, soru in SORULAR.items():
        if not state.get(alan):
            guncelleme[alan] = interrupt(soru)       # type: ignore[literal-required]
    return guncelleme


kurucu = StateGraph(Rezervasyon)
kurucu.add_node(bilgi_topla)
kurucu.add_edge(START, "bilgi_topla")
kurucu.add_edge("bilgi_topla", END)
rezervasyon = kurucu.compile(checkpointer=InMemorySaver())
s = calistir_ve_cevapla(rezervasyon, {"sehir": "Antalya"}, {"configurable": {"thread_id": "otel"}})
print(f"Rezervasyon: {s['sehir']}, {s['giris_tarihi']}, {s['kisi_sayisi']} kişi")


# --- Alıştırma 3: Tutara göre onay ---
print("\n=== Alıştırma 3 ===")
GONDERILENLER = []


@tool
def para_gonder(alici: str, tutar: int) -> str:
    """Belirtilen kişiye belirtilen tutarda (TL) para gönderir."""
    GONDERILENLER.append((alici, tutar))
    return f"{alici} kişisine {tutar} TL gönderildi."


banka_modeli = model.bind_tools([para_gonder])


def asistan(state: MessagesState) -> dict:
    return {"messages": [banka_modeli.invoke([("system", "Sen bir bankacılık asistanısın. Kısa yanıt ver.")]
                                             + state["messages"])]}


def yonlendir(state: MessagesState) -> Literal["onay", "__end__"]:
    return "onay" if state["messages"][-1].tool_calls else END


def onay(state: MessagesState) -> dict:
    cagrilar = state["messages"][-1].tool_calls
    # 1) Önce bütün kararları topla: yan etkili hiçbir iş interrupt'tan önce yapılmamalı
    onaylilar = []
    for cagri in cagrilar:
        if cagri["args"]["tutar"] <= 1000:
            onaylilar.append(cagri["id"])
        elif interrupt(f"{cagri['args']['alici']} kişisine {cagri['args']['tutar']} TL onaylansın mı?") == "evet":
            onaylilar.append(cagri["id"])
    # 2) Bütün kesintiler bitti; ancak şimdi transferleri gerçekleştir
    sonuclar = []
    for cagri in cagrilar:
        if cagri["id"] in onaylilar:
            sonuclar.append(ToolMessage(para_gonder.invoke(cagri["args"]), tool_call_id=cagri["id"]))
        else:
            sonuclar.append(ToolMessage("Kullanıcı bu transferi reddetti.", tool_call_id=cagri["id"]))
    return {"messages": sonuclar}


kurucu = StateGraph(MessagesState)
kurucu.add_node(asistan)
kurucu.add_node(onay)
kurucu.add_edge(START, "asistan")
kurucu.add_conditional_edges("asistan", yonlendir)
kurucu.add_edge("onay", "asistan")
banka = kurucu.compile(checkpointer=InMemorySaver())
cfg = {"configurable": {"thread_id": "banka"}}

sonuc = banka.invoke({"messages": [("user", "Ali'ye 500 TL, Veli'ye 3000 TL gönder.")]}, cfg)
while "__interrupt__" in sonuc:
    print(f"  ONAY: {sonuc['__interrupt__'][0].value} -> hayır")
    sonuc = banka.invoke(Command(resume="hayır"), cfg)
print(f"Gerçekleşen transferler: {GONDERILENLER}")
# Not: Düğüm, her kesintiden sonra baştan çalışır (17.2). Transferleri kararları toplarken
# yapsaydık, küçük transfer her yeniden çalışmada tekrarlanırdı. Bu yüzden önce bütün kararları
# topladık, gerçek işlemleri ise son, kesintisiz çalışmada yaptık.


# --- Alıştırma 4: Ara katmanla ret ---
print("\n=== Alıştırma 4 ===")


@tool
def dosya_sil(yol: str) -> str:
    """Verilen yoldaki dosyayı siler."""
    return f"{yol} silindi"


ajan = create_agent(
    model=model,
    tools=[dosya_sil],
    middleware=[HumanInTheLoopMiddleware(interrupt_on={"dosya_sil": True})],
    checkpointer=InMemorySaver(),
)
cfg = {"configurable": {"thread_id": "ret"}}
ajan.invoke({"messages": [("user", "sunum.pptx dosyasını sil.")]}, cfg)
karar = {"decisions": [{"type": "reject", "message": "Bu dosya hâlâ kullanılıyor."}]}
sonuc = ajan.invoke(Command(resume=karar), cfg)
print(f"Asistan: {sonuc['messages'][-1].text}")
# kontrol: llm; girdi: evet\nevet\nhayır\n2027-03-14\n2
