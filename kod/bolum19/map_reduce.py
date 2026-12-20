import operator
from typing import Annotated, TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)

YORUMLAR = [
    "Kargo çok hızlı geldi ama kutu ezilmişti.",
    "Ürün harika, tam beklediğim gibi. Tekrar alırım!",
    "İki hafta sonra bozuldu, müşteri hizmetlerine ulaşamadım.",
    "Fiyatına göre gayet iyi, sadece rengi fotoğraftakinden biraz farklı.",
]


class Durum(TypedDict):
    yorumlar: list[str]
    analizler: Annotated[list[str], operator.add]
    rapor: str


class YorumDurumu(TypedDict):
    yorum: str


def dagit(state: Durum) -> list[Send]:
    return [Send("analiz_et", {"yorum": y}) for y in state["yorumlar"]]


def analiz_et(state: YorumDurumu) -> dict:                    # "map" adımı
    yanit = model.invoke(
        "Bu müşteri yorumunun duygusunu (olumlu/olumsuz/karışık) ve ana konusunu "
        f"'duygu - konu' biçiminde, tek satırda yaz:\n{state['yorum']}"
    )
    return {"analizler": [yanit.text.strip()]}


def raporla(state: Durum) -> dict:                            # "reduce" adımı
    liste = "\n".join(f"- {a}" for a in state["analizler"])
    yanit = model.invoke(f"Bu yorum analizlerinden iki cümlelik bir yönetici özeti çıkar:\n{liste}")
    return {"rapor": yanit.text.strip()}


kurucu = StateGraph(Durum)
kurucu.add_node("analiz_et", analiz_et)
kurucu.add_node("raporla", raporla)
kurucu.add_conditional_edges(START, dagit, ["analiz_et"])
kurucu.add_edge("analiz_et", "raporla")
kurucu.add_edge("raporla", END)
graf = kurucu.compile()

sonuc = graf.invoke({"yorumlar": YORUMLAR, "analizler": []})
print("Analizler:")
for analiz in sonuc["analizler"]:
    print(f"  - {analiz}")
print(f"\nYönetici özeti:\n{sonuc['rapor']}")
# kontrol: llm
