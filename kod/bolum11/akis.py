from langchain_anthropic import ChatAnthropic

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)

parca_sayisi = 0
for parca in model.stream("Sonbaharı anlatan üç dizelik kısa bir şiir yaz."):
    print(parca.text, end="", flush=True)
    parca_sayisi += 1
print()
print(f"({parca_sayisi} parça hâlinde geldi)")
# kontrol: llm
