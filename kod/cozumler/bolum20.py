# Bölüm 20 — Alıştırma 4: İstemi ölçerek geliştirmek
# (Alıştırma 1-3'ün çözümleri: kod/cozumler/bolum20/test_cozumler.py)
import sys
from pathlib import Path

from langchain_anthropic import ChatAnthropic

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "bolum20"))
from destek import kategori_temizle  # noqa: E402

model = ChatAnthropic(model="claude-opus-5-5", max_tokens=16000)

VERI_KUMESI = [
    ("Faturamda tanımadığım bir ücret var.", "fatura"),
    ("Otomatik ödeme talimatımı nasıl iptal ederim?", "fatura"),
    ("Kartımdan iki kez çekim yapılmış.", "fatura"),
    ("Aboneliğimi bir alt pakete geçirmek istiyorum.", "fatura"),
    ("İade ettiğim ürünün parası hâlâ hesabıma yatmadı.", "fatura"),
    ("Kampanya indirimi faturama yansımamış.", "fatura"),
    ("Şifremi sıfırlama e-postası gelmiyor.", "teknik"),
    ("Uygulama güncellemeden sonra açılmıyor.", "teknik"),
    ("Modemin ışığı kırmızı yanıp sönüyor.", "teknik"),
    ("Mobil uygulamada bildirimler gelmiyor.", "teknik"),
    ("Mağazanız pazar günleri açık mı?", "genel"),
    ("Çalışanınız çok yardımcı oldu, teşekkürler.", "genel"),
    ("Şirketinizde staj imkânı var mı?", "genel"),
    ("Kargom nerede, takip numarası çalışmıyor.", "genel"),
]

ILK_ISTEM = ("Bu müşteri mesajını sınıflandır. Yalnızca tek kelime yaz: fatura, teknik ya da genel.\n"
             "Mesaj: {mesaj}")
YENI_ISTEM = (
    "Bu müşteri mesajını sınıflandır. Kategoriler:\n"
    "- fatura: ücretler, ödemeler, iadeler, abonelik ve paket değişiklikleri, ödeme talimatları, indirimler\n"
    "- teknik: cihaz, uygulama, internet ya da hesaba erişim sorunları\n"
    "- genel: diğer her şey (mağaza bilgisi, teşekkür, kargo, iş başvurusu...)\n"
    "Yalnızca tek kelime yaz: fatura, teknik ya da genel.\nMesaj: {mesaj}"
)


def olc(istem: str) -> int:
    dogru = 0
    for mesaj, beklenen in VERI_KUMESI:
        tahmin = kategori_temizle(model.invoke(istem.format(mesaj=mesaj)).text)
        dogru += tahmin == beklenen
        if tahmin != beklenen:
            print(f"    [HATA] {mesaj!r}: beklenen={beklenen}, tahmin={tahmin}")
    return dogru


for ad, istem in (("İlk istem", ILK_ISTEM), ("Yeni istem", YENI_ISTEM)):
    print(f"{ad}:")
    print(f"  doğruluk: {olc(istem)}/{len(VERI_KUMESI)}")
# kontrol: llm
