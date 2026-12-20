# Bölüm 20 — Alıştırma 1, 2 ve 3'ün çözümleri (pytest ile çalıştırılır)
import sys
from collections import Counter
from pathlib import Path
from typing import TypedDict

import pytest
from langchain.agents import create_agent
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "bolum20"))
from destek import graf_olustur  # noqa: E402
from sahte_model import sahte_model  # noqa: E402


# --- Alıştırma 1a ---
def test_teknik_istem_icerigi():
    model = sahte_model("teknik", "Modemi yeniden başlatın.")
    graf_olustur(model).invoke({"mesaj": "İnternet kesik."})
    assert "Teknik destek" in model.gelen_istemler[1]
    assert "İnternet kesik." in model.gelen_istemler[1]


# --- Alıştırma 1b ---
def test_ayni_thread_ikinci_mesaj():
    model = sahte_model("fatura", "Fatura yanıtı", "genel")
    graf = graf_olustur(model, checkpointer=InMemorySaver())
    yapilandirma = {"configurable": {"thread_id": "musteri-1"}}
    graf.invoke({"mesaj": "Fatura sorunu"}, yapilandirma)
    ikinci = graf.invoke({"mesaj": "Teşekkürler"}, yapilandirma)
    assert ikinci["mesaj"] == "Teşekkürler"
    assert ikinci["kategori"] == "genel"
    assert len(list(graf.get_state_history(yapilandirma))) > 4    # iki çalıştırmanın kayıtları


# --- Alıştırma 2: Asenkron test ---
class Durum(TypedDict, total=False):
    soru: str
    cevap: str


def asenkron_graf(model):
    async def cevapla(state: Durum) -> Durum:
        return {"cevap": (await model.ainvoke(state["soru"])).text}

    kurucu = StateGraph(Durum)
    kurucu.add_node("cevapla", cevapla)
    kurucu.add_edge(START, "cevapla")
    kurucu.add_edge("cevapla", END)
    return kurucu.compile()


@pytest.mark.asyncio
async def test_asenkron_dugum():
    model = sahte_model("Ankara")
    sonuc = await asenkron_graf(model).ainvoke({"soru": "Başkent?"})
    assert sonuc["cevap"] == "Ankara"
    assert model.gelen_istemler == ["Başkent?"]


# --- Alıştırma 3: Araç kullanım sayacı ---
class AracSayaci(BaseCallbackHandler):
    def __init__(self):
        self.sayac = Counter()
        self.hatalar = 0

    def on_tool_start(self, serialized, input_str, **kwargs):
        self.sayac[serialized["name"]] += 1

    def on_tool_error(self, error, **kwargs):
        self.hatalar += 1


@tool
def kur_getir(para_birimi: str) -> str:
    """Bir para biriminin TL karşılığını döndürür."""
    return {"USD": "40", "EUR": "46"}[para_birimi]


def test_arac_sayaci():
    istek = AIMessage("", tool_calls=[
        {"name": "kur_getir", "args": {"para_birimi": "USD"}, "id": "1"},
        {"name": "kur_getir", "args": {"para_birimi": "EUR"}, "id": "2"},
    ])
    ajan = create_agent(sahte_model(istek, "USD 40, EUR 46 TL."), [kur_getir])
    sayac = AracSayaci()
    ajan.invoke({"messages": [("user", "Kurlar?")]}, {"callbacks": [sayac]})
    assert sayac.sayac == {"kur_getir": 2}
    assert sayac.hatalar == 0
# kontrol: pytest
