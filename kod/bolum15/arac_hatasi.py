from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from araclar import hava_durumu

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000).bind_tools([hava_durumu])


def model_dugumu(state: MessagesState) -> dict:
    return {"messages": [model.invoke(state["messages"])]}


kurucu = StateGraph(MessagesState)
kurucu.add_node("model", model_dugumu)
kurucu.add_node("tools", ToolNode([hava_durumu], handle_tool_errors=True))
kurucu.add_edge(START, "model")
kurucu.add_conditional_edges("model", tools_condition)
kurucu.add_edge("tools", "model")
ajan = kurucu.compile()

sonuc = ajan.invoke({"messages": [HumanMessage("Smyrna'da hava nasıl?")]})
for mesaj in sonuc["messages"][1:]:
    if mesaj.type == "ai" and mesaj.tool_calls:
        print(f"[model] {mesaj.tool_calls[0]['name']}({mesaj.tool_calls[0]['args']})")
    elif mesaj.type == "tool":
        print(f"[araç, durum={mesaj.status}] {mesaj.content}")
    else:
        print(f"[model] {mesaj.text}")
# kontrol: llm
