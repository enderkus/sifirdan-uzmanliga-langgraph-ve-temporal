from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    sepet: list[str]
    notlar: list[str]          # HATA: reducer yok, her yazım öncekini siler


def sepeti_kontrol_et(state: Durum) -> dict:
    return {"notlar": [f"sepette {len(state['sepet'])} ürün var"]}


def stok_kontrol_et(state: Durum) -> dict:
    return {"notlar": ["bütün ürünler stokta"]}


def kargo_hesapla(state: Durum) -> dict:
    return {"notlar": ["kargo ücretsiz"]}


kurucu = StateGraph(Durum)
kurucu.add_sequence([sepeti_kontrol_et, stok_kontrol_et, kargo_hesapla])
kurucu.add_edge(START, "sepeti_kontrol_et")
kurucu.add_edge("kargo_hesapla", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "siparis-42"}}

print("1) Belirti: Üç not bekliyorduk.")
sonuc = graf.invoke({"sepet": ["kitap", "kalem"], "notlar": []}, yapilandirma)
print(f"   notlar = {sonuc['notlar']}\n")

print("2) Durum geçmişini eskiden yeniye inceleyelim:")
for anlik in reversed(list(graf.get_state_history(yapilandirma))):
    adim = anlik.metadata["step"]
    sonraki = anlik.next[0] if anlik.next else "-"
    print(f"   adım {adim:>2} | sıradaki: {sonraki:<18} | notlar = {anlik.values.get('notlar')}")

print("\n3) Aynı grafı print_mode ile çalıştıralım (her adımın güncellemesi ekrana basılır):")
graf.invoke({"sepet": ["kitap"], "notlar": []}, {"configurable": {"thread_id": "siparis-43"}},
            print_mode="updates")
