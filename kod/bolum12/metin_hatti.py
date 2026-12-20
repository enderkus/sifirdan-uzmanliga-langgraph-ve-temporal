from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    ham_metin: str
    temiz_metin: str
    kelime_sayisi: int
    en_uzun_kelime: str
    rapor: str


def temizle(state: Durum) -> dict:
    print("  [temizle] çalışıyor")
    metin = " ".join(state["ham_metin"].split())      # fazla boşlukları at
    return {"temiz_metin": metin}


def incele(state: Durum) -> dict:
    print("  [incele] çalışıyor")
    kelimeler = state["temiz_metin"].strip(".!?").split()
    return {
        "kelime_sayisi": len(kelimeler),
        "en_uzun_kelime": max(kelimeler, key=len),
    }


def raporla(state: Durum) -> dict:
    print("  [raporla] çalışıyor")
    return {
        "rapor": f"{state['kelime_sayisi']} kelime; en uzunu '{state['en_uzun_kelime']}'"
    }


kurucu = StateGraph(Durum)
kurucu.add_node("temizle", temizle)
kurucu.add_node("incele", incele)
kurucu.add_node("raporla", raporla)
kurucu.add_edge(START, "temizle")
kurucu.add_edge("temizle", "incele")
kurucu.add_edge("incele", "raporla")
kurucu.add_edge("raporla", END)
graf = kurucu.compile()

girdi = {"ham_metin": "  Graflar,    ajanların   yol    haritasıdır.  "}

print("invoke:")
sonuc = graf.invoke(girdi)
print(f"Rapor: {sonuc['rapor']}\n")

print("stream (her adımın güncellemesi):")
for guncelleme in graf.stream(girdi, stream_mode="updates"):
    print(f"  -> {guncelleme}")
