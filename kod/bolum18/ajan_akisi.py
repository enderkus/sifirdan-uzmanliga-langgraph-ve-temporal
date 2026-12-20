from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool


@tool
def nufus_getir(sehir: str) -> str:
    """Verilen şehrin yaklaşık nüfusunu döndürür."""
    anahtar = sehir.replace("İ", "i").replace("I", "ı").lower()     # Türkçe küçük harf (15. bölüm)
    return {"izmir": "4,5 milyon", "bursa": "3,2 milyon"}.get(anahtar, "bilinmiyor")


ajan = create_agent(
    model=ChatAnthropic(model="claude-opus-5-5", max_tokens=16000),
    tools=[nufus_getir],
    system_prompt="Kısa yanıt ver.",
)

soru = {"messages": [("user", "İzmir ve Bursa'nın nüfuslarını karşılaştır.")]}
for parca in ajan.stream(soru, stream_mode=["updates", "messages"], version="v2"):
    if parca["type"] == "updates":
        for dugum, guncelleme in parca["data"].items():
            for mesaj in guncelleme["messages"]:
                if mesaj.type == "ai" and mesaj.tool_calls:
                    print(f"\n[araç isteği] {[c['args']['sehir'] for c in mesaj.tool_calls]}")
                elif mesaj.type == "tool":
                    print(f"[araç sonucu] {mesaj.content}")
    elif parca["type"] == "messages":
        mesaj_parcasi, bilgi = parca["data"]
        if bilgi["langgraph_node"] == "model" and mesaj_parcasi.text:
            print(mesaj_parcasi.text, end="", flush=True)
print()
# kontrol: llm
