from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from araclar import doviz_cevir, hava_durumu, hesapla

ARACLAR = [hava_durumu, doviz_cevir, hesapla]
model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000).bind_tools(ARACLAR)
SISTEM = SystemMessage("Sen bir seyahat asistanısın. Gerektiğinde araçları kullan; kısa yanıt ver.")


def model_dugumu(state: MessagesState) -> dict:
    return {"messages": [model.invoke([SISTEM] + state["messages"])]}


kurucu = StateGraph(MessagesState)
kurucu.add_node("model", model_dugumu)
kurucu.add_node("tools", ToolNode(ARACLAR))
kurucu.add_edge(START, "model")
kurucu.add_conditional_edges("model", tools_condition)   # araç istendiyse "tools", yoksa END
kurucu.add_edge("tools", "model")                        # araç sonuçlarıyla modele dön
ajan = kurucu.compile()

soru = "Hafta sonu Ankara ve İzmir'e gideceğim. İkisinde de hava nasıl? Bir de 200 avro kaç TL eder?"
for adim in ajan.stream({"messages": [HumanMessage(soru)]}, stream_mode="updates"):
    for dugum, guncelleme in adim.items():
        for mesaj in guncelleme["messages"]:
            if dugum == "model" and mesaj.tool_calls:
                istekler = ", ".join(f"{c['name']}({c['args']})" for c in mesaj.tool_calls)
                print(f"[model] araç istedi: {istekler}")
            elif dugum == "model":
                print(f"[model] cevap: {mesaj.text}")
            else:
                print(f"[tools] {mesaj.name} -> {mesaj.content}")
# kontrol: llm
