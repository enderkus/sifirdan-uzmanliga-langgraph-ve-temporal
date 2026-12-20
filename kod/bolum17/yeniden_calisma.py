from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class Durum(TypedDict):
    tutar: int
    onay: bool


def odeme_onayi(state: Durum) -> dict:
    print(f"  [düğüm başladı] {state['tutar']} TL için SMS kodu gönderiliyor...")   # YAN ETKİ!
    onay = interrupt(f"{state['tutar']} TL'lik ödemeyi onaylıyor musunuz?")
    print(f"  [düğüm devam etti] onay = {onay}")
    return {"onay": onay}


kurucu = StateGraph(Durum)
kurucu.add_node("odeme_onayi", odeme_onayi)
kurucu.add_edge(START, "odeme_onayi")
kurucu.add_edge("odeme_onayi", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "odeme-1"}}

print("İlk çalıştırma:")
graf.invoke({"tutar": 500}, yapilandirma)
print("Devam:")
print(graf.invoke(Command(resume=True), yapilandirma))
