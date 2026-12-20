from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

TARIFLER = {
    "menemen": ["yumurta", "domates", "biber"],
    "mercimek çorbası": ["mercimek", "soğan", "havuç"],
}
FIYATLAR = {"yumurta": 60, "domates": 35, "biber": 40, "mercimek": 55, "soğan": 20, "havuç": 25}


class Durum(TypedDict):
    yemek: str
    malzemeler: list[str]
    maliyet: int


def menu_sec(state: Durum) -> dict:
    return {"yemek": "menemen"}                      # varsayılan seçim


def liste_cikar(state: Durum) -> dict:
    return {"malzemeler": TARIFLER[state["yemek"]]}


def maliyet_hesapla(state: Durum) -> dict:
    return {"maliyet": sum(FIYATLAR[m] for m in state["malzemeler"])}


kurucu = StateGraph(Durum)
kurucu.add_sequence([menu_sec, liste_cikar, maliyet_hesapla])
kurucu.add_edge(START, "menu_sec")
kurucu.add_edge("maliyet_hesapla", END)
graf = kurucu.compile(checkpointer=InMemorySaver())
yapilandirma = {"configurable": {"thread_id": "aksam-yemegi"}}

print("İlk çalıştırma :", graf.invoke({}, yapilandirma))

# 1) Geçmişte menü seçildikten hemen sonraki kontrol noktasını bul
gecmis = list(graf.get_state_history(yapilandirma))
secim_sonrasi = next(k for k in gecmis if k.next == ("liste_cikar",))
print("Geri dönülen   :", secim_sonrasi.values, "| sıradaki:", secim_sonrasi.next)

# 2) Yeniden oynatma: o noktadan aynen devam et
print("Yeniden oynatma:", graf.invoke(None, secim_sonrasi.config))

# 3) Çatallanma: o noktadaki durumu değiştirip farklı bir yoldan devam et
catal = graf.update_state(secim_sonrasi.config, {"yemek": "mercimek çorbası"})
print("Çatallanma     :", graf.invoke(None, catal))

print("Son durum      :", graf.get_state(yapilandirma).values)
print("Toplam kontrol noktası:", len(list(graf.get_state_history(yapilandirma))))
