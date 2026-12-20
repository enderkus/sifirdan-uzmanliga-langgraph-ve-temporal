from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, ToolMessage

from araclar import doviz_cevir, hesapla

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)
araclar = {a.name: a for a in [doviz_cevir, hesapla]}
araclarla_model = model.bind_tools(list(araclar.values()))

mesajlar = [HumanMessage("350 doları avroya çevir, sonra çıkan tutarın %18'ini hesapla.")]

for tur in range(1, 6):                          # güvenlik için en fazla 5 tur
    yanit = araclarla_model.invoke(mesajlar)
    mesajlar.append(yanit)
    if not yanit.tool_calls:                     # araç istemediyse: son cevap
        print(f"Tur {tur}: model cevap verdi.")
        break
    for cagri in yanit.tool_calls:               # her araç isteğini çalıştır
        sonuc = araclar[cagri["name"]].invoke(cagri["args"])
        print(f"Tur {tur}: {cagri['name']}({cagri['args']}) -> {sonuc}")
        mesajlar.append(ToolMessage(content=str(sonuc), tool_call_id=cagri["id"]))

print(f"\nCevap: {mesajlar[-1].text}")
print(f"\nMesaj dizisi: {[type(m).__name__ for m in mesajlar]}")
# kontrol: llm
