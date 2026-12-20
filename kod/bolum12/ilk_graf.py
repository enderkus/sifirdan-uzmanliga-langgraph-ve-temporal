from typing import TypedDict

from langgraph.graph import END, START, StateGraph


# 1) Durum: Graf boyunca taşınan ortak veri
class Durum(TypedDict):
    ad: str
    selam: str


# 2) Düğüm: Durumu okuyan ve bir güncelleme döndüren sıradan bir fonksiyon
def selamla(state: Durum) -> dict:
    return {"selam": f"Merhaba {state['ad']}, LangGraph'a hoş geldin!"}


# 3) Grafı kurmak
kurucu = StateGraph(Durum)
kurucu.add_node("selamla", selamla)
kurucu.add_edge(START, "selamla")
kurucu.add_edge("selamla", END)

# 4) Derlemek ve çalıştırmak
graf = kurucu.compile()
sonuc = graf.invoke({"ad": "Ayşe"})

print(sonuc)
print(sonuc["selam"])
