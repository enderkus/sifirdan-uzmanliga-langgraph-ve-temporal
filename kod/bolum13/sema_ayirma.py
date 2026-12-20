from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class Girdi(TypedDict):
    soru: str


class Cikti(TypedDict):
    cevap: str


class IcDurum(TypedDict):          # grafın içinde kullanılan tam durum
    soru: str
    anahtar_kelimeler: list[str]
    belgeler: list[str]
    cevap: str


BELGELER = {
    "iade": "Ürünler 14 gün içinde iade edilebilir.",
    "kargo": "Kargo 2-4 iş gününde teslim edilir.",
    "garanti": "Elektronik ürünlerde garanti 2 yıldır.",
}


def kelimelere_ayir(state: Girdi) -> dict:
    return {"anahtar_kelimeler": state["soru"].lower().strip("?").split()}


def belge_bul(state: IcDurum) -> dict:
    bulunan = [metin for konu, metin in BELGELER.items() if konu in state["anahtar_kelimeler"]]
    return {"belgeler": bulunan}


def cevapla(state: IcDurum) -> dict:
    cevap = " ".join(state["belgeler"]) or "Bu konuda bilgim yok."
    return {"cevap": cevap}


kurucu = StateGraph(IcDurum, input_schema=Girdi, output_schema=Cikti)
kurucu.add_sequence([kelimelere_ayir, belge_bul, cevapla])
kurucu.add_edge(START, "kelimelere_ayir")
kurucu.add_edge("cevapla", END)
graf = kurucu.compile()

print(graf.invoke({"soru": "Kargo ne zaman gelir?"}))
print(graf.invoke({"soru": "Garanti ve iade koşulları neler?"}))
