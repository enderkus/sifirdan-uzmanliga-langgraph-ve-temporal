from typing import Literal

from langchain_anthropic import ChatAnthropic
from pydantic import BaseModel, Field


class EpostaAnalizi(BaseModel):
    """Bir müşteri e-postasının yapılandırılmış özeti."""

    konu: str = Field(description="E-postanın konusu, en fazla 6 kelime")
    kategori: Literal["fatura", "teknik", "iade", "diğer"] = Field(
        description="iade: ürün iadesi ya da değişim talepleri; teknik: kurulum ve kullanım sorunları"
    )
    aciliyet: int = Field(ge=1, le=5, description="1 (düşük) ile 5 (çok acil) arası")
    musteri_adi: str | None = Field(description="Metinde geçiyorsa müşterinin adı")


model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)
analizci = model.with_structured_output(EpostaAnalizi, method="json_schema")

eposta = """Merhaba, ben Kemal Arslan. Dün aldığım kulaklığın sol tarafı hiç ses
vermiyor. Yarın yurt dışına çıkacağım ve kulaklığa çok ihtiyacım var. Bugün içinde
değişim ya da iade yapabilir misiniz? Acil dönüş bekliyorum."""

analiz = analizci.invoke(f"Şu e-postayı analiz et:\n\n{eposta}")

print(type(analiz).__name__)
print(f"Konu     : {analiz.konu}")
print(f"Kategori : {analiz.kategori}")
print(f"Aciliyet : {analiz.aciliyet}/5")
print(f"Müşteri  : {analiz.musteri_adi}")
# kontrol: llm
