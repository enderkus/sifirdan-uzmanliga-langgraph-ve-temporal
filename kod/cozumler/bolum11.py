# Bölüm 11 — Alıştırma çözümleri
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from pydantic import BaseModel, Field

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)


# --- Alıştırma 1: Kişilik değiştirme ---
print("=== Alıştırma 1 ===")
kisilikler = {
    "öğretmen": "Sen bir ilkokul öğretmenisin. 8 yaşındaki bir çocuğa anlatır gibi konuş.",
    "şair": "Sen bir şairsin. Yanıtını iki dizelik bir şiirle ver.",
    "hukukçu": "Sen titiz bir hukukçusun. Resmî ve kesin tanımlarla konuş.",
}
for ad, talimat in kisilikler.items():
    yanit = model.invoke([
        SystemMessage(talimat + " En fazla iki cümle kullan."),
        HumanMessage("Yapay zekâ nedir?"),
    ])
    print(f"[{ad}] {yanit.text}\n")


# --- Alıştırma 2: Basit sohbet döngüsü ---
print("=== Alıştırma 2 ===")
sohbet = [SystemMessage("Kısa ve samimi yanıtlar ver; en fazla bir cümle.")]
toplam_token = 0
while True:
    metin = input("Siz: ")
    if metin.strip().lower() == "çıkış":
        print("Görüşmek üzere!")
        break
    sohbet.append(HumanMessage(metin))
    yanit = model.invoke(sohbet)
    sohbet.append(yanit)
    toplam_token += yanit.usage_metadata["total_tokens"]
    print(f"Asistan: {yanit.text}")
    print(f"  (şu ana kadar {toplam_token} token)")


# --- Alıştırma 3: Tarif çıkarıcı ---
print("\n=== Alıştırma 3 ===")


class Malzeme(BaseModel):
    ad: str
    miktar: str = Field(description="Miktar ve birim")


class Tarif(BaseModel):
    ad: str = Field(description="Yemeğin adı")
    kisi_sayisi: int
    malzemeler: list[Malzeme] = Field(description="Tarifte geçen malzemelerin tamamı, her biri ayrı bir öğe")
    adimlar: list[str] = Field(description="Sırasıyla hazırlık adımları, her biri kısa bir cümle")


tarif_metni = """Dört kişilik mercimek çorbası için bir su bardağı kırmızı mercimeği
yıkayın. Bir soğanı ve bir havucu doğrayıp iki yemek kaşığı tereyağında kavurun. Mercimeği
ve altı su bardağı sıcak suyu ekleyip yirmi dakika pişirin. Blenderdan geçirin, bir tatlı
kaşığı tuz ekleyin ve limonla servis edin."""

tarif = model.with_structured_output(Tarif, method="json_schema").invoke(
    f"Şu tariften yapılandırılmış veri çıkar:\n\n{tarif_metni}"
)
print(f"{tarif.ad} ({tarif.kisi_sayisi} kişilik)")
for malzeme in tarif.malzemeler:
    print(f"  - {malzeme.miktar} {malzeme.ad}")
for no, adim in enumerate(tarif.adimlar, start=1):
    print(f"  {no}. {adim}")


# --- Alıştırma 4: Hangi araç? ---
print("\n=== Alıştırma 4 ===")


@tool
def hava_durumu(sehir: str) -> str:
    """Verilen şehrin anlık hava durumunu döndürür."""
    return "güneşli"


@tool
def doviz_kuru(para_birimi: str) -> float:
    """Verilen para biriminin (USD, EUR gibi üç harfli kod) Türk lirası karşılığını döndürür."""
    return 1.0


@tool
def saat_kac(sehir: str) -> str:
    """Verilen şehirde şu anki yerel saati döndürür."""
    return "12:00"


araclarla = model.bind_tools([hava_durumu, doviz_kuru, saat_kac])
sorular = [
    "Londra'da saat kaç?",
    "100 doları liraya çevirir misin?",
    "Ankara'da bugün hava nasıl?",
    "Türkiye'nin başkenti neresidir?",
]
for soru in sorular:
    yanit = araclarla.invoke(soru)
    if yanit.tool_calls:
        istekler = ", ".join(f"{c['name']}({c['args']})" for c in yanit.tool_calls)
        print(f"{soru} -> {istekler}")
    else:
        print(f"{soru} -> araç yok, doğrudan yanıt: {yanit.text}")
# kontrol: llm; girdi: Merhaba, benim adım Can.\nAdımı hatırlıyor musun?\nçıkış
