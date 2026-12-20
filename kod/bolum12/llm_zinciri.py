from typing import TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


class Durum(TypedDict):
    urun: str
    ozellikler: list[str]
    tanitim: str
    kelime_sayisi: int


def ozellik_cikar(state: Durum) -> dict:
    yanit = model.invoke(
        f"'{state['urun']}' için satışta öne çıkarılacak en önemli 3 özelliği yaz. "
        "Her satıra bir özellik yaz; numara, madde işareti ya da açıklama ekleme."
    )
    ozellikler = [satir.strip() for satir in yanit.text.splitlines() if satir.strip()]
    return {"ozellikler": ozellikler[:3]}


def tanitim_yaz(state: Durum) -> dict:
    liste = "\n".join(f"- {o}" for o in state["ozellikler"])
    yanit = model.invoke(
        f"Şu özellikleri kullanarak '{state['urun']}' için en fazla 40 kelimelik, "
        f"samimi bir tanıtım metni yaz. Yalnızca metni yaz.\n\nÖzellikler:\n{liste}"
    )
    return {"tanitim": yanit.text.strip()}


def denetle(state: Durum) -> dict:
    return {"kelime_sayisi": len(state["tanitim"].split())}


kurucu = StateGraph(Durum)
kurucu.add_sequence([ozellik_cikar, tanitim_yaz, denetle])
kurucu.add_edge(START, "ozellik_cikar")
kurucu.add_edge("denetle", END)
graf = kurucu.compile()

sonuc = graf.invoke({"urun": "katlanabilir elektrikli bisiklet"})

print("Özellikler:")
for ozellik in sonuc["ozellikler"]:
    print(f"  - {ozellik}")
print(f"\nTanıtım ({sonuc['kelime_sayisi']} kelime):\n{sonuc['tanitim']}")
# kontrol: llm
