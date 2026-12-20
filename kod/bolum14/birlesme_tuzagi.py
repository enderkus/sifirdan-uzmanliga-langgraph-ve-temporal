import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    adimlar: Annotated[list[str], operator.add]


def kisa_kol(state: Durum) -> dict:
    return {"adimlar": ["kısa kol"]}


def uzun_kol_1(state: Durum) -> dict:
    return {"adimlar": ["uzun kol 1"]}


def uzun_kol_2(state: Durum) -> dict:
    return {"adimlar": ["uzun kol 2"]}


def birlestir(state: Durum) -> dict:
    print(f"    birlestir çalıştı, o ana kadar: {state['adimlar']}")
    return {"adimlar": ["birleştir"]}


def graf_kur(liste_ile: bool):
    kurucu = StateGraph(Durum)
    for dugum in [kisa_kol, uzun_kol_1, uzun_kol_2, birlestir]:
        kurucu.add_node(dugum)
    kurucu.add_edge(START, "kisa_kol")
    kurucu.add_edge(START, "uzun_kol_1")
    kurucu.add_edge("uzun_kol_1", "uzun_kol_2")
    if liste_ile:
        kurucu.add_edge(["kisa_kol", "uzun_kol_2"], "birlestir")   # ikisini de bekle
    else:
        kurucu.add_edge("kisa_kol", "birlestir")                  # ayrı ayrı kenarlar
        kurucu.add_edge("uzun_kol_2", "birlestir")
    kurucu.add_edge("birlestir", END)
    return kurucu.compile()


print("Ayrı kenarlarla:")
graf_kur(liste_ile=False).invoke({"adimlar": []})
print("Liste ile:")
graf_kur(liste_ile=True).invoke({"adimlar": []})
