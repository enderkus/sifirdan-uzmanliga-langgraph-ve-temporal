import asyncio
import time
from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    sehir: str
    rapor: str


async def hava_getir(state: Durum) -> dict:
    await asyncio.sleep(1)            # gerçekte bir ağ çağrısı (API, model...)
    return {"rapor": f"{state['sehir']}: güneşli"}


kurucu = StateGraph(Durum)
kurucu.add_node("hava_getir", hava_getir)
kurucu.add_edge(START, "hava_getir")
kurucu.add_edge("hava_getir", END)
graf = kurucu.compile()


async def main():
    bas = time.perf_counter()
    sonuclar = await asyncio.gather(
        graf.ainvoke({"sehir": "İzmir"}),
        graf.ainvoke({"sehir": "Van"}),
        graf.ainvoke({"sehir": "Rize"}),
    )
    for sonuc in sonuclar:
        print(sonuc["rapor"])
    print(f"Üç çalıştırma toplam {time.perf_counter() - bas:.1f} sn sürdü")


asyncio.run(main())
