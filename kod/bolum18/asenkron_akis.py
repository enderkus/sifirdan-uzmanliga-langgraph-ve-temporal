import asyncio

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, MessagesState, StateGraph

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


async def cevapla(state: MessagesState) -> dict:
    return {"messages": [await model.ainvoke(state["messages"])]}


kurucu = StateGraph(MessagesState)
kurucu.add_node("cevapla", cevapla)
kurucu.add_edge(START, "cevapla")
kurucu.add_edge("cevapla", END)
graf = kurucu.compile()


async def akit(etiket: str, soru: str) -> str:
    metin = ""
    async for parca, _ in graf.astream({"messages": [("user", soru)]}, stream_mode="messages"):
        metin += parca.text
    return f"[{etiket}] {metin.strip()}"


async def main():
    sonuclar = await asyncio.gather(
        akit("A", "Tek cümleyle: Ay neden evre değiştirir?"),
        akit("B", "Tek cümleyle: Gökkuşağı nasıl oluşur?"),
    )
    for sonuc in sonuclar:
        print(sonuc)


asyncio.run(main())
# kontrol: llm
