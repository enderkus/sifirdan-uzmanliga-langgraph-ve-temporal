from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class Durum(TypedDict):
    taslak: str
    karar: str
    sonuc: str


def taslak_yaz(state: Durum) -> dict:
    return {"taslak": "Sayın Yılmaz, sözleşmenizi 1 Ocak itibarıyla feshediyoruz."}


def onay_iste(state: Durum) -> dict:
    karar = interrupt({"soru": "Bu e-posta gönderilsin mi?", "taslak": state["taslak"]})
    return {"karar": karar}


def gonder(state: Durum) -> dict:
    if state["karar"] == "evet":
        return {"sonuc": "e-posta gönderildi"}
    return {"sonuc": "gönderim iptal edildi"}


kurucu = StateGraph(Durum)
kurucu.add_sequence([taslak_yaz, onay_iste, gonder])
kurucu.add_edge(START, "taslak_yaz")
kurucu.add_edge("gonder", END)
graf = kurucu.compile(checkpointer=InMemorySaver())       # kesinti için checkpointer şart
yapilandirma = {"configurable": {"thread_id": "eposta-1"}}

# 1) Graf çalışır ve interrupt() noktasında durur
sonuc = graf.invoke({}, yapilandirma)
kesinti = sonuc["__interrupt__"][0]
print(f"Graf durdu. Sıradaki düğüm: {graf.get_state(yapilandirma).next}")
print(f"Soru  : {kesinti.value['soru']}")
print(f"Taslak: {kesinti.value['taslak']}")

# 2) Bir insan karar verir (burada klavyeden)
cevap = input("Cevabınız (evet/hayır): ")

# 3) Graf, insanın cevabıyla kaldığı yerden devam eder
sonuc = graf.invoke(Command(resume=cevap), yapilandirma)
print(f"Sonuç: {sonuc['sonuc']}")
# kontrol: girdi: hayır
