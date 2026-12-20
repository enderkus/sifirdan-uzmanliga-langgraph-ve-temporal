# Bölüm 18 — Alıştırma çözümleri
import asyncio
import json
import time
from pathlib import Path
from typing import TypedDict

from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, MessagesState, StateGraph

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


# --- Alıştırma 1: Yüzdeli ilerleme çubuğu ---
print("=== Alıştırma 1 ===")


class Is(TypedDict):
    adet: int
    sonuc: str


def uzun_is(state: Is) -> dict:
    yazici = get_stream_writer()
    for i in range(1, state["adet"] + 1):
        time.sleep(0.05)
        yazici({"yuzde": round(100 * i / state["adet"])})
    return {"sonuc": "bitti"}


kurucu = StateGraph(Is)
kurucu.add_node("uzun_is", uzun_is)
kurucu.add_edge(START, "uzun_is")
kurucu.add_edge("uzun_is", END)
for veri in kurucu.compile().stream({"adet": 5}, stream_mode="custom"):
    dolu = veri["yuzde"] // 10
    print(f"\r[{'#' * dolu}{' ' * (10 - dolu)}] %{veri['yuzde']}", end="", flush=True)
print()


# --- Alıştırma 2: Yalnızca son cevap ---
print("\n=== Alıştırma 2 ===")


class Urun(TypedDict):
    urun: str
    ozellikler: str
    tanitim: str
    kelime_sayisi: int


def ozellik_cikar(state: Urun) -> dict:
    return {"ozellikler": model.invoke(f"'{state['urun']}' için 3 satış özelliği yaz, kısa.").text}


def tanitim_yaz(state: Urun) -> dict:
    yanit = model.invoke(f"Bu özelliklerle 30 kelimelik bir tanıtım yaz:\n{state['ozellikler']}")
    return {"tanitim": yanit.text}


def denetle(state: Urun) -> dict:
    return {"kelime_sayisi": len(state["tanitim"].split())}


kurucu = StateGraph(Urun)
kurucu.add_sequence([ozellik_cikar, tanitim_yaz, denetle])
kurucu.add_edge(START, "ozellik_cikar")
kurucu.add_edge("denetle", END)
zincir = kurucu.compile()

BILGI = {"ozellik_cikar": "(özellikler çıkarılıyor...)", "denetle": "(metin denetleniyor...)"}
gosterilen = set()
for parca in zincir.stream({"urun": "bambu diş fırçası"}, stream_mode=["messages", "updates"], version="v2"):
    if parca["type"] == "messages":
        mesaj_parcasi, bilgi = parca["data"]
        dugum = bilgi["langgraph_node"]
        if dugum == "tanitim_yaz":
            print(mesaj_parcasi.text, end="", flush=True)
        elif dugum not in gosterilen:
            print(BILGI.get(dugum, ""))
            gosterilen.add(dugum)
    elif "denetle" in parca["data"]:
        print(f"\n{BILGI['denetle']} {parca['data']['denetle']['kelime_sayisi']} kelime")


# --- Alıştırma 3: Akış günlüğü ---
print("\n=== Alıştırma 3 ===")


@tool
def saat_kac(sehir: str) -> str:
    """Verilen şehirdeki yerel saati döndürür."""
    return "14:30"


ajan = create_agent(model=model, tools=[saat_kac], system_prompt="Kısa yanıt ver.")
GUNLUK = Path("ajan_gunlugu.jsonl")
with GUNLUK.open("w", encoding="utf-8") as dosya:
    for parca in ajan.stream({"messages": [("user", "Tokyo'da saat kaç?")]}, stream_mode="updates"):
        for dugum, guncelleme in parca.items():
            for mesaj in guncelleme["messages"]:
                kayit = {"dugum": dugum, "tur": mesaj.type, "icerik": mesaj.text[:60],
                         "arac_istekleri": [c["name"] for c in getattr(mesaj, "tool_calls", [])]}
                dosya.write(json.dumps(kayit, ensure_ascii=False) + "\n")
for satir in GUNLUK.read_text(encoding="utf-8").splitlines():
    kayit = json.loads(satir)
    print(f"{kayit['dugum']:<6} {kayit['tur']:<5} araçlar={kayit['arac_istekleri']}")
GUNLUK.unlink()


# --- Alıştırma 4: Eşzamanlı akışları birleştirmek ---
print("\n=== Alıştırma 4 ===")


async def cevapla(state: MessagesState) -> dict:
    return {"messages": [await model.ainvoke(state["messages"])]}


kurucu = StateGraph(MessagesState)
kurucu.add_node("cevapla", cevapla)
kurucu.add_edge(START, "cevapla")
kurucu.add_edge("cevapla", END)
sohbet = kurucu.compile()
etiket_degisimi = {"sayi": 0, "son": None}


async def akit(etiket: str, soru: str) -> None:
    async for parca, _ in sohbet.astream({"messages": [("user", soru)]}, stream_mode="messages"):
        if parca.text:
            if etiket_degisimi["son"] not in (None, etiket):
                etiket_degisimi["sayi"] += 1
            etiket_degisimi["son"] = etiket
            print(f"[{etiket}] {parca.text!r}", end=" ", flush=True)


async def main():
    await asyncio.gather(akit("A", "Tek cümleyle denizi anlat."), akit("B", "Tek cümleyle dağı anlat."))
    print(f"\nAkışlar arasında {etiket_degisimi['sayi']} kez geçiş oldu.")


asyncio.run(main())
# kontrol: llm
