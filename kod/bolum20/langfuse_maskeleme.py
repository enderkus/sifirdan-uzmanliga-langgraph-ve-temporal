"""Kişisel verileri Langfuse'a göndermeden önce gizler, sonra kaydı Langfuse'tan geri okur."""
import json
import re
import time

from langchain_anthropic import ChatAnthropic
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler
from langfuse.span_filter import is_langfuse_span

from destek import graf_olustur

DESENLER = [
    (re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"), "<e-posta>"),
    (re.compile(r"(\+90|0)?\s?5\d\d\s?\d{3}\s?\d\d\s?\d\d"), "<telefon>"),
]


def maskele(*, data, **kwargs):
    """Langfuse'a gidecek her girdi ve çıktıdaki kişisel verileri gizler."""
    if isinstance(data, str):
        for desen, yerine in DESENLER:
            data = desen.sub(yerine, data)
        return data
    if isinstance(data, dict):
        return {anahtar: maskele(data=deger) for anahtar, deger in data.items()}
    if isinstance(data, list):
        return [maskele(data=deger) for deger in data]
    return data


langfuse = Langfuse(mask=maskele, should_export_span=is_langfuse_span)
graf = graf_olustur(ChatAnthropic(model="claude-opus-5-5", max_tokens=16000))
izleyici = CallbackHandler()

mesaj = "Faturam iki kez kesilmiş. Bana ayse.yilmaz@example.com ya da 0532 123 45 67 üzerinden ulaşın."
graf.invoke({"mesaj": mesaj}, {"callbacks": [izleyici], "run_name": "destek"})
langfuse.flush()


def gozlemleri_getir(iz_kimligi: str) -> list:
    """Langfuse kayıtları arka planda işler; gözlem sayısı değişmeyi bırakana kadar bekler."""
    onceki = -1
    for _ in range(60):
        gozlemler = langfuse.api.observations.get_many(
            trace_id=iz_kimligi, fields="core,basic,io,usage", limit=100
        ).data
        if gozlemler and len(gozlemler) == onceki:
            return gozlemler
        onceki = len(gozlemler)
        time.sleep(1)
    raise TimeoutError("Langfuse kayıtları bir dakikada işlemedi")


gozlemler = gozlemleri_getir(izleyici.last_trace_id)
cocuklari = {}                      # üst gözlem kimliği -> alt gözlemler
for g in sorted(gozlemler, key=lambda g: g.start_time):
    cocuklari.setdefault(g.parent_observation_id, []).append(g)


def yazdir(gozlem, girinti: str = "") -> None:
    ek = f"  {gozlem.usage_details['total']} token" if gozlem.usage_details else ""
    print(f"{girinti}{gozlem.name} ({gozlem.type}){ek}")
    for alt in cocuklari.get(gozlem.id, []):
        yazdir(alt, girinti + "    ")


kok = cocuklari[None][0]
yazdir(kok)
print("\nLangfuse'a giden girdi:", json.loads(kok.input)["mesaj"])
# kontrol: llm; langfuse
