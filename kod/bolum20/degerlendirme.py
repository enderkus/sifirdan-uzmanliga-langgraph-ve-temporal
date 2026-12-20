from langchain_anthropic import ChatAnthropic
from pydantic import BaseModel, Field

from destek import graf_olustur

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)
graf = graf_olustur(model)

# --- 1. Etiketli veri kümesiyle sınıflandırıcıyı ölçmek ---
VERI_KUMESI = [
    ("Faturamda tanımadığım bir ücret var.", "fatura"),
    ("Otomatik ödeme talimatımı nasıl iptal ederim?", "fatura"),
    ("Kartımdan iki kez çekim yapılmış.", "fatura"),
    ("Şifremi sıfırlama e-postası gelmiyor.", "teknik"),
    ("Uygulama güncellemeden sonra açılmıyor.", "teknik"),
    ("Modemin ışığı kırmızı yanıp sönüyor.", "teknik"),
    ("Mağazanız pazar günleri açık mı?", "genel"),
    ("Çalışanınız çok yardımcı oldu, teşekkürler.", "genel"),
    ("Ödeme sayfası sürekli hata veriyor.", "?"),       # belirsiz: fatura mı, teknik mi?
]

dogru = 0
olculen = 0
for mesaj, beklenen in VERI_KUMESI:
    tahmin = graf.nodes["siniflandir"].invoke({"mesaj": mesaj})["kategori"]
    if beklenen == "?":
        print(f"  [belirsiz] {mesaj!r} -> {tahmin}")
        continue
    olculen += 1
    dogru += tahmin == beklenen
    if tahmin != beklenen:
        print(f"  [HATA] {mesaj!r}: beklenen={beklenen}, tahmin={tahmin}")
print(f"Doğruluk: {dogru}/{olculen} = %{100 * dogru / olculen:.0f}\n")


# --- 2. Bir modelle başka bir modelin cevabını puanlamak ---
class Puan(BaseModel):
    gerekce: str = Field(description="Önce yanıtı üç ölçüte göre kısaca değerlendir (en fazla iki cümle)")
    nazik: bool = Field(description="Yanıt nazik ve saygılı mı?")
    somut_adim: bool = Field(description="Yanıt, müşterinin uygulayabileceği en az bir somut adım içeriyor mu?")
    uydurma_yok: bool = Field(description="Yanıt, müşterinin mesajında olmayan şeyleri (sipariş numarası, "
                                          "tarih, tutar gibi) kesin bilgi gibi sunmaktan kaçınıyor mu?")


hakem = model.with_structured_output(Puan, method="json_schema")
mesaj = "Uygulama güncellemeden sonra açılmıyor."
yanit = graf.invoke({"mesaj": mesaj})["yanit"]
puan = hakem.invoke(
    "Bir müşteri destek yanıtını değerlendiriyorsun.\n"
    f"Müşteri mesajı: {mesaj}\nDestek yanıtı:\n{yanit}"
)
print(f"Hakem: nazik={puan.nazik}, somut_adim={puan.somut_adim}, uydurma_yok={puan.uydurma_yok}")
print(f"Gerekçe: {puan.gerekce}")
# kontrol: llm
