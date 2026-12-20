"""Destek grafının her çalıştırmasını Langfuse'a kaydeder."""
from langchain_anthropic import ChatAnthropic
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler
from langfuse.span_filter import is_langfuse_span

from destek import graf_olustur

# Bağlantı bilgileri ortam değişkenlerinden okunur:
# LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_BASE_URL
langfuse = Langfuse(should_export_span=is_langfuse_span)
if not langfuse.auth_check():
    raise SystemExit("Langfuse'a bağlanılamadı: Sunucu çalışıyor mu, anahtarlar doğru mu?")

graf = graf_olustur(ChatAnthropic(model="claude-opus-5-5", max_tokens=16000))
izleyici = CallbackHandler()

# (müşteri, mesaj, müşteri yanıtı beğendi mi?) None: geri bildirim vermedi
talepler = [
    ("musteri-17", "Kartımdan iki kez çekim yapılmış.", True),
    ("musteri-17", "Uygulama açılışta donuyor.", False),
    ("musteri-42", "Çalışma saatleriniz nedir?", None),
]

for musteri, mesaj, begendi in talepler:
    sonuc = graf.invoke(
        {"mesaj": mesaj},
        {
            "callbacks": [izleyici],
            "run_name": "destek",                       # izin adı
            "metadata": {
                "langfuse_user_id": musteri,
                "langfuse_session_id": f"sohbet-{musteri}",
                "langfuse_tags": ["destek-hatti"],
            },
        },
    )
    iz_kimligi = izleyici.last_trace_id
    if begendi is not None:
        langfuse.create_score(
            trace_id=iz_kimligi, name="begeni", value=1 if begendi else 0, data_type="BOOLEAN"
        )
    print(f"{sonuc['kategori']:<7} {langfuse.get_trace_url(trace_id=iz_kimligi)}")

langfuse.flush()          # bekleyen kayıtları program kapanmadan gönder
# kontrol: llm; langfuse
