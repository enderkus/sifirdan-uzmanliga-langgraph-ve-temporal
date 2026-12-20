from langchain_anthropic import ChatAnthropic

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)

yanit = model.invoke("Python'u bir cümleyle, bir çocuğa anlatır gibi tanıt.")

print(yanit.text)
print("---")
print(f"Yanıtın tipi: {type(yanit).__name__}")
print(f"Kullanılan token: {yanit.usage_metadata['input_tokens']} girdi, "
      f"{yanit.usage_metadata['output_tokens']} çıktı")
print(f"Durma sebebi: {yanit.response_metadata['stop_reason']}")
# kontrol: llm
