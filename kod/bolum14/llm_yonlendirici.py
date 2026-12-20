from typing import Literal, TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


class Karar(BaseModel):
    kategori: Literal["fatura", "teknik", "genel"] = Field(
        description="fatura: ödeme, ücret, fatura ve hesaptan para çekilmesiyle ilgili her şey; "
        "teknik: uygulama, site ya da cihaz arızaları; genel: diğer her şey"
    )
    gerekce: str = Field(description="Kararın tek cümlelik gerekçesi")


class Durum(TypedDict):
    mesaj: str
    kategori: str
    gerekce: str
    yanit: str


siniflandirici = model.with_structured_output(Karar, method="json_schema")


def siniflandir(state: Durum) -> dict:
    karar = siniflandirici.invoke(
        "Müşteri mesajını sınıflandır. Para, ödeme ve ücretle ilgili her şey 'fatura' "
        f"kategorisindedir; sorun teknik görünse bile.\n\nMesaj: {state['mesaj']}"
    )
    return {"kategori": karar.kategori, "gerekce": karar.gerekce}


def fatura_ekibi(state: Durum) -> dict:
    return {"yanit": "Talebiniz muhasebe ekibine iletildi."}


def teknik_ekip(state: Durum) -> dict:
    return {"yanit": "Bir teknik destek kaydı açıldı."}


def genel_yanit(state: Durum) -> dict:
    return {"yanit": "Mesajınız için teşekkürler, en kısa sürede dönüş yapacağız."}


def yonlendir(state: Durum) -> Literal["fatura_ekibi", "teknik_ekip", "genel_yanit"]:
    return {"fatura": "fatura_ekibi", "teknik": "teknik_ekip"}.get(state["kategori"], "genel_yanit")


kurucu = StateGraph(Durum)
kurucu.add_node("siniflandir", siniflandir)
kurucu.add_node("fatura_ekibi", fatura_ekibi)
kurucu.add_node("teknik_ekip", teknik_ekip)
kurucu.add_node("genel_yanit", genel_yanit)
kurucu.add_edge(START, "siniflandir")
kurucu.add_conditional_edges("siniflandir", yonlendir)
for dugum in ["fatura_ekibi", "teknik_ekip", "genel_yanit"]:
    kurucu.add_edge(dugum, END)
graf = kurucu.compile()

mesajlar = [
    "Kartımdan aynı ay için iki kez para çekilmiş, ne oldu?",
    "Şifremi sıfırlamak istiyorum ama gelen bağlantı sayfayı açmıyor.",
    "Yeni şubeniz Kadıköy'de mi açılacak?",
]
for mesaj in mesajlar:
    sonuc = graf.invoke({"mesaj": mesaj})
    print(f"{mesaj}\n  [{sonuc['kategori']}] {sonuc['gerekce']}\n  -> {sonuc['yanit']}")
# kontrol: llm
