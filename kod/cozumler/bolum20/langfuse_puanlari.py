# Bölüm 20 — Alıştırma 5'in çözümü: değerlendirme sonuçlarını Langfuse'a puan olarak göndermek
import sys
from datetime import datetime
from pathlib import Path

from langchain_anthropic import ChatAnthropic
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler
from langfuse.span_filter import is_langfuse_span

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "bolum20"))
from destek import graf_olustur  # noqa: E402

VERI_KUMESI = [
    ("Faturamda tanımadığım bir ücret var.", "fatura"),
    ("Otomatik ödeme talimatımı nasıl iptal ederim?", "fatura"),
    ("Kartımdan iki kez çekim yapılmış.", "fatura"),
    ("Şifremi sıfırlama e-postası gelmiyor.", "teknik"),
    ("Uygulama güncellemeden sonra açılmıyor.", "teknik"),
    ("Modemin ışığı kırmızı yanıp sönüyor.", "teknik"),
    ("Mağazanız pazar günleri açık mı?", "genel"),
    ("Çalışanınız çok yardımcı oldu, teşekkürler.", "genel"),
]

langfuse = Langfuse(should_export_span=is_langfuse_span)
graf = graf_olustur(ChatAnthropic(model="claude-opus-5-5", max_tokens=16000))
izleyici = CallbackHandler()
oturum = "degerlendirme-" + datetime.now().strftime("%Y%m%d-%H%M%S")   # bu çalıştırmanın bütün izleri

dogru = 0
for mesaj, beklenen in VERI_KUMESI:
    tahmin = graf.nodes["siniflandir"].invoke(
        {"mesaj": mesaj},
        {
            "callbacks": [izleyici],
            "run_name": "siniflandirma-testi",
            "metadata": {"langfuse_session_id": oturum, "langfuse_tags": ["degerlendirme"]},
        },
    )["kategori"]
    dogru += tahmin == beklenen
    langfuse.create_score(
        trace_id=izleyici.last_trace_id,
        name="dogru_siniflandirma",
        value=1 if tahmin == beklenen else 0,
        data_type="BOOLEAN",
        comment=f"beklenen={beklenen}, tahmin={tahmin}",
    )
langfuse.flush()

print(f"Doğruluk: {dogru}/{len(VERI_KUMESI)}")
print(f"Langfuse'ta '{oturum}' oturumunda her izin 'dogru_siniflandirma' puanı var.")
# kontrol: llm; langfuse
