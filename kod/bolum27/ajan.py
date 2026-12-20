"""LangGraph ajanının tanımı: araçlar, model ve graf. Temporal'dan habersiz, sıradan LangGraph kodu."""
import os
import time
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from langchain_anthropic import ChatAnthropic
from langchain_core.tools import tool
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from temporalio.common import RetryPolicy

GUNLUK = Path("ajan_gunlugu.log")       # hangi işin hangi worker'da yapıldığını kaydediyoruz


def gunluge_yaz(mesaj: str) -> None:
    with GUNLUK.open("a", encoding="utf-8") as dosya:
        dosya.write(f"[{os.environ.get('CALISAN_ADI', 'worker')}] {mesaj}\n")


@tool
def doviz_kuru(para_birimi: str) -> float:
    """Bir para biriminin (USD, EUR, GBP) Türk lirası karşılığını döndürür."""
    gunluge_yaz(f"araç: doviz_kuru({para_birimi})")
    return {"USD": 40.0, "EUR": 46.0, "GBP": 53.0}[para_birimi.upper()]


@tool
def pazar_raporu(sektor: str) -> str:
    """Bir sektör için ayrıntılı pazar raporu hazırlar. Yavaştır."""
    gunluge_yaz(f"araç: pazar_raporu({sektor}) başladı")
    time.sleep(3)                                     # uzun süren bir analiz
    gunluge_yaz(f"araç: pazar_raporu({sektor}) bitti")
    return f"{sektor} sektörü bu yıl %12 büyüdü; ithalat payı %35."


ARACLAR = [doviz_kuru, pazar_raporu]
model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000, max_retries=0).bind_tools(ARACLAR)
arac_dugumu = ToolNode(ARACLAR)


async def model_cagir(state: MessagesState) -> dict:
    gunluge_yaz(f"model çağrısı ({len(state['messages'])} mesajla)")
    return {"messages": [await model.ainvoke(state["messages"])]}


async def araclari_calistir(state: MessagesState) -> dict:
    sonuc = await arac_dugumu.ainvoke(state)
    for mesaj in sonuc["messages"]:
        mesaj.id = mesaj.id or str(uuid4())           # yeniden oynatmada değişmeyen kimlikler
    return sonuc


kurucu = StateGraph(MessagesState)
kurucu.add_node("model", model_cagir, metadata={
    "execute_in": "activity",
    "start_to_close_timeout": timedelta(minutes=2),
    "retry_policy": RetryPolicy(initial_interval=timedelta(seconds=2), maximum_attempts=5),
})
kurucu.add_node("araclar", araclari_calistir, metadata={
    "execute_in": "activity",
    "start_to_close_timeout": timedelta(seconds=10),
})
kurucu.add_edge(START, "model")
kurucu.add_conditional_edges("model", tools_condition, {"tools": "araclar", "__end__": "__end__"})
kurucu.add_edge("araclar", "model")
ajan_grafi = kurucu                                   # derlemeyi workflow yapacak
# kontrol: atla
