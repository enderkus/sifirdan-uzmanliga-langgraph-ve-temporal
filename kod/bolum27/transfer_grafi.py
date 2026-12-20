"""İnsan onaylı para transferi ajanı (LangGraph). Onay adımı interrupt kullanıyor."""
from datetime import timedelta
from typing import Literal, TypedDict

from langchain_anthropic import ChatAnthropic
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import BaseModel, Field


class Durum(TypedDict, total=False):
    talep: str
    alici: str
    tutar: float
    karar: str
    sonuc: str


class TransferBilgisi(BaseModel):
    alici: str = Field(description="Paranın gönderileceği kişinin adı")
    tutar: float = Field(description="TL cinsinden tutar")


async def talebi_coz(state: Durum) -> Durum:                     # activity: LLM çağrısı
    model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000, max_retries=0)
    bilgi = await model.with_structured_output(TransferBilgisi, method="json_schema").ainvoke(state["talep"])
    return {"alici": bilgi.alici, "tutar": bilgi.tutar}


def onay_iste(state: Durum) -> Durum:                              # workflow'da: insan onayı
    karar = interrupt(f"{state['alici']} adlı kişiye {state['tutar']:.0f} TL gönderilsin mi? (evet/hayır)")
    return {"karar": karar}


def yonlendir(state: Durum) -> Literal["transfer_yap", "reddet"]:
    return "transfer_yap" if state["karar"].strip().lower() == "evet" else "reddet"


async def transfer_yap(state: Durum) -> Durum:                     # activity: bankaya istek
    return {"sonuc": f"{state['tutar']:.0f} TL {state['alici']} hesabına gönderildi"}


def reddet(state: Durum) -> Durum:
    return {"sonuc": f"Transfer yapılmadı (karar: {state['karar']})"}


AKTIVITE = {"execute_in": "activity", "start_to_close_timeout": timedelta(minutes=1)}
kurucu = StateGraph(Durum)
kurucu.add_node("talebi_coz", talebi_coz, metadata=AKTIVITE)
kurucu.add_node("onay_iste", onay_iste, metadata={"execute_in": "workflow"})
kurucu.add_node("transfer_yap", transfer_yap, metadata=AKTIVITE)
kurucu.add_node("reddet", reddet, metadata={"execute_in": "workflow"})
kurucu.add_edge(START, "talebi_coz")
kurucu.add_edge("talebi_coz", "onay_iste")
kurucu.add_conditional_edges("onay_iste", yonlendir)
kurucu.add_edge("transfer_yap", END)
kurucu.add_edge("reddet", END)
transfer_grafi = kurucu
# kontrol: atla
