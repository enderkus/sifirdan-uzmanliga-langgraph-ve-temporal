import operator
from typing import Annotated, TypedDict

from langgraph.errors import InvalidUpdateError
from langgraph.graph import END, START, StateGraph


def graf_kur(durum_sinifi):
    def fiyat_bak(state) -> dict:
        return {"bulgular": ["fiyat: 1.250 TL"]}

    def yorum_bak(state) -> dict:
        return {"bulgular": ["yorumlar: 4.6/5"]}

    kurucu = StateGraph(durum_sinifi)
    kurucu.add_node("fiyat_bak", fiyat_bak)
    kurucu.add_node("yorum_bak", yorum_bak)
    kurucu.add_edge(START, "fiyat_bak")      # START'tan iki kenar:
    kurucu.add_edge(START, "yorum_bak")      # iki düğüm aynı adımda, paralel çalışır
    kurucu.add_edge("fiyat_bak", END)
    kurucu.add_edge("yorum_bak", END)
    return kurucu.compile()


class ReducersizDurum(TypedDict):
    bulgular: list[str]


class ReducerliDurum(TypedDict):
    bulgular: Annotated[list[str], operator.add]


try:
    graf_kur(ReducersizDurum).invoke({"bulgular": []})
except InvalidUpdateError as hata:
    print(f"Reducer olmadan: {str(hata).splitlines()[0]}")

sonuc = graf_kur(ReducerliDurum).invoke({"bulgular": []})
print(f"Reducer ile: {sonuc['bulgular']}")
