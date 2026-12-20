from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    adimlar: list[str]


def hazirla(state: Durum) -> dict:
    return {"adimlar": state["adimlar"] + ["hazırlandı"]}


def yayinla(state: Durum) -> dict:
    return {"adimlar": state["adimlar"] + ["yayınlandı"]}


kurucu = StateGraph(Durum)
kurucu.add_sequence([hazirla, yayinla])
kurucu.add_edge(START, "hazirla")
kurucu.add_edge("yayinla", END)
graf = kurucu.compile(checkpointer=InMemorySaver(), interrupt_before=["yayinla"])
yapilandirma = {"configurable": {"thread_id": "hata-ayiklama"}}

graf.invoke({"adimlar": []}, yapilandirma)
anlik = graf.get_state(yapilandirma)
print(f"Durdu. Durum: {anlik.values}, sıradaki: {anlik.next}")

print(f"Devam: {graf.invoke(None, yapilandirma)}")
