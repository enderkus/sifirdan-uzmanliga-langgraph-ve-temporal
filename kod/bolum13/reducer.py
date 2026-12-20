import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    son_adim: str                                   # reducer yok: üzerine yazılır
    gunluk: Annotated[list[str], operator.add]      # reducer var: listeler birleştirilir


def hazirla(state: Durum) -> dict:
    return {"son_adim": "hazırla", "gunluk": ["malzemeler hazırlandı"]}


def pisir(state: Durum) -> dict:
    return {"son_adim": "pişir", "gunluk": ["yemek pişirildi"]}


def sun(state: Durum) -> dict:
    return {"son_adim": "sun", "gunluk": ["yemek servis edildi"]}


kurucu = StateGraph(Durum)
kurucu.add_sequence([hazirla, pisir, sun])
kurucu.add_edge(START, "hazirla")
kurucu.add_edge("sun", END)
graf = kurucu.compile()

sonuc = graf.invoke({"son_adim": "", "gunluk": ["sipariş alındı"]})
print(f"son_adim: {sonuc['son_adim']}")
print("gunluk:")
for kayit in sonuc["gunluk"]:
    print(f"  - {kayit}")
