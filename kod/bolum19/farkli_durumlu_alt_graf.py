from typing import TypedDict

from langgraph.graph import END, START, StateGraph


# --- Alt graf: kendi durum şeması olan bir "birim çevirici" ---
class Cevirici(TypedDict):
    deger: float
    birim: str
    sonuc: str


def cevir(state: Cevirici) -> dict:
    oranlar = {"mil": ("km", 1.609), "inç": ("cm", 2.54), "libre": ("kg", 0.4536)}
    hedef, oran = oranlar[state["birim"]]
    return {"sonuc": f"{state['deger'] * oran:.1f} {hedef}"}


alt_kurucu = StateGraph(Cevirici)
alt_kurucu.add_node("cevir", cevir)
alt_kurucu.add_edge(START, "cevir")
alt_kurucu.add_edge("cevir", END)
cevirici = alt_kurucu.compile()


# --- Ana graf: tamamen farklı alanlara sahip ---
class Urun(TypedDict):
    ad: str
    agirlik_libre: float
    ekran_inc: float
    etiket: str


def etiket_yaz(state: Urun) -> dict:
    # Alt grafı bir düğümün içinden, kendi şemasına uygun girdiyle çağırıyoruz
    agirlik = cevirici.invoke({"deger": state["agirlik_libre"], "birim": "libre"})["sonuc"]
    ekran = cevirici.invoke({"deger": state["ekran_inc"], "birim": "inç"})["sonuc"]
    return {"etiket": f"{state['ad']}: {agirlik}, ekran {ekran}"}


kurucu = StateGraph(Urun)
kurucu.add_node("etiket_yaz", etiket_yaz)
kurucu.add_edge(START, "etiket_yaz")
kurucu.add_edge("etiket_yaz", END)
graf = kurucu.compile()

print(graf.invoke({"ad": "Dizüstü X", "agirlik_libre": 3.3, "ekran_inc": 14})["etiket"])
