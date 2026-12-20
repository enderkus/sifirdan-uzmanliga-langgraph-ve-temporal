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
# kontrol: llm
