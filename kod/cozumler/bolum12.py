# Bölüm 12 — Alıştırma çözümleri
import asyncio
import time
from typing import TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


# --- Alıştırma 1: Not hesaplayıcı ---
print("=== Alıştırma 1 ===")


class NotDurumu(TypedDict):
    ad: str
    notlar: list[int]
    ortalama: float
    harf: str
    karne: str


def ortalama_hesapla(state: NotDurumu) -> dict:
    return {"ortalama": round(sum(state["notlar"]) / len(state["notlar"]), 1)}


def harf_notu_ver(state: NotDurumu) -> dict:
    o = state["ortalama"]
    harf = "AA" if o >= 85 else "BA" if o >= 70 else "CC" if o >= 50 else "FF"
    return {"harf": harf}


def karne_yaz(state: NotDurumu) -> dict:
    return {"karne": f"{state['ad']}: ortalama {state['ortalama']}, harf notu {state['harf']}"}


kurucu = StateGraph(NotDurumu)
kurucu.add_sequence([ortalama_hesapla, harf_notu_ver, karne_yaz])
kurucu.add_edge(START, "ortalama_hesapla")
kurucu.add_edge("karne_yaz", END)
not_grafi = kurucu.compile()

for guncelleme in not_grafi.stream({"ad": "Zeynep", "notlar": [80, 65, 90]}, stream_mode="updates"):
    print(guncelleme)
print(not_grafi.get_graph().draw_mermaid().count("-->"), "kenarlı bir şema üretildi")


# --- Alıştırma 2: Yapılandırılmış zincir ---
print("\n=== Alıştırma 2 ===")


class Ozellikler(BaseModel):
    ozellikler: list[str] = Field(min_length=3, max_length=3, description="Kısa satış özellikleri")


class UrunDurumu(TypedDict):
    urun: str
    ozellikler: list[str]
    tanitim: str


def ozellik_cikar(state: UrunDurumu) -> dict:
    cikarici = model.with_structured_output(Ozellikler, method="json_schema")
    sonuc = cikarici.invoke(f"'{state['urun']}' için satışta öne çıkarılacak en önemli 3 özellik.")
    return {"ozellikler": sonuc.ozellikler}


def tanitim_yaz(state: UrunDurumu) -> dict:
    yanit = model.invoke(
        f"Şu özelliklerle '{state['urun']}' için en fazla 30 kelimelik bir tanıtım yaz. "
        f"Yalnızca metni yaz: {', '.join(state['ozellikler'])}"
    )
    return {"tanitim": yanit.text.strip()}


kurucu = StateGraph(UrunDurumu)
kurucu.add_sequence([ozellik_cikar, tanitim_yaz])
kurucu.add_edge(START, "ozellik_cikar")
kurucu.add_edge("tanitim_yaz", END)
sonuc = kurucu.compile().invoke({"urun": "akıllı termos"})
print(f"{len(sonuc['ozellikler'])} özellik: {sonuc['ozellikler']}")
print(sonuc["tanitim"])


# --- Alıştırma 3 ve 4: Çevirmen hattı (senkron ve asenkron) ---
print("\n=== Alıştırma 3 ===")


class CeviriDurumu(TypedDict):
    orijinal: str
    ingilizce: str
    geri_ceviri: str


def cevir(metin: str, hedef: str) -> str:
    return model.invoke(f"Şu metni {hedef} diline çevir. Yalnızca çeviriyi yaz:\n{metin}").text.strip()


def ingilizceye(state: CeviriDurumu) -> dict:
    return {"ingilizce": cevir(state["orijinal"], "İngilizce")}


def turkceye(state: CeviriDurumu) -> dict:
    return {"geri_ceviri": cevir(state["ingilizce"], "Türkçe")}


def karsilastir(state: CeviriDurumu) -> dict:
    print(f"  Orijinal   : {state['orijinal']}")
    print(f"  İngilizce  : {state['ingilizce']}")
    print(f"  Geri çeviri: {state['geri_ceviri']}")
    return {}


kurucu = StateGraph(CeviriDurumu)
kurucu.add_sequence([ingilizceye, turkceye, karsilastir])
kurucu.add_edge(START, "ingilizceye")
kurucu.add_edge("karsilastir", END)
kurucu.compile().invoke({"orijinal": "Damlaya damlaya göl olur."})

print("\n=== Alıştırma 4 ===")


async def acevir(metin: str, hedef: str) -> str:
    yanit = await model.ainvoke(f"Şu metni {hedef} diline çevir. Yalnızca çeviriyi yaz:\n{metin}")
    return yanit.text.strip()


async def a_ingilizceye(state: CeviriDurumu) -> dict:
    return {"ingilizce": await acevir(state["orijinal"], "İngilizce")}


async def a_turkceye(state: CeviriDurumu) -> dict:
    return {"geri_ceviri": await acevir(state["ingilizce"], "Türkçe")}


kurucu = StateGraph(CeviriDurumu)
kurucu.add_sequence([a_ingilizceye, a_turkceye])
kurucu.add_edge(START, "a_ingilizceye")
kurucu.add_edge("a_turkceye", END)
asenkron_graf = kurucu.compile()

cumleler = ["Sabah erken kalktım.", "Kitap okumayı severim.", "Yarın hava yağmurlu olacak."]


async def main():
    bas = time.perf_counter()
    for cumle in cumleler:
        await asenkron_graf.ainvoke({"orijinal": cumle})
    sirali = time.perf_counter() - bas

    bas = time.perf_counter()
    sonuclar = await asyncio.gather(*(asenkron_graf.ainvoke({"orijinal": c}) for c in cumleler))
    eszamanli = time.perf_counter() - bas
    for s in sonuclar:
        print(f"  {s['orijinal']} -> {s['ingilizce']}")
    print(f"Eşzamanlı çalıştırma sıralıdan daha hızlı mı? {eszamanli < sirali}")


asyncio.run(main())
# kontrol: llm
