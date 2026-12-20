# Bölüm 15 — Alıştırma çözümleri
from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import BaseModel

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


# --- Alıştırma 1: Kütüphane asistanı ---
print("=== Alıştırma 1 ===")
KITAPLAR = {
    1: {"baslik": "Kürk Mantolu Madonna", "yazar": "Sabahattin Ali", "durum": "ödünçte"},
    2: {"baslik": "İçimizdeki Şeytan", "yazar": "Sabahattin Ali", "durum": "rafta"},
    3: {"baslik": "Tutunamayanlar", "yazar": "Oğuz Atay", "durum": "rafta"},
}


def kucult(metin: str) -> str:
    return metin.replace("İ", "i").replace("I", "ı").lower()


@tool
def kitap_ara(sorgu: str) -> str:
    """Kitapları başlığa ya da yazar adına göre arar; kitap numaralarını döndürür."""
    bulunan = [f"{no}: {k['baslik']} ({k['yazar']})" for no, k in KITAPLAR.items()
               if kucult(sorgu) in kucult(k["baslik"] + " " + k["yazar"])]
    return "\n".join(bulunan) or "Sonuç bulunamadı."


@tool
def kitap_durumu(kitap_no: int) -> str:
    """Kitabın rafta mı yoksa ödünçte mi olduğunu söyler."""
    return KITAPLAR[kitap_no]["durum"]


@tool
def odunc_al(kitap_no: int, uye_adi: str) -> str:
    """Raftaki bir kitabı verilen üyeye ödünç verir."""
    kitap = KITAPLAR[kitap_no]
    if kitap["durum"] != "rafta":
        raise ValueError(f"{kitap['baslik']} şu anda ödünçte; önce durumunu kontrol edin.")
    kitap["durum"] = f"ödünçte ({uye_adi})"
    return f"{kitap['baslik']} {uye_adi} adına ödünç verildi."


KUTUPHANE = [kitap_ara, kitap_durumu, odunc_al]
kutuphane_modeli = model.bind_tools(KUTUPHANE)


def model_dugumu(state: MessagesState) -> dict:
    return {"messages": [kutuphane_modeli.invoke(state["messages"])]}


kurucu = StateGraph(MessagesState)
kurucu.add_node("model", model_dugumu)
kurucu.add_node("tools", ToolNode(KUTUPHANE, handle_tool_errors=True))
kurucu.add_edge(START, "model")
kurucu.add_conditional_edges("model", tools_condition)
kurucu.add_edge("tools", "model")
kutuphane = kurucu.compile()

sonuc = kutuphane.invoke(
    {"messages": [HumanMessage("Sabahattin Ali'nin bir kitabını ödünç almak istiyorum, adım Deniz.")]},
    {"recursion_limit": 20},
)
for m in sonuc["messages"]:
    if m.type == "ai" and m.tool_calls:
        print("  araç:", ", ".join(f"{c['name']}({c['args']})" for c in m.tool_calls))
print("Cevap:", sonuc["messages"][-1].text)


# --- Alıştırma 2: Elle döngüye sınır ---
print("\n=== Alıştırma 2 ===")


def ajan_calistir(soru: str, araclar: list, en_fazla_tur: int = 5) -> str:
    sozluk = {a.name: a for a in araclar}
    bagli = model.bind_tools(araclar)
    mesajlar = [HumanMessage(soru)]
    for _ in range(en_fazla_tur):
        yanit = bagli.invoke(mesajlar)
        mesajlar.append(yanit)
        if not yanit.tool_calls:
            return yanit.text
        for cagri in yanit.tool_calls:
            arac = sozluk.get(cagri["name"])
            icerik = str(arac.invoke(cagri["args"])) if arac else "Böyle bir araç yok."
            mesajlar.append(ToolMessage(content=icerik, tool_call_id=cagri["id"]))
    raise RuntimeError(f"{en_fazla_tur} turda cevap üretilemedi")


print(ajan_calistir("Oğuz Atay'ın kütüphanede hangi kitabı var?", [kitap_ara]))
try:
    ajan_calistir("Oğuz Atay'ın kitabı rafta mı?", [kitap_ara, kitap_durumu], en_fazla_tur=1)
except RuntimeError as hata:
    print(f"Beklenen hata: {hata}")


# --- Alıştırma 3: Yapılandırılmış son cevap ---
print("\n=== Alıştırma 3 ===")


@tool
def hava_durumu(sehir: str) -> str:
    """Verilen şehrin anlık hava durumunu döndürür."""
    return "8°C, karlı"


class SeyahatOzeti(BaseModel):
    sehir: str
    sicaklik: str
    tavsiye: str


ajan = create_agent(model=model, tools=[hava_durumu])
sonuc = ajan.invoke(
    {"messages": [("user", "Erzurum'a gidiyorum, hava nasıl, ne giymeliyim?")]},
    {"recursion_limit": 10},
)
# İkinci aşama: konuşmanın tamamını yapılandırılmış bir özete dönüştür
ozetleyici = model.with_structured_output(SeyahatOzeti, method="json_schema")
ozet = ozetleyici.invoke(sonuc["messages"] + [("user", "Bu konuşmayı özetle.")])
print(type(ozet).__name__, "|", ozet.sehir, "|", ozet.sicaklik, "|", ozet.tavsiye)


# --- Alıştırma 4: Araç açıklamasının gücü ---
print("\n=== Alıştırma 4 ===")


def _kdv(tutar: float) -> float:
    return round(tutar * 1.20, 2)


belirsiz = tool("islem", description="Bir işlem yapar.")(_kdv)
acik = tool("kdv_ekle", description="KDV hariç bir tutara %20 KDV ekleyip KDV dahil tutarı döndürür.")(_kdv)

for arac in [belirsiz, acik]:
    yanit = model.bind_tools([arac]).invoke("1500 TL'lik faturanın KDV dahil tutarı nedir?")
    print(f"{arac.name}: araç kullanıldı mı? {bool(yanit.tool_calls)} {yanit.tool_calls[:1]}")
# Gözlem: Sonuç modele göre değişir. Tek araç varken model, açıklaması belirsiz bir aracı bile
# "deneyebilir"; bu, aracın doğru kullanıldığı anlamına gelmez, model yalnızca tahmin yürütmüştür.
# Birden fazla araç arasında seçim yapması gerektiğinde ya da araç beklenmedik bir şey yaptığında
# belirsiz açıklama yanlış kararlara yol açar. Açıklama, modelin aracı ne zaman ve nasıl
# kullanacağını anlamasının tek yoludur.
# kontrol: llm
