import time

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.func import entrypoint, task
from langgraph.types import Command, interrupt


@task
def fiyat_getir(urun: str) -> float:
    print(f"  [görev] {urun} fiyatı getiriliyor")
    time.sleep(0.5)                                   # yavaş bir servis
    return {"kahve": 180.0, "çay": 95.0, "kurabiye": 60.0}[urun]


@entrypoint(checkpointer=InMemorySaver())
def siparis_akisi(urunler: list[str]) -> dict:
    # Görevler hemen başlar ve paralel çalışır; .result() sonucu bekler
    gelecekler = [fiyat_getir(u) for u in urunler]
    toplam = sum(g.result() for g in gelecekler)

    onay = interrupt(f"Toplam {toplam:.2f} TL. Sipariş onaylansın mı?")
    return {"toplam": toplam, "durum": "onaylandı" if onay == "evet" else "iptal"}


yapilandirma = {"configurable": {"thread_id": "siparis-1"}}

bas = time.perf_counter()
sonuc = siparis_akisi.invoke(["kahve", "çay", "kurabiye"], yapilandirma)
print(f"Durdu ({time.perf_counter() - bas:.1f} sn): {sonuc['__interrupt__'][0].value}")

print("Devam ediliyor (görevler yeniden çalışmayacak):")
print(siparis_akisi.invoke(Command(resume="evet"), yapilandirma))
