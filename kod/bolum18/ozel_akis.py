import time
from typing import TypedDict

from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    dosyalar: list[str]
    rapor: str


def dosyalari_isle(state: Durum) -> dict:
    yazici = get_stream_writer()
    toplam = len(state["dosyalar"])
    for sira, dosya in enumerate(state["dosyalar"], start=1):
        time.sleep(0.2)                                   # uzun süren bir iş
        yazici({"ilerleme": f"{sira}/{toplam}", "dosya": dosya})
    return {"rapor": f"{toplam} dosya işlendi"}


kurucu = StateGraph(Durum)
kurucu.add_node("dosyalari_isle", dosyalari_isle)
kurucu.add_edge(START, "dosyalari_isle")
kurucu.add_edge("dosyalari_isle", END)
graf = kurucu.compile()

girdi = {"dosyalar": ["ocak.csv", "subat.csv", "mart.csv"]}
for mod, veri in graf.stream(girdi, stream_mode=["custom", "updates"]):
    if mod == "custom":
        print(f"  ilerleme: {veri['ilerleme']} ({veri['dosya']})")
    else:
        print(f"  güncelleme: {veri}")
