import logging
import sys
import time

from langchain_anthropic import ChatAnthropic
from langchain_core.callbacks import BaseCallbackHandler, get_usage_metadata_callback

from destek import graf_olustur

# Kütüphanelerin günlükleri yalnızca uyarı ve üstünde; bizimki bilgi düzeyinde
logging.basicConfig(stream=sys.stdout, level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
gunluk = logging.getLogger("destek")
gunluk.setLevel(logging.INFO)


class ModelGunlugu(BaseCallbackHandler):
    """Her model çağrısının hangi düğümden yapıldığını, süresini ve token sayısını kaydeder."""

    def __init__(self):
        self.baslangiclar = {}

    def on_chat_model_start(self, serialized, messages, *, run_id, metadata=None, **kwargs):
        self.baslangiclar[run_id] = (time.perf_counter(), (metadata or {}).get("langgraph_node", "?"))

    def on_llm_end(self, response, *, run_id, **kwargs):
        baslangic, dugum = self.baslangiclar.pop(run_id)
        kullanim = response.generations[0][0].message.usage_metadata or {}
        gunluk.info(
            "düğüm=%s süre=%.1fsn girdi=%s çıktı=%s token",
            dugum, time.perf_counter() - baslangic,
            kullanim.get("input_tokens"), kullanim.get("output_tokens"),
        )

    def on_llm_error(self, error, *, run_id, **kwargs):
        _, dugum = self.baslangiclar.pop(run_id, (0, "?"))
        gunluk.error("düğüm=%s model çağrısı başarısız: %r", dugum, error)


graf = graf_olustur(ChatAnthropic(model="claude-opus-5-5", max_tokens=16000))
mesajlar = ["Kartımdan iki kez çekim yapılmış.", "Uygulama açılışta donuyor."]

with get_usage_metadata_callback() as toplam_kullanim:
    for mesaj in mesajlar:
        sonuc = graf.invoke({"mesaj": mesaj}, {"callbacks": [ModelGunlugu()]})
        gunluk.info("kategori=%s yanıt uzunluğu=%d karakter", sonuc["kategori"], len(sonuc["yanit"]))

for model_adi, kullanim in toplam_kullanim.usage_metadata.items():
    print(f"\nToplam ({model_adi}): {kullanim['input_tokens']} girdi + {kullanim['output_tokens']} çıktı token")
# kontrol: llm
