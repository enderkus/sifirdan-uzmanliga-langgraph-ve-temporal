from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    sayi: int


def bir_ekle(state: Durum) -> dict:
    return {"sayi": state["sayi"] + 1}


def ikiyle_carp(state: Durum) -> dict:
    return {"sayi": state["sayi"] * 2}


kurucu = StateGraph(Durum)
kurucu.add_sequence([bir_ekle, ikiyle_carp])
kurucu.add_edge(START, "bir_ekle")
kurucu.add_edge("ikiyle_carp", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "deneme"}}

print(graf.invoke({"sayi": 3}, yapilandirma))

anlik = graf.get_state(yapilandirma)
print(f"\nŞu anki durum : {anlik.values}")
print(f"Sıradaki düğüm: {anlik.next}")
print(f"Adım          : {anlik.metadata['step']}")

print("\nKontrol noktaları (en yeniden en eskiye):")
for k in graf.get_state_history(yapilandirma):
    print(f"  adım {k.metadata['step']:>2}  kaynak={k.metadata['source']:<6} "
          f"sıradaki={str(k.next):<18} durum={k.values}")
