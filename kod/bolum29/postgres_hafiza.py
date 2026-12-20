"""LangGraph'ın hafızasını PostgreSQL'de tutmak (Temporal kullanmayan uygulamalar için)."""
import operator
import os
from typing import Annotated, TypedDict

from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.graph import END, START, StateGraph

VERITABANI = os.environ.get("VERITABANI_URL", "postgresql://postgres:kitap@127.0.0.1:5439/langgraph")


class Durum(TypedDict):
    notlar: Annotated[list[str], operator.add]


def not_al(state: Durum) -> dict:
    return {}


kurucu = StateGraph(Durum)
kurucu.add_node("not_al", not_al)
kurucu.add_edge(START, "not_al")
kurucu.add_edge("not_al", END)

yapilandirma = {"configurable": {"thread_id": "musteri-42"}}

with PostgresSaver.from_conn_string(VERITABANI) as hafiza:
    hafiza.setup()                                   # tabloları oluşturur; tekrar çağırmak zararsız
    graf = kurucu.compile(checkpointer=hafiza)
    graf.invoke({"notlar": ["Pazartesi aradı"]}, yapilandirma)

# ... program kapandı, başka bir sunucuda yeniden açıldı ...

with PostgresSaver.from_conn_string(VERITABANI) as hafiza:
    graf = kurucu.compile(checkpointer=hafiza)
    sonuc = graf.invoke({"notlar": ["Çarşamba iade istedi"]}, yapilandirma)
    print(sonuc["notlar"])
    print("Kontrol noktası sayısı:", len(list(graf.get_state_history(yapilandirma))))
    hafiza.delete_thread("musteri-42")               # gösterimi tekrarlanabilir kılmak için temizle
# kontrol: zaman: 60
