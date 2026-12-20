"""Üretimde model nesnesini tek bir yerde, bilinçli ayarlarla oluşturmak."""
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage


class ModelReddetti(Exception):
    """Model isteği yanıtlamayı reddetti (stop_reason = refusal)."""


def uretim_modeli(**ek) -> ChatAnthropic:
    return ChatAnthropic(
        model="claude-opus-5-5",
        max_tokens=16000,
        timeout=120,                                       # tek bir isteğin en uzun süresi (saniye)
        max_retries=0,                                     # yeniden denemeyi Temporal yapar (23. bölüm)
        betas=["server-side-fallback-2026-07-01"],         # reddetmede sunucu tarafı yedek model (11.12)
        model_kwargs={"fallbacks": "default"},
        **ek,
    )


def yaniti_denetle(yanit: AIMessage) -> AIMessage:
    durma = yanit.response_metadata.get("stop_reason")
    if durma == "refusal":
        raise ModelReddetti("Model isteği reddetti")
    if durma == "max_tokens":
        raise ValueError("Yanıt max_tokens sınırında kesildi")
    return yanit


if __name__ == "__main__":
    yanit = yaniti_denetle(uretim_modeli().invoke("Müşteriye iade süresinin 14 gün olduğunu kibar bir cümleyle hatırlat."))
    print(yanit.text)
    print("Durma sebebi:", yanit.response_metadata["stop_reason"])
# kontrol: llm
