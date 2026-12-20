"""Testlerde gerçek model yerine kullanacağımız sahte modeller."""
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, BaseMessage


class SahteModel(GenericFakeChatModel):
    """Önceden yazılmış cevapları sırayla veren ve kendisine gelen istemleri kaydeden model."""

    gelen_istemler: list[str] = []

    def _generate(self, messages: list[BaseMessage], *args, **kwargs):
        self.gelen_istemler.append(messages[-1].text)
        return super()._generate(messages, *args, **kwargs)

    def bind_tools(self, tools, **kwargs):
        # Araçları gerçekten kullanmıyoruz; araç çağrılarını cevaplara biz yazıyoruz.
        return self


def sahte_model(*cevaplar: str | AIMessage) -> SahteModel:
    mesajlar = [c if isinstance(c, AIMessage) else AIMessage(c) for c in cevaplar]
    return SahteModel(messages=iter(mesajlar))
# kontrol: atla
