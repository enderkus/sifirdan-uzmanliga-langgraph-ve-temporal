from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    adimlar: list[str]


deneme_sayisi = 0


def veri_topla(state: Durum) -> dict:
    print("  veri_topla çalıştı")
    return {"adimlar": state["adimlar"] + ["veri toplandı"]}


def rapor_gonder(state: Durum) -> dict:
    global deneme_sayisi
    deneme_sayisi += 1
    print(f"  rapor_gonder çalıştı ({deneme_sayisi}. deneme)")
    if deneme_sayisi == 1:
        raise ConnectionError("e-posta sunucusuna ulaşılamadı")
    return {"adimlar": state["adimlar"] + ["rapor gönderildi"]}


def arsivle(state: Durum) -> dict:
    print("  arsivle çalıştı")
    return {"adimlar": state["adimlar"] + ["arşivlendi"]}


kurucu = StateGraph(Durum)
kurucu.add_sequence([veri_topla, rapor_gonder, arsivle])
kurucu.add_edge(START, "veri_topla")
kurucu.add_edge("arsivle", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "gunluk-rapor"}}

print("Birinci çalıştırma:")
try:
    graf.invoke({"adimlar": []}, yapilandirma)
except ConnectionError as hata:
    print(f"  HATA: {hata}")

print(f"Kalınan yer: {graf.get_state(yapilandirma).next}")

print("Devam (girdi olarak None):")
print(f"  Sonuç: {graf.invoke(None, yapilandirma)}")
