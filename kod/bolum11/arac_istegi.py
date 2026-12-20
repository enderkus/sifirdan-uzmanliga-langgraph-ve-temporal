from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool


@tool
def hava_durumu(sehir: str) -> str:
    """Verilen şehrin anlık hava durumunu döndürür."""
    return f"{sehir}: 18°C, parçalı bulutlu"


model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)
araclarla_model = model.bind_tools([hava_durumu])

yanit = araclarla_model.invoke("Bugün İzmir'de şemsiye almalı mıyım?")

print(f"Metin: {yanit.text!r}")
print(f"Araç çağrıları: {len(yanit.tool_calls)}")
for cagri in yanit.tool_calls:
    print(f"  ad        : {cagri['name']}")
    print(f"  argümanlar: {cagri['args']}")
    print(f"  kimlik    : {'(var)' if cagri['id'] else '(yok)'}")
# kontrol: llm
