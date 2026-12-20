from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    sehir: str
    sicaklik: int


def hava_getir(state: Durum) -> dict:
    return {"sicakllik": 18}          # yazım hatası: 'sicakllik'


kurucu = StateGraph(Durum)
kurucu.add_node("hava_getir", hava_getir)
kurucu.add_edge(START, "hava_getir")
kurucu.add_edge("hava_getir", END)
graf = kurucu.compile()

sonuc = graf.invoke({"sehir": "Bursa"})
print(sonuc)
print(sonuc.get("sicaklik", "sıcaklık bilgisi yok!"))
