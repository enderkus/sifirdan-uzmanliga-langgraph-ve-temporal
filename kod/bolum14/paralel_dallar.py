import operator
import time
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    sehir: str
    bilgiler: Annotated[list[str], operator.add]
    plan: str


def hava_durumu(state: Durum) -> dict:
    time.sleep(0.5)                                 # yavaş bir servis çağrısı
    return {"bilgiler": ["hava: 24°C, güneşli"]}


def oteller(state: Durum) -> dict:
    time.sleep(0.5)
    return {"bilgiler": ["otel: 3 uygun seçenek"]}


def etkinlikler(state: Durum) -> dict:
    time.sleep(0.5)
    return {"bilgiler": ["etkinlik: caz festivali"]}


def plani_yaz(state: Durum) -> dict:
    return {"plan": f"{state['sehir']} planı -> " + " | ".join(sorted(state["bilgiler"]))}


kurucu = StateGraph(Durum)
for dugum in [hava_durumu, oteller, etkinlikler, plani_yaz]:
    kurucu.add_node(dugum)
for kol in ["hava_durumu", "oteller", "etkinlikler"]:
    kurucu.add_edge(START, kol)                     # dağıl (fan-out)
kurucu.add_edge(["hava_durumu", "oteller", "etkinlikler"], "plani_yaz")   # birleş (fan-in)
kurucu.add_edge("plani_yaz", END)
graf = kurucu.compile()

bas = time.perf_counter()
sonuc = graf.invoke({"sehir": "İzmir", "bilgiler": []})
print(sonuc["plan"])
print(f"Süre: {time.perf_counter() - bas:.1f} sn")
