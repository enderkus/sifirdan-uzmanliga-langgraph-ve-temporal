"""Bölüm 27 çözümlerinin grafları. Eklenti, düğüm fonksiyonlarının içe aktarılabilir bir modülde olmasını istiyor."""
import sys
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import TypedDict
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "bolum27"))

from langchain_core.messages import SystemMessage, ToolMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import tools_condition
from langgraph.runtime import Runtime
from langgraph.types import Send

from ajan import ARACLAR, araclari_calistir, model, model_cagir

ARAC_SOZLUGU = {arac.name: arac for arac in ARACLAR}


# --- Alıştırma 1: Her araç çağrısı ayrı bir düğüm çalıştırması ---
class AracGorevi(TypedDict):
    cagri: dict


def dagit(state: MessagesState):                       # workflow'da çalışır; yalnızca durumu okur
    cagrilar = state["messages"][-1].tool_calls
    if not cagrilar:
        return END
    return [Send("tek_arac", {"cagri": cagri}) for cagri in cagrilar]


async def tek_arac(state: AracGorevi) -> dict:
    cagri = state["cagri"]
    sonuc = await ARAC_SOZLUGU[cagri["name"]].ainvoke(cagri["args"])
    return {"messages": [ToolMessage(content=str(sonuc), tool_call_id=cagri["id"], id=str(uuid4()))]}


k1 = StateGraph(MessagesState)
k1.add_node("model", model_cagir, metadata={"execute_in": "activity", "start_to_close_timeout": timedelta(minutes=2)})
k1.add_node("tek_arac", tek_arac, metadata={"execute_in": "activity", "start_to_close_timeout": timedelta(seconds=10)})
k1.add_edge(START, "model")
k1.add_conditional_edges("model", dagit, ["tek_arac", END])
k1.add_edge("tek_arac", "model")
arac_basina_grafi = k1


# --- Alıştırma 3: Çalışma bağlamı ---
@dataclass
class Musteri:
    ad: str


async def kisisel_model(state: MessagesState, runtime: Runtime[Musteri]) -> dict:
    sistem = SystemMessage(content="Sen bir dış ticaret danışmanısın. Gerektiğinde araçları kullan, kısa yanıt ver. "
                                   f"Müşterinin adı: {runtime.context.ad}. Müşteriye adıyla hitap et.")
    return {"messages": [await model.ainvoke([sistem, *state["messages"]])]}


k3 = StateGraph(MessagesState, context_schema=Musteri)
k3.add_node("model", kisisel_model, metadata={"execute_in": "activity", "start_to_close_timeout": timedelta(minutes=2)})
k3.add_node("araclar", araclari_calistir, metadata={"execute_in": "activity",
                                                    "start_to_close_timeout": timedelta(seconds=10)})
k3.add_edge(START, "model")
k3.add_conditional_edges("model", tools_condition, {"tools": "araclar", "__end__": END})
k3.add_edge("araclar", "model")
baglamli_graf = k3
# kontrol: atla
