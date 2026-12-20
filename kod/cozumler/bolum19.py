# Bölüm 19 — Alıştırma çözümleri
import operator
import re
from typing import Annotated, Literal, TypedDict

from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.func import entrypoint, task
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send
from pydantic import BaseModel, Field

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


# --- Alıştırma 1: Yeniden kullanılabilir doğrulama alt grafı ---
print("=== Alıştırma 1 ===")


class Dogrulama(TypedDict, total=False):
    deger: str
    tur: str
    gecerli: bool
    mesaj: str


def dogrula(state: Dogrulama) -> Dogrulama:
    desenler = {"eposta": r"[^@\s]+@[^@\s]+\.[a-z]{2,}", "telefon": r"0?5\d{9}"}
    gecerli = re.fullmatch(desenler[state["tur"]], state["deger"].replace(" ", "")) is not None
    return {"gecerli": gecerli, "mesaj": f"{state['tur']} {'geçerli' if gecerli else 'geçersiz'}"}


alt = StateGraph(Dogrulama)
alt.add_node("dogrula", dogrula)
alt.add_edge(START, "dogrula")
alt.add_edge("dogrula", END)
dogrulayici = alt.compile()


class Uye(TypedDict, total=False):
    eposta: str
    telefon: str
    sonuc: str


def kayit_kontrol(state: Uye) -> Uye:
    e = dogrulayici.invoke({"deger": state["eposta"], "tur": "eposta"})
    t = dogrulayici.invoke({"deger": state["telefon"], "tur": "telefon"})
    durum = "kayıt geçerli" if e["gecerli"] and t["gecerli"] else "kayıt geçersiz"
    return {"sonuc": f"{durum} ({e['mesaj']}, {t['mesaj']})"}


ana = StateGraph(Uye)
ana.add_node("kayit_kontrol", kayit_kontrol)
ana.add_edge(START, "kayit_kontrol")
ana.add_edge("kayit_kontrol", END)
uye_grafi = ana.compile()
print(uye_grafi.invoke({"eposta": "selin@ornek.com", "telefon": "0532 123 45 67"})["sonuc"])
print(uye_grafi.invoke({"eposta": "selin(at)ornek", "telefon": "0532 123 45 67"})["sonuc"])


# --- Alıştırma 2: Paralel çeviri ---
print("\n=== Alıştırma 2 ===")


def sozluk_birlestir(eski: dict, yeni: dict) -> dict:
    return {**eski, **yeni}


class Ceviri(TypedDict):
    metin: str
    ceviriler: Annotated[dict, sozluk_birlestir]


class TekCeviri(TypedDict):
    dil: str
    metin: str


def dagit(state: Ceviri) -> list[Send]:
    diller = ["İngilizce", "Almanca", "Fransızca", "İspanyolca", "Japonca"]
    return [Send("cevir", {"dil": d, "metin": state["metin"]}) for d in diller]


def cevir(state: TekCeviri) -> dict:
    yanit = model.invoke(f"Şu cümleyi {state['dil']} diline çevir, yalnızca çeviriyi yaz:\n{state['metin']}")
    return {"ceviriler": {state["dil"]: yanit.text.strip()}}


kurucu = StateGraph(Ceviri)
kurucu.add_node("cevir", cevir)
kurucu.add_conditional_edges(START, dagit, ["cevir"])
kurucu.add_edge("cevir", END)
sonuc = kurucu.compile().invoke({"metin": "Bilgi paylaştıkça çoğalır.", "ceviriler": {}})
for dil in sorted(sonuc["ceviriler"]):
    print(f"  {dil}: {sonuc['ceviriler'][dil]}")


# --- Alıştırma 3: Üç uzmanlı yönetici ---
print("\n=== Alıştırma 3 ===")


@tool
def hava_tahmini(sehir: str) -> str:
    """Bir şehrin hafta sonu hava tahminini döndürür."""
    return "cumartesi 20°C güneşli"


@tool
def otel_fiyati(sehir: str) -> str:
    """Bir şehirdeki ortalama otelin gecelik fiyatını döndürür."""
    return "gecelik 2.800 TL"


@tool
def etkinlik_ara(sehir: str) -> str:
    """Bir şehirde hafta sonu yapılacak etkinlikleri döndürür."""
    return "cumartesi akşamı açık hava konseri"


