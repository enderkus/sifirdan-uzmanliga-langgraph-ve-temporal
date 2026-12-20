from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command


@tool
def dosya_sil(yol: str) -> str:
    """Verilen yoldaki dosyayı siler."""
    return f"{yol} silindi"


ajan = create_agent(
    model=ChatAnthropic(model="claude-opus-5-5", max_tokens=16000),
    tools=[dosya_sil],
    middleware=[HumanInTheLoopMiddleware(interrupt_on={"dosya_sil": True})],
    checkpointer=InMemorySaver(),
)
yapilandirma = {"configurable": {"thread_id": "temizlik"}}

sonuc = ajan.invoke({"messages": [("user", "raporlar/eski_taslak.docx dosyasını sil.")]}, yapilandirma)
istek = sonuc["__interrupt__"][0].value["action_requests"][0]
print(f"Onay isteniyor: {istek['name']}({istek['args']})")

# İnsan, isteği düzenleyerek onaylıyor: yanlış dosya yerine yedeğini sildirsin
karar = {"decisions": [{"type": "edit",
                        "edited_action": {"name": "dosya_sil", "args": {"yol": "raporlar/eski_taslak.bak"}}}]}
sonuc = ajan.invoke(Command(resume=karar), yapilandirma)
arac_sonucu = [m for m in sonuc["messages"] if m.type == "tool"][-1]
print(f"Araç sonucu: {arac_sonucu.content}")
# kontrol: llm
