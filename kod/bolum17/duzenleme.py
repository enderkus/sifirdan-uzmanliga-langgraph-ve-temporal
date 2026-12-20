from typing import TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


class Durum(TypedDict):
    konu: str
    gonderi: str
    yayinlandi: bool


def gonderi_yaz(state: Durum) -> dict:
    yanit = model.invoke(
        f"Şirketimizin sosyal medya hesabı için '{state['konu']}' konulu, "
        "en fazla 25 kelimelik bir gönderi yaz. Yalnızca gönderiyi yaz."
    )
    return {"gonderi": yanit.text.strip()}


def editor_incelemesi(state: Durum) -> dict:
    karar = interrupt({"gonderi": state["gonderi"], "secenekler": ["onayla", "duzenle", "reddet"]})
    if karar["islem"] == "duzenle":
        return {"gonderi": karar["yeni_metin"], "yayinlandi": True}
    return {"yayinlandi": karar["islem"] == "onayla"}


kurucu = StateGraph(Durum)
kurucu.add_sequence([gonderi_yaz, editor_incelemesi])
kurucu.add_edge(START, "gonderi_yaz")
kurucu.add_edge("editor_incelemesi", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "gonderi-1"}}

sonuc = graf.invoke({"konu": "yeni şubemizin açılışı"}, yapilandirma)
print(f"Modelin taslağı:\n  {sonuc['__interrupt__'][0].value['gonderi']}\n")

# Editör metni beğenmedi ve kendisi düzeltti
duzeltme = {"islem": "duzenle", "yeni_metin": "Kadıköy şubemiz cumartesi açılıyor! İlk 100 misafirimize kahve bizden."}
sonuc = graf.invoke(Command(resume=duzeltme), yapilandirma)
print(f"Yayınlanan ({'evet' if sonuc['yayinlandi'] else 'hayır'}):\n  {sonuc['gonderi']}")
# kontrol: llm
