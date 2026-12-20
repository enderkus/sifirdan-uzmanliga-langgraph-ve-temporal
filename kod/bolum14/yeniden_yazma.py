from typing import Literal, TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)

KURALLAR = ("boşluklar dahil 20 ile 22 karakter arasında olmalı, 'kahve' kelimesini içermeli "
            "ve ünlem işaretiyle bitmeli")
EN_FAZLA_DENEME = 3


class Durum(TypedDict):
    urun: str
    slogan: str
    geri_bildirim: str
    deneme: int


def yaz(state: Durum) -> dict:
    istem = f"'{state['urun']}' için bir slogan yaz. Slogan {KURALLAR}. Yalnızca sloganı yaz."
    if state.get("geri_bildirim"):
        istem += f"\nÖnceki denemen: {state['slogan']}\nSorunlar: {state['geri_bildirim']}"
    slogan = model.invoke(istem).text.strip().strip('"')
    deneme = state.get("deneme", 0) + 1
    print(f"  {deneme}. deneme: {slogan}")
    return {"slogan": slogan, "deneme": deneme}


def denetle(state: Durum) -> dict:
    slogan = state["slogan"]
    sorunlar = []
    if not 20 <= len(slogan) <= 22:
        sorunlar.append(f"{len(slogan)} karakter, 20 ile 22 arasında olmalı")
    if "kahve" not in slogan.lower():
        sorunlar.append("'kahve' kelimesi yok")
    if not slogan.endswith("!"):
        sorunlar.append("ünlem işaretiyle bitmiyor")
    print(f"     denetim: {'; '.join(sorunlar) or 'geçti'}")
    return {"geri_bildirim": "; ".join(sorunlar)}


def devam_mi(state: Durum) -> Literal["yaz", "__end__"]:
    if not state["geri_bildirim"]:
        return END                       # denetimden geçti
    if state["deneme"] >= EN_FAZLA_DENEME:
        return END                       # deneme hakkı bitti
    return "yaz"                         # geri bildirimle yeniden yaz


kurucu = StateGraph(Durum)
kurucu.add_node("yaz", yaz)
kurucu.add_node("denetle", denetle)
kurucu.add_edge(START, "yaz")
kurucu.add_edge("yaz", "denetle")
kurucu.add_conditional_edges("denetle", devam_mi)
graf = kurucu.compile()

sonuc = graf.invoke({"urun": "mahalle kahvecisi"})
durum = "kabul edildi" if not sonuc["geri_bildirim"] else "deneme hakkı bitti"
print(f"Sonuç ({sonuc['deneme']} deneme, {durum}): {sonuc['slogan']}")
# kontrol: llm
