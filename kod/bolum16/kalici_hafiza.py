from pathlib import Path
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

VERITABANI = "hafiza.sqlite"
Path(VERITABANI).unlink(missing_ok=True)            # örneği her seferinde temiz başlat


class Durum(TypedDict):
    ziyaret: int
    mesaj: str


def karsila(state: Durum) -> dict:
    ziyaret = state.get("ziyaret", 0) + 1
    if ziyaret == 1:
        return {"ziyaret": ziyaret, "mesaj": "İlk kez geldin, hoş geldin!"}
    return {"ziyaret": ziyaret, "mesaj": f"Tekrar hoş geldin! Bu {ziyaret}. ziyaretin."}


kurucu = StateGraph(Durum)
kurucu.add_node("karsila", karsila)
kurucu.add_edge(START, "karsila")
kurucu.add_edge("karsila", END)
yapilandirma = {"configurable": {"thread_id": "ziyaretci-42"}}

# Birinci oturum: program açılıyor, iki kez çalışıyor, kapanıyor
with SqliteSaver.from_conn_string(VERITABANI) as kaydedici:
    graf = kurucu.compile(checkpointer=kaydedici)
    print("Oturum 1:", graf.invoke({}, yapilandirma)["mesaj"])
    print("Oturum 1:", graf.invoke({}, yapilandirma)["mesaj"])

# İkinci oturum: yepyeni bir bağlantı ve yepyeni bir graf nesnesi
with SqliteSaver.from_conn_string(VERITABANI) as kaydedici:
    graf = kurucu.compile(checkpointer=kaydedici)
    print("Oturum 2:", graf.invoke({}, yapilandirma)["mesaj"])

print(f"Veritabanı dosyası: {VERITABANI} ({Path(VERITABANI).stat().st_size} bayt)")
