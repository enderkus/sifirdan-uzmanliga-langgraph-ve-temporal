from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)
SISTEM = SystemMessage("Sen yardımsever bir seyahat asistanısın. Yanıtların en fazla iki cümle olsun.")


def sohbet_et(state: MessagesState) -> dict:
    yanit = model.invoke([SISTEM] + state["messages"])
    return {"messages": [yanit]}           # add_messages sayesinde geçmişe eklenir


kurucu = StateGraph(MessagesState)
kurucu.add_node("sohbet_et", sohbet_et)
kurucu.add_edge(START, "sohbet_et")
kurucu.add_edge("sohbet_et", END)
graf = kurucu.compile()

# İlk tur
durum = graf.invoke({"messages": [HumanMessage("Kapadokya'ya ekimde gitmek mantıklı mı?")]})
print(f"Asistan: {durum['messages'][-1].text}\n")

# İkinci tur: önceki durumun mesajlarına yenisini ekleyerek devam ediyoruz
durum = graf.invoke({"messages": durum["messages"] + [HumanMessage("Orada kaç gün kalmalıyım?")]})
print(f"Asistan: {durum['messages'][-1].text}\n")

print(f"Durumdaki mesajlar: {[type(m).__name__ for m in durum['messages']]}")
# kontrol: llm
