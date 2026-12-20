from typing import TypedDict

from langgraph.graph import END, START, StateGraph


# --- Alt graf: metin ön işleme ---
class OnIsleme(TypedDict):
    metin: str
    temiz_metin: str


def bosluklari_duzelt(state: OnIsleme) -> dict:
    return {"temiz_metin": " ".join(state["metin"].split())}


def noktalama_ekle(state: OnIsleme) -> dict:
    metin = state["temiz_metin"]
    return {"temiz_metin": metin if metin.endswith((".", "!", "?")) else metin + "."}


alt_kurucu = StateGraph(OnIsleme)
alt_kurucu.add_sequence([bosluklari_duzelt, noktalama_ekle])
alt_kurucu.add_edge(START, "bosluklari_duzelt")
alt_kurucu.add_edge("noktalama_ekle", END)
on_isleme_grafi = alt_kurucu.compile()


# --- Ana graf: alt grafı bir düğüm olarak kullanır ---
class Durum(TypedDict):
    metin: str
    temiz_metin: str          # alt grafla ortak alan
    kelime_sayisi: int


def say(state: Durum) -> dict:
    return {"kelime_sayisi": len(state["temiz_metin"].split())}


kurucu = StateGraph(Durum)
kurucu.add_node("on_isleme", on_isleme_grafi)       # derlenmiş graf = düğüm
kurucu.add_node("say", say)
kurucu.add_edge(START, "on_isleme")
kurucu.add_edge("on_isleme", "say")
kurucu.add_edge("say", END)
graf = kurucu.compile()

girdi = {"metin": "  alt   graflar  büyük   sistemleri  düzenler "}
print(graf.invoke(girdi))

print("\nAlt graf adımları da görünsün (subgraphs=True):")
for parca in graf.stream(girdi, stream_mode="updates", subgraphs=True, version="v2"):
    konum = " > ".join(ad.split(":")[0] for ad in parca["ns"]) or "ana graf"
    print(f"  [{konum}] {parca['data']}")
