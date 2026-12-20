from typing import TypedDict

from langgraph.graph import START, StateGraph


class Durum(TypedDict):
    siparis: str
    durum: str


def onayla(state: Durum) -> dict:
    return {"durum": "onaylandı"}


def paketle(state: Durum) -> dict:
    return {"durum": "paketlendi"}


def kargola(state: Durum) -> dict:
    return {"durum": "kargoda"}


kurucu = StateGraph(Durum)
kurucu.add_sequence([onayla, paketle, kargola])   # düğümleri sırayla ekle ve bağla
kurucu.add_edge(START, "onayla")
graf = kurucu.compile()

print(graf.get_graph().draw_mermaid())
print(graf.invoke({"siparis": "S-42"}))
