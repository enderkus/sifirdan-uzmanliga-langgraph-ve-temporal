from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class Durum(TypedDict, total=False):     # total=False: alanların hepsi zorunlu değil
    sehir: str
    sicaklik: int


def hava_getir(state: Durum) -> Durum:    # dönüş tipi artık Durum
    return {"sicakllik": 18}


kurucu = StateGraph(Durum)
kurucu.add_node("hava_getir", hava_getir)
kurucu.add_edge(START, "hava_getir")
kurucu.add_edge("hava_getir", END)
graf = kurucu.compile()

print(graf.invoke({"sehir": "Bursa"}))
