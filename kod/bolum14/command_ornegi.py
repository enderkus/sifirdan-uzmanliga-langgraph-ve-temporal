from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command


class Durum(TypedDict):
    tutar: float
    bakiye: float
    sonuc: str


def odeme_kontrol(state: Durum) -> Command[Literal["odemeyi_al", "reddet"]]:
    if state["tutar"] <= state["bakiye"]:
        return Command(goto="odemeyi_al")
    eksik = state["tutar"] - state["bakiye"]
    return Command(update={"sonuc": f"{eksik:.2f} TL eksik"}, goto="reddet")


def odemeyi_al(state: Durum) -> dict:
    return {"bakiye": state["bakiye"] - state["tutar"], "sonuc": "ödeme alındı"}


def reddet(state: Durum) -> dict:
    return {"sonuc": f"reddedildi ({state['sonuc']})"}


kurucu = StateGraph(Durum)
kurucu.add_node("odeme_kontrol", odeme_kontrol)
kurucu.add_node("odemeyi_al", odemeyi_al)
kurucu.add_node("reddet", reddet)
kurucu.add_edge(START, "odeme_kontrol")
kurucu.add_edge("odemeyi_al", END)
kurucu.add_edge("reddet", END)
graf = kurucu.compile()

print(graf.invoke({"tutar": 250, "bakiye": 1000, "sonuc": ""}))
print(graf.invoke({"tutar": 1250, "bakiye": 1000, "sonuc": ""}))
print([s.strip() for s in graf.get_graph().draw_mermaid().splitlines() if "-.->" in s])
