import operator
from typing import Annotated, Literal, TypedDict

from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command
from pydantic import BaseModel, Field

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


# --- Uzmanların araçları ---
@tool
def hava_tahmini(sehir: str) -> str:
    """Bir şehrin önümüzdeki hafta sonu için hava tahminini döndürür."""
    return "Cumartesi 22°C güneşli, pazar 19°C hafif yağmurlu"


@tool
def otel_fiyati(sehir: str) -> str:
    """Bir şehirdeki ortalama bir otelin gecelik fiyatını (TL) döndürür."""
    return "gecelik ortalama 3.200 TL"


# --- Uzman ajanlar: her biri kendi araçlarıyla, kendi görevine odaklı ---
KURAL = " Yalnızca sana verilen görevi yap; araç sonucuna dayan. Tek cümle yaz, biçimlendirme kullanma."
hava_uzmani = create_agent(model, [hava_tahmini], system_prompt="Hava durumu uzmanısın." + KURAL)
butce_uzmani = create_agent(model, [otel_fiyati], system_prompt="Konaklama bütçesi uzmanısın." + KURAL)
UZMANLAR = {"hava_uzmani": hava_uzmani, "butce_uzmani": butce_uzmani}


class Durum(TypedDict):
    istek: str
    gorev: str                                      # yöneticinin sıradaki uzmana verdiği görev
    raporlar: Annotated[list[str], operator.add]
    cevap: str


class Karar(BaseModel):
    sonraki: Literal["hava_uzmani", "butce_uzmani", "bitir"]
    gorev: str = Field(description="Seçilen uzmana verilecek tek cümlelik görev; bitir ise boş")


def yonetici(state: Durum) -> Command[Literal["hava_uzmani", "butce_uzmani", "sonuc_yaz"]]:
    raporlar = "\n".join(state["raporlar"]) or "(henüz rapor yok)"
    karar = model.with_structured_output(Karar, method="json_schema").invoke(
        "Sen bir seyahat ekibinin yöneticisisin. Ekibin:\n"
        "- hava_uzmani: hava tahmini verir\n"
        "- butce_uzmani: konaklama fiyatlarını verir\n"
        f"Kullanıcının isteği: {state['istek']}\n"
        f"Şu ana kadar gelen raporlar:\n{raporlar}\n"
        "İsteğin henüz karşılanmamış bir kısmı varsa onu ilgili uzmana görev olarak ver; "
        "zaten rapor vermiş bir uzmanı aynı konu için tekrar çağırma. "
        "İsteğin bütün kısımları karşılandıysa 'bitir' de."
    )
    print(f"[yönetici] {karar.sonraki}: {karar.gorev}")
    if karar.sonraki == "bitir" or len(state["raporlar"]) >= 4:   # güvenlik sınırı
        return Command(goto="sonuc_yaz")
    return Command(update={"gorev": karar.gorev}, goto=karar.sonraki)


def uzman_dugumu(ad: str):
    def dugum(state: Durum) -> Command[Literal["yonetici"]]:
        sonuc = UZMANLAR[ad].invoke({"messages": [("user", state["gorev"])]})
        rapor = sonuc["messages"][-1].text.strip()
        print(f"[{ad}] {rapor}")
        return Command(update={"raporlar": [f"{ad}: {rapor}"]}, goto="yonetici")
    return dugum


def sonuc_yaz(state: Durum) -> dict:
    yanit = model.invoke(
        f"Kullanıcının isteği: {state['istek']}\nUzman raporları:\n" + "\n".join(state["raporlar"])
        + "\nBu raporlara dayanarak kullanıcıya iki cümlelik bir öneri yaz."
    )
    return {"cevap": yanit.text.strip()}


kurucu = StateGraph(Durum)
kurucu.add_node("yonetici", yonetici)
kurucu.add_node("hava_uzmani", uzman_dugumu("hava_uzmani"))
kurucu.add_node("butce_uzmani", uzman_dugumu("butce_uzmani"))
kurucu.add_node("sonuc_yaz", sonuc_yaz)
kurucu.add_edge(START, "yonetici")
kurucu.add_edge("sonuc_yaz", END)
graf = kurucu.compile()

sonuc = graf.invoke(
    {"istek": "Bu hafta sonu iki gece Çanakkale'ye gitmek istiyorum. Hava nasıl, konaklama kaç para tutar?",
     "raporlar": []},
    {"recursion_limit": 15},
)
print(f"\nCevap: {sonuc['cevap']}")
# kontrol: llm
