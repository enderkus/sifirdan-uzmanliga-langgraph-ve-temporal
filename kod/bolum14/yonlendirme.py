from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class Durum(TypedDict):
    mesaj: str
    kategori: str
    yanit: str


def siniflandir(state: Durum) -> dict:
    metin = state["mesaj"].lower()
    if "fatura" in metin or "ücret" in metin:
        kategori = "fatura"
    elif "çalışmıyor" in metin or "hata" in metin:
        kategori = "teknik"
    else:
        kategori = "genel"
    return {"kategori": kategori}


def fatura_ekibi(state: Durum) -> dict:
    return {"yanit": "Talebiniz muhasebe ekibine iletildi."}


def teknik_ekip(state: Durum) -> dict:
    return {"yanit": "Bir teknik destek kaydı açıldı."}


def genel_yanit(state: Durum) -> dict:
    return {"yanit": "Mesajınız için teşekkürler, en kısa sürede dönüş yapacağız."}


# Yönlendirme fonksiyonu: durumu okur, bir sonraki düğümün adını döndürür
def yonlendir(state: Durum) -> Literal["fatura_ekibi", "teknik_ekip", "genel_yanit"]:
    if state["kategori"] == "fatura":
        return "fatura_ekibi"
    if state["kategori"] == "teknik":
        return "teknik_ekip"
    return "genel_yanit"


kurucu = StateGraph(Durum)
kurucu.add_node("siniflandir", siniflandir)
kurucu.add_node("fatura_ekibi", fatura_ekibi)
kurucu.add_node("teknik_ekip", teknik_ekip)
kurucu.add_node("genel_yanit", genel_yanit)
kurucu.add_edge(START, "siniflandir")
kurucu.add_conditional_edges("siniflandir", yonlendir)
kurucu.add_edge("fatura_ekibi", END)
kurucu.add_edge("teknik_ekip", END)
kurucu.add_edge("genel_yanit", END)
graf = kurucu.compile()

for mesaj in ["Bu ayki faturam neden yüksek?", "Uygulama açılışta hata veriyor.", "Mağazanız kaçta açılıyor?"]:
    sonuc = graf.invoke({"mesaj": mesaj})
    print(f"{mesaj}\n  [{sonuc['kategori']}] {sonuc['yanit']}")

print("\nGrafın kenarları:")
for satir in graf.get_graph().draw_mermaid().splitlines():
    if "->" in satir:
        print(" ", satir.strip())
