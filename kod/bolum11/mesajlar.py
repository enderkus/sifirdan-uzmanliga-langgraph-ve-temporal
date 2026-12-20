from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)

sistem = SystemMessage(
    "Sen bir Türk mutfağı uzmanısın. Yanıtların en fazla iki cümle olsun."
)

# 1) Tek bir soru
sohbet = [sistem, HumanMessage("Benim adım Elif. Menemen için ne gerekir?")]
yanit1 = model.invoke(sohbet)
print(f"Asistan: {yanit1.text}\n")

# 2) Modelin yanıtını sohbete ekleyip devam ediyoruz
sohbet.append(yanit1)
sohbet.append(HumanMessage("Peki soğan koymalı mıyım? Ayrıca adımı hatırlıyor musun?"))
yanit2 = model.invoke(sohbet)
print(f"Asistan: {yanit2.text}\n")

# 3) Geçmişi göndermezsek model hiçbir şey hatırlamaz
yanit3 = model.invoke([sistem, HumanMessage("Adımı hatırlıyor musun?")])
print(f"Asistan (geçmişsiz): {yanit3.text}\n")

print(f"Sohbette {len(sohbet)} mesaj var: {[type(m).__name__ for m in sohbet]}")
# kontrol: llm
