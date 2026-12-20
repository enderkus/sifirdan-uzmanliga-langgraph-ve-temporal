from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field, ValidationError


class Siparis(BaseModel):
    urun: str
    adet: int = Field(gt=0)
    toplam: float = 0.0


FIYATLAR = {"defter": 45.0, "kalem": 12.5}


def hesapla(state: Siparis) -> dict:
    return {"toplam": FIYATLAR[state.urun] * state.adet}   # alanlara nokta ile erişilir


kurucu = StateGraph(Siparis)
kurucu.add_node("hesapla", hesapla)
kurucu.add_edge(START, "hesapla")
kurucu.add_edge("hesapla", END)
graf = kurucu.compile()

print(graf.invoke({"urun": "defter", "adet": 3}))

try:
    graf.invoke({"urun": "kalem", "adet": 0})
except ValidationError as hata:
    print(f"Geçersiz girdi: {hata.errors()[0]['loc']} -> {hata.errors()[0]['msg']}")
