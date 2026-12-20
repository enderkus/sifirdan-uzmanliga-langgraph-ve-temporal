from langchain_anthropic import ChatAnthropic

# Güvenlik sınıflandırıcıları bir isteği reddederse, Claude API isteği
# otomatik olarak uygun bir yedek modelle yeniden yanıtlar.
model = ChatAnthropic(
    model="claude-opus-5-5",
    max_tokens=16000,
    betas=["server-side-fallback-2026-07-01"],
    model_kwargs={"fallbacks": "default"},
)

yanit = model.invoke("Fotosentezi tek cümleyle açıkla.")
print(yanit.text)
print(f"Durma sebebi: {yanit.response_metadata['stop_reason']}")
# kontrol: llm
