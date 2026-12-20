# Bölüm 13 — Alıştırma çözümleri
import operator
from typing import Annotated, Literal, TypedDict

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from pydantic import BaseModel, Field, ValidationError, field_validator

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


# --- Alıştırma 1: Puan tablosu ---
print("=== Alıştırma 1 ===")


class Yarisma(TypedDict):
    toplam_puan: Annotated[int, operator.add]
    cevaplar: Annotated[list[str], operator.add]


def soru1(state: Yarisma) -> dict:
    return {"toplam_puan": 10, "cevaplar": ["Ankara"]}


def soru2(state: Yarisma) -> dict:
    return {"toplam_puan": 0, "cevaplar": ["Mars"]}        # yanlış cevap


def soru3(state: Yarisma) -> dict:
    return {"toplam_puan": 20, "cevaplar": ["1923"]}


kurucu = StateGraph(Yarisma)
kurucu.add_sequence([soru1, soru2, soru3])
kurucu.add_edge(START, "soru1")
kurucu.add_edge("soru3", END)
print(kurucu.compile().invoke({"toplam_puan": 0, "cevaplar": []}))


# --- Alıştırma 2: Kayan pencere ---
print("\n=== Alıştırma 2 ===")


def son_uc(eski: list, yeni: list) -> list:
    return (eski + yeni)[-3:]


class Gunluk(TypedDict):
    olaylar: Annotated[list[str], son_uc]


def olay_uret(no: int):
    def dugum(state: Gunluk) -> dict:
        return {"olaylar": [f"olay {no}"]}
    return dugum


kurucu = StateGraph(Gunluk)
for no in range(1, 6):
    kurucu.add_node(f"adim{no}", olay_uret(no))
kurucu.add_edge(START, "adim1")
for no in range(1, 5):
    kurucu.add_edge(f"adim{no}", f"adim{no + 1}")
kurucu.add_edge("adim5", END)
print(kurucu.compile().invoke({"olaylar": []}))


# --- Alıştırma 3: Konuya göre uzman ---
print("\n=== Alıştırma 3 ===")


class Durum(MessagesState):
    konu: str


class Siniflandirma(BaseModel):
    konu: Literal["teknoloji", "sağlık", "genel"]


UZMANLAR = {
    "teknoloji": "Sen deneyimli bir yazılım mühendisisin.",
    "sağlık": "Sen dikkatli bir sağlık danışmanısın; gerektiğinde doktora yönlendirirsin.",
    "genel": "Sen genel kültürü geniş, yardımsever bir asistansın.",
}


def siniflandir(state: Durum) -> dict:
    sinif = model.with_structured_output(Siniflandirma, method="json_schema")
    sonuc = sinif.invoke(f"Bu mesajın konusunu sınıflandır: {state['messages'][-1].text}")
    return {"konu": sonuc.konu}


def yanitla(state: Durum) -> dict:
    sistem = SystemMessage(UZMANLAR[state["konu"]] + " Yanıtın tek cümle olsun.")
    return {"messages": [model.invoke([sistem] + state["messages"])]}


kurucu = StateGraph(Durum)
kurucu.add_sequence([siniflandir, yanitla])
kurucu.add_edge(START, "siniflandir")
kurucu.add_edge("yanitla", END)
uzman_grafi = kurucu.compile()

for soru in ["Python'da liste ile demet farkı nedir?", "Günde kaç saat uyumalıyım?", "Eyfel Kulesi hangi şehirde?"]:
    sonuc = uzman_grafi.invoke({"messages": [HumanMessage(soru)]})
    print(f"[{sonuc['konu']}] {soru}\n  -> {sonuc['messages'][-1].text}")


# --- Alıştırma 4: Doğrulanan kayıt formu ---
print("\n=== Alıştırma 4 ===")


class Kayit(BaseModel):
    ad: str = Field(min_length=1)
    yas: int = Field(ge=18)
    eposta: str
    mesaj: str = ""

    @field_validator("eposta")
    @classmethod
    def eposta_denetle(cls, deger: str) -> str:
        if "@" not in deger:
            raise ValueError("geçerli bir e-posta adresi değil")
        return deger


def hos_geldin(state: Kayit) -> dict:
    return {"mesaj": f"Hoş geldin {state.ad}! Onay bağlantısı {state.eposta} adresine gönderildi."}


kurucu = StateGraph(Kayit)
kurucu.add_node("hos_geldin", hos_geldin)
kurucu.add_edge(START, "hos_geldin")
kurucu.add_edge("hos_geldin", END)
kayit_grafi = kurucu.compile()

girdiler = [
    {"ad": "Mert", "yas": 27, "eposta": "mert@ornek.com"},
    {"ad": "Ece", "yas": 16, "eposta": "ece@ornek.com"},
    {"ad": "Ali", "yas": 30, "eposta": "ali-ornek.com"},
]
for girdi in girdiler:
    try:
        print(kayit_grafi.invoke(girdi)["mesaj"])
    except ValidationError as hata:
        ilk = hata.errors()[0]
        print(f"Reddedildi ({girdi['ad']}): {ilk['loc'][0]} -> {ilk['msg']}")
# kontrol: llm
