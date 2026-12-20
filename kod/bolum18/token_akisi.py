from typing import TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


class Durum(TypedDict):
    konu: str
    baslik: str
    paragraf: str


def baslik_yaz(state: Durum) -> dict:
    yanit = model.invoke(f"'{state['konu']}' için kısa bir blog başlığı yaz. Yalnızca başlığı yaz.")
    return {"baslik": yanit.text}


def paragraf_yaz(state: Durum) -> dict:
    yanit = model.invoke(f"'{state['baslik']}' başlıklı yazı için iki cümlelik bir giriş paragrafı yaz.")
    return {"paragraf": yanit.text}


kurucu = StateGraph(Durum)
kurucu.add_sequence([baslik_yaz, paragraf_yaz])
kurucu.add_edge(START, "baslik_yaz")
kurucu.add_edge("paragraf_yaz", END)
graf = kurucu.compile()

onceki_dugum = None
parca_sayisi = 0
for parca, bilgi in graf.stream({"konu": "evde ekşi maya"}, stream_mode="messages"):
    dugum = bilgi["langgraph_node"]          # parçayı üreten düğüm
    if dugum != onceki_dugum:
        print(f"\n[{dugum}] ", end="")
        onceki_dugum = dugum
    print(parca.text, end="", flush=True)
    parca_sayisi += 1
print(f"\n\n({parca_sayisi} parça alındı)")
# kontrol: llm
