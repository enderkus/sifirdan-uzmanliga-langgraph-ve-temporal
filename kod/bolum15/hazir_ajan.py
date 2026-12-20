from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic

from araclar import doviz_cevir, hava_durumu, hesapla

ajan = create_agent(
    model=ChatAnthropic(model="claude-opus-5-5", max_tokens=16000),
    tools=[hava_durumu, doviz_cevir, hesapla],
    system_prompt="Sen bir seyahat asistanısın. Kısa ve net yanıt ver.",
)

sonuc = ajan.invoke({"messages": [("user", "İstanbul'da hava nasıl? 75 sterlin kaç dolar eder?")]})

print(sonuc["messages"][-1].text)
print()
print(f"Mesajlar: {[m.type for m in sonuc['messages']]}")
print(f"Düğümler: {[d for d in ajan.get_graph().nodes if not d.startswith('__')]}")
# kontrol: llm
