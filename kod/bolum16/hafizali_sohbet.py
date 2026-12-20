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
# kontrol: llm
