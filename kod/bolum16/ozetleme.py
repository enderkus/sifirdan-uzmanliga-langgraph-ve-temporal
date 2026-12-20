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
# kontrol: llm
