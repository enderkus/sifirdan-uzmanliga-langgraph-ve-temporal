"""Test edeceğimiz uygulama: müşteri mesajlarını sınıflandırıp yanıtlayan bir graf."""
from typing import Literal, TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph

KATEGORILER = ("fatura", "teknik", "genel")


class Durum(TypedDict, total=False):
    mesaj: str
    kategori: str
    yanit: str


def kategori_temizle(model_ciktisi: str) -> str:
    """Modelin serbest metin cevabını geçerli bir kategoriye çevirir."""
    kelime = model_ciktisi.strip().strip(".!\"'")
    kelime = kelime.replace("İ", "i").replace("I", "ı").lower()     # Türkçe küçük harf
    return kelime if kelime in KATEGORILER else "genel"


def yonlendir(state: Durum) -> Literal["fatura_yaniti", "teknik_yanit", "genel_yanit"]:
    return {"fatura": "fatura_yaniti", "teknik": "teknik_yanit"}.get(state["kategori"], "genel_yanit")


def graf_olustur(model: BaseChatModel, checkpointer=None):
    """Grafı, dışarıdan verilen bir modelle kurar."""

    def siniflandir(state: Durum) -> Durum:
        yanit = model.invoke(
            "Bu müşteri mesajını sınıflandır. Yalnızca tek kelime yaz: fatura, teknik ya da genel.\n"
            f"Mesaj: {state['mesaj']}"
        )
        return {"kategori": kategori_temizle(yanit.text)}

    def fatura_yaniti(state: Durum) -> Durum:
        yanit = model.invoke(f"Fatura ekibi olarak bu mesaja kısa ve nazik bir yanıt yaz:\n{state['mesaj']}")
        return {"yanit": yanit.text}

    def teknik_yanit(state: Durum) -> Durum:
        yanit = model.invoke(f"Teknik destek olarak bu soruna kısa, adım adım bir çözüm yaz:\n{state['mesaj']}")
        return {"yanit": yanit.text}

    def genel_yanit(state: Durum) -> Durum:
        return {"yanit": "Mesajınız ilgili ekibe iletildi. En kısa sürede dönüş yapacağız."}

    kurucu = StateGraph(Durum)
    kurucu.add_node("siniflandir", siniflandir)
    kurucu.add_node("fatura_yaniti", fatura_yaniti)
    kurucu.add_node("teknik_yanit", teknik_yanit)
    kurucu.add_node("genel_yanit", genel_yanit)
    kurucu.add_edge(START, "siniflandir")
    kurucu.add_conditional_edges("siniflandir", yonlendir)
    for dugum in ("fatura_yaniti", "teknik_yanit", "genel_yanit"):
        kurucu.add_edge(dugum, END)
    return kurucu.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    from langchain_anthropic import ChatAnthropic

    graf = graf_olustur(ChatAnthropic(model="claude-opus-5-5", max_tokens=16000))
    print(graf.invoke({"mesaj": "Bu ay faturama iki kez abonelik ücreti yansımış."}))
# kontrol: llm
