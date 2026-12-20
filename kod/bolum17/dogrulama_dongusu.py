from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class Durum(TypedDict):
    yas: int


def yas_sor(state: Durum) -> dict:
    soru = "Yaşınız kaç?"
    while True:
        cevap = interrupt(soru)
        if cevap.isdigit() and 0 < int(cevap) < 120:
            return {"yas": int(cevap)}
        soru = f"'{cevap}' geçerli bir yaş değil. Lütfen 1-119 arası bir sayı girin:"


kurucu = StateGraph(Durum)
kurucu.add_node("yas_sor", yas_sor)
kurucu.add_edge(START, "yas_sor")
kurucu.add_edge("yas_sor", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "form-1"}}

sonuc = graf.invoke({}, yapilandirma)
while "__interrupt__" in sonuc:                      # graf soru sordukça cevap ver
    cevap = input(sonuc["__interrupt__"][0].value + " ")
    sonuc = graf.invoke(Command(resume=cevap), yapilandirma)
print(f"Kaydedilen yaş: {sonuc['yas']}")
# kontrol: girdi: otuz\n250\n34
