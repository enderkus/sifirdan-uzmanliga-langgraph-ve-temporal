# Bölüm 14 — Alıştırma çözümleri
import operator
from typing import Annotated, Literal, TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command
from pydantic import BaseModel, Field

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


# --- Alıştırma 1: Sayı tahmin oyunu ---
print("=== Alıştırma 1 ===")


class Oyun(TypedDict):
    gizli: int
    alt: int
    ust: int
    tahmin: int
    ipucu: str
    deneme: int


def tahmin_et(state: Oyun) -> dict:
    tahmin = (state["alt"] + state["ust"]) // 2
    return {"tahmin": tahmin, "deneme": state["deneme"] + 1}


def degerlendir(state: Oyun) -> dict:
    t, g = state["tahmin"], state["gizli"]
    if t < g:
        print(f"  {state['deneme']}. tahmin {t}: büyük söyle")
        return {"ipucu": "büyük", "alt": t + 1}
    if t > g:
        print(f"  {state['deneme']}. tahmin {t}: küçük söyle")
        return {"ipucu": "küçük", "ust": t - 1}
    print(f"  {state['deneme']}. tahmin {t}: doğru!")
    return {"ipucu": "doğru"}


def devam(state: Oyun) -> Literal["tahmin_et", "__end__"]:
    if state["ipucu"] == "doğru" or state["deneme"] >= 10:
        return END
    return "tahmin_et"


kurucu = StateGraph(Oyun)
kurucu.add_node(tahmin_et)
kurucu.add_node(degerlendir)
kurucu.add_edge(START, "tahmin_et")
kurucu.add_edge("tahmin_et", "degerlendir")
kurucu.add_conditional_edges("degerlendir", devam)
sonuc = kurucu.compile().invoke({"gizli": 37, "alt": 1, "ust": 100, "deneme": 0})
print(f"{sonuc['deneme']} denemede bulundu")


# --- Alıştırma 2: Dil algılayıcı ---
print("\n=== Alıştırma 2 ===")


class Dil(BaseModel):
    dil: Literal["türkçe", "ingilizce", "diğer"]


class Metin(TypedDict):
    metin: str
    dil: str
    sonuc: str


def dil_bul(state: Metin) -> dict:
    karar = model.with_structured_output(Dil, method="json_schema").invoke(
        f"Bu metin hangi dilde yazılmış?\n{state['metin']}"
    )
    return {"dil": karar.dil}


def cevir(state: Metin) -> dict:
    yanit = model.invoke(f"Türkçeye çevir, yalnızca çeviriyi yaz:\n{state['metin']}")
    return {"metin": yanit.text.strip()}


def ozetle(state: Metin) -> dict:
    yanit = model.invoke(f"Şu metni tek kısa cümleyle Türkçe özetle:\n{state['metin']}")
    return {"sonuc": yanit.text.strip()}


def desteklenmiyor(state: Metin) -> dict:
    return {"sonuc": "desteklenmeyen dil"}


def dil_yonu(state: Metin) -> Literal["ozetle", "cevir", "desteklenmiyor"]:
    return {"türkçe": "ozetle", "ingilizce": "cevir"}.get(state["dil"], "desteklenmiyor")


kurucu = StateGraph(Metin)
for dugum in [dil_bul, cevir, ozetle, desteklenmiyor]:
    kurucu.add_node(dugum)
kurucu.add_edge(START, "dil_bul")
kurucu.add_conditional_edges("dil_bul", dil_yonu)
kurucu.add_edge("cevir", "ozetle")
kurucu.add_edge("ozetle", END)
kurucu.add_edge("desteklenmiyor", END)
dil_grafi = kurucu.compile()

for metin in [
    "Yarın sabah saat dokuzda toplantı var; herkesin raporunu hazırlaması gerekiyor.",
    "The library will be closed on Monday due to maintenance work on the heating system.",
    "Demain, nous irons au marché pour acheter des légumes frais.",
]:
    s = dil_grafi.invoke({"metin": metin})
    print(f"[{s['dil']}] {s['sonuc']}")


