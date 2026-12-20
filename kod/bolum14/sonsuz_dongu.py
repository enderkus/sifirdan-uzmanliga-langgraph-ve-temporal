from typing import Literal, TypedDict

from langgraph.errors import GraphRecursionError
from langgraph.graph import START, StateGraph


class Durum(TypedDict):
    tur: int


def dusun(state: Durum) -> dict:
    return {"tur": state["tur"] + 1}


def devam_mi(state: Durum) -> Literal["dusun"]:
    return "dusun"                      # HATA: hiçbir zaman END'e gitmiyor


kurucu = StateGraph(Durum)
kurucu.add_node("dusun", dusun)
kurucu.add_edge(START, "dusun")
kurucu.add_conditional_edges("dusun", devam_mi)
graf = kurucu.compile()

try:
    graf.invoke({"tur": 0}, {"recursion_limit": 10})
except GraphRecursionError as hata:
    print(f"Durduruldu: {str(hata).splitlines()[0]}")
