import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    siparis: str
    adimlar: Annotated[list[str], operator.add]


def onayla(state: Durum) -> dict:
    return {"adimlar": ["onaylandı"]}


def hazirla(state: Durum) -> dict:
    return {"adimlar": ["hazırlandı"]}


def kargola(state: Durum) -> dict:
    return {"adimlar": ["kargolandı"]}


kurucu = StateGraph(Durum)
kurucu.add_sequence([onayla, hazirla, kargola])
kurucu.add_edge(START, "onayla")
kurucu.add_edge("kargola", END)
graf = kurucu.compile()
girdi = {"siparis": "S-7", "adimlar": []}

print('stream_mode="values"  (her adımdan sonra durumun TAMAMI):')
for parca in graf.stream(girdi, stream_mode="values"):
    print(f"  {parca}")

print('\nstream_mode="updates" (her adımda yalnızca DEĞİŞEN kısım):')
for parca in graf.stream(girdi, stream_mode="updates"):
    print(f"  {parca}")