# --- Alıştırma 3: Paralel değerlendirme ---
print("\n=== Alıştırma 3 ===")


def sozluk_birlestir(eski: dict, yeni: dict) -> dict:
    return {**eski, **yeni}


class Puan(BaseModel):
    puan: int = Field(ge=1, le=10)
    yorum: str = Field(description="En fazla 10 kelimelik yorum")


class Degerlendirme(TypedDict):
    aciklama: str
    sonuclar: Annotated[dict, sozluk_birlestir]
    rapor: str


def model_puani(olcut: str, aciklama: str) -> str:
    p = model.with_structured_output(Puan, method="json_schema").invoke(
        f"Şu ürün açıklamasını '{olcut}' açısından 1-10 arası puanla:\n{aciklama}"
    )
    return f"{p.puan}/10 ({p.yorum})"


def dilbilgisi(state: Degerlendirme) -> dict:
    return {"sonuclar": {"dilbilgisi": model_puani("dilbilgisi ve yazım", state["aciklama"])}}


def ton(state: Degerlendirme) -> dict:
    return {"sonuclar": {"ton": model_puani("samimi ve ikna edici ton", state["aciklama"])}}


def uzunluk(state: Degerlendirme) -> dict:
    n = len(state["aciklama"].split())
    return {"sonuclar": {"uzunluk": f"{n} kelime ({'uygun' if 15 <= n <= 60 else 'uygun değil'})"}}


def rapor(state: Degerlendirme) -> dict:
    satirlar = [f"  {olcut}: {deger}" for olcut, deger in sorted(state["sonuclar"].items())]
    return {"rapor": "\n".join(satirlar)}


kurucu = StateGraph(Degerlendirme)
for dugum in [dilbilgisi, ton, uzunluk, rapor]:
    kurucu.add_node(dugum)
for kol in ["dilbilgisi", "ton", "uzunluk"]:
    kurucu.add_edge(START, kol)
kurucu.add_edge(["dilbilgisi", "ton", "uzunluk"], "rapor")
kurucu.add_edge("rapor", END)
s = kurucu.compile().invoke({
    "aciklama": "El yapımı seramik kupalarımız, sabah kahvenizi bir ritüele dönüştürür. "
                "Her biri tek tek şekillendirilir, bu yüzden hiçbir kupa diğerinin aynısı değildir.",
    "sonuclar": {},
})
print(s["rapor"])


# --- Alıştırma 4: Command ile onay akışı ---
print("\n=== Alıştırma 4 ===")


class Izin(TypedDict):
    gun: int
    sonuc: str


def kontrol(state: Izin) -> Command[Literal["reddet", "onayla", "yoneticiye_gonder"]]:
    if state["gun"] <= 0:
        return Command(update={"sonuc": "geçersiz gün sayısı"}, goto="reddet")
    if state["gun"] <= 3:
        return Command(goto="onayla")
    return Command(goto="yoneticiye_gonder")


def reddet(state: Izin) -> dict:
    return {"sonuc": f"reddedildi: {state['sonuc']}"}


def onayla(state: Izin) -> dict:
    return {"sonuc": f"{state['gun']} gün otomatik onaylandı"}


def yoneticiye_gonder(state: Izin) -> dict:
    return {"sonuc": f"{state['gun']} günlük talep yönetici onayına gönderildi"}


kurucu = StateGraph(Izin)
for dugum in [kontrol, reddet, onayla, yoneticiye_gonder]:
    kurucu.add_node(dugum)
kurucu.add_edge(START, "kontrol")
for dugum in ["reddet", "onayla", "yoneticiye_gonder"]:
    kurucu.add_edge(dugum, END)
izin_grafi = kurucu.compile()
for gun in [0, 2, 7]:
    print(izin_grafi.invoke({"gun": gun, "sonuc": ""})["sonuc"])
print([s.strip() for s in izin_grafi.get_graph().draw_mermaid().splitlines() if "-.->" in s])
# kontrol: llm
