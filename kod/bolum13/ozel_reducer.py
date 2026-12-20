from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph


def sozlukleri_birlestir(eski: dict, yeni: dict) -> dict:
    """Yeni sözlükteki anahtarları eskisine ekler ya da günceller."""
    return {**eski, **yeni}


def benzersiz_ekle(eski: list, yeni: list) -> list:
    """Yeni elemanları, listede yoksa sona ekler."""
    return eski + [eleman for eleman in yeni if eleman not in eski]


class Durum(TypedDict):
    profil: Annotated[dict, sozlukleri_birlestir]
    ilgi_alanlari: Annotated[list[str], benzersiz_ekle]


def adres_ogren(state: Durum) -> dict:
    return {"profil": {"sehir": "Eskişehir"}, "ilgi_alanlari": ["müzik", "yüzme"]}


def is_ogren(state: Durum) -> dict:
    return {"profil": {"meslek": "mimar", "yas": 35}, "ilgi_alanlari": ["yüzme", "satranç"]}


kurucu = StateGraph(Durum)
kurucu.add_sequence([adres_ogren, is_ogren])
kurucu.add_edge(START, "adres_ogren")
kurucu.add_edge("is_ogren", END)
graf = kurucu.compile()

sonuc = graf.invoke({"profil": {"ad": "Selin", "yas": 34}, "ilgi_alanlari": ["müzik"]})
print(sonuc["profil"])
print(sonuc["ilgi_alanlari"])
