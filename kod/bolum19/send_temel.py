import operator
import time
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send


class Durum(TypedDict):
    dosyalar: list[str]
    sonuclar: Annotated[list[str], operator.add]


class DosyaDurumu(TypedDict):      # her işçinin kendi küçük durumu
    dosya: str


def dagit(state: Durum) -> list[Send]:
    # Her dosya için 'isle' düğümüne ayrı bir görev gönder
    return [Send("isle", {"dosya": d}) for d in state["dosyalar"]]


def isle(state: DosyaDurumu) -> dict:
    time.sleep(0.5)                                  # yavaş bir iş
    return {"sonuclar": [f"{state['dosya']}: {len(state['dosya'])} karakter"]}


def raporla(state: Durum) -> dict:
    print(f"  raporla: {len(state['sonuclar'])} sonuç toplandı")
    return {}


kurucu = StateGraph(Durum)
kurucu.add_node("isle", isle)
kurucu.add_node("raporla", raporla)
kurucu.add_conditional_edges(START, dagit, ["isle"])
kurucu.add_edge("isle", "raporla")
kurucu.add_edge("raporla", END)
graf = kurucu.compile()

for dosyalar in (["a.txt", "rapor.pdf"], ["1.csv", "2.csv", "3.csv", "4.csv", "5.csv"]):
    bas = time.perf_counter()
    sonuc = graf.invoke({"dosyalar": dosyalar, "sonuclar": []})
    print(f"{len(dosyalar)} dosya, {time.perf_counter() - bas:.1f} sn: {sonuc['sonuclar']}")