KURAL = " Yalnızca verilen görevi yap; araç sonucuna dayan. Tek cümle yaz, biçimlendirme kullanma."
UZMANLAR = {
    "hava_uzmani": create_agent(model, [hava_tahmini], system_prompt="Hava uzmanısın." + KURAL),
    "butce_uzmani": create_agent(model, [otel_fiyati], system_prompt="Konaklama bütçesi uzmanısın." + KURAL),
    "etkinlik_uzmani": create_agent(model, [etkinlik_ara], system_prompt="Etkinlik uzmanısın." + KURAL),
}


class Ekip(TypedDict):
    istek: str
    gorev: str
    raporlar: Annotated[list[str], operator.add]
    cagrilanlar: Annotated[list[str], operator.add]


class Karar(BaseModel):
    sonraki: Literal["hava_uzmani", "butce_uzmani", "etkinlik_uzmani", "bitir"]
    gorev: str = Field(description="Seçilen uzmana tek cümlelik görev; bitir ise boş")


def yonetici(state: Ekip) -> Command:
    karar = model.with_structured_output(Karar, method="json_schema").invoke(
        "Seyahat ekibi yöneticisisin. Ekip: hava_uzmani (hava), butce_uzmani (konaklama fiyatı), "
        f"etkinlik_uzmani (etkinlikler).\nİstek: {state['istek']}\nRaporlar: {state['raporlar']}\n"
        "Yalnızca istekte sorulan konular için uzman çağır; rapor vermiş uzmanı tekrar çağırma. "
        "Sorulan her konu karşılandıysa 'bitir' de."
    )
    if karar.sonraki == "bitir" or karar.sonraki in state["cagrilanlar"] or len(state["raporlar"]) >= 4:
        return Command(goto=END)
    return Command(update={"gorev": karar.gorev}, goto=karar.sonraki)


def uzman(ad: str):
    def dugum(state: Ekip) -> Command:
        rapor = UZMANLAR[ad].invoke({"messages": [("user", state["gorev"])]})["messages"][-1].text
        return Command(update={"raporlar": [f"{ad}: {rapor.strip()}"], "cagrilanlar": [ad]}, goto="yonetici")
    return dugum


kurucu = StateGraph(Ekip)
# Dönüş tipi düz "Command" olduğunda olası hedefleri destinations= ile bildiriyoruz (çizim için)
kurucu.add_node("yonetici", yonetici, destinations=(*UZMANLAR, END))
for ad in UZMANLAR:
    kurucu.add_node(ad, uzman(ad), destinations=("yonetici",))
kurucu.add_edge(START, "yonetici")
ekip = kurucu.compile()

for istek in ["Bodrum'da hafta sonu hava nasıl, ne etkinlik var?",
              "Bodrum'da hafta sonu hava, otel fiyatları ve etkinlikler neler?"]:
    s = ekip.invoke({"istek": istek, "raporlar": [], "cagrilanlar": []}, {"recursion_limit": 15})
    print(f"{istek}\n  çağrılan uzmanlar: {s['cagrilanlar']}")


# --- Alıştırma 4: Functional API ile değerlendirici döngü ---
print("\n=== Alıştırma 4 ===")


@task
def slogan_yaz(urun: str, geri_bildirim: str) -> str:
    istem = f"'{urun}' için 'kahve' kelimesini içeren, ünlemle biten 20-22 karakterlik bir slogan yaz. Yalnızca sloganı yaz."
    if geri_bildirim:
        istem += f" Önceki denemedeki sorunlar: {geri_bildirim}"
    return model.invoke(istem).text.strip().strip('"')


@task
def denetle(slogan: str) -> str:
    sorunlar = []
    if not 20 <= len(slogan) <= 22:
        sorunlar.append(f"{len(slogan)} karakter")
    if "kahve" not in slogan.lower():
        sorunlar.append("'kahve' yok")
    if not slogan.endswith("!"):
        sorunlar.append("ünlem yok")
    return "; ".join(sorunlar)


@entrypoint()
def slogan_akisi(urun: str) -> dict:
    geri_bildirim = ""
    for deneme in range(1, 4):
        slogan = slogan_yaz(urun, geri_bildirim).result()
        geri_bildirim = denetle(slogan).result()
        print(f"  {deneme}. {slogan!r} -> {geri_bildirim or 'geçti'}")
        if not geri_bildirim:
            break
    return {"slogan": slogan, "kabul": not geri_bildirim}


print(slogan_akisi.invoke("mahalle kahvecisi"))
# Karşılaştırma: Döngü burada sıradan bir for ile ifade edildi; graf sürümündeki koşullu kenar
# ve deneme sayacı alanı gerekmedi. Akış basit olduğu için fonksiyonel sürüm daha kısa ve okunaklı.
# kontrol: llm
