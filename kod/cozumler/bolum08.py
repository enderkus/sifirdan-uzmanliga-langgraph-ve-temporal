# Bölüm 8 — Alıştırma çözümleri
import json
import operator
from typing import Annotated, NotRequired, TypedDict, get_type_hints

from pydantic import BaseModel, Field, ValidationError


# --- Alıştırma 1: İpucu eklemek (örnek iki fonksiyon) ---
def bki_hesapla(kilo: float, boy: float) -> float:
    return kilo / boy**2


def ortalama(*sayilar: float) -> float | None:
    if not sayilar:
        return None
    return sum(sayilar) / len(sayilar)


print(f"{bki_hesapla(70, 1.75):.1f}", ortalama(1, 2, 3))


# --- Alıştırma 2: Etkinlik kaydı ---
class Etkinlik(TypedDict):
    ad: str
    tarih: str
    katilimcilar: list[str]
    konum: NotRequired[str]


def en_kalabalik(etkinlikler: list[Etkinlik]) -> Etkinlik:
    return max(etkinlikler, key=lambda e: len(e["katilimcilar"]))


etkinlikler: list[Etkinlik] = [
    {"ad": "Python Buluşması", "tarih": "2026-03-01", "katilimcilar": ["Ali", "Ayşe"]},
    {"ad": "AI Atölyesi", "tarih": "2026-03-08", "katilimcilar": ["Can", "Deniz", "Ece"], "konum": "İzmir"},
    {"ad": "Kitap Kulübü", "tarih": "2026-03-15", "katilimcilar": ["Fatma"]},
]
print(f"En kalabalık: {en_kalabalik(etkinlikler)['ad']}")


# --- Alıştırma 3: Birleştiricili durum ---
class Durum(TypedDict):
    notlar: Annotated[list[str], operator.add]
    en_yuksek_puan: Annotated[int, max]
    son_durum: str


def birlestiricileri_bul(durum_tipi):
    ipuclari = get_type_hints(durum_tipi, include_extras=True)
    return {alan: (getattr(ip, "__metadata__", (None,))[0]) for alan, ip in ipuclari.items()}


def guncelle(durum, guncelleme, birlestiriciler):
    yeni = dict(durum)
    for alan, deger in guncelleme.items():
        b = birlestiriciler[alan]
        yeni[alan] = deger if b is None else b(yeni[alan], deger)
    return yeni


b = birlestiricileri_bul(Durum)
durum = {"notlar": [], "en_yuksek_puan": 0, "son_durum": "başladı"}
for g in [
    {"notlar": ["ilk tur"], "en_yuksek_puan": 40, "son_durum": "1. tur"},
    {"notlar": ["ikinci tur"], "en_yuksek_puan": 75, "son_durum": "2. tur"},
    {"notlar": ["üçüncü tur"], "en_yuksek_puan": 60, "son_durum": "bitti"},
]:
    durum = guncelle(durum, g, b)
print(durum)


# --- Alıştırma 4: Kayıt formu ---
class KayitFormu(BaseModel):
    kullanici_adi: str = Field(min_length=3, max_length=20)
    sifre: str = Field(min_length=8)
    yas: int = Field(ge=13)
    bulten: bool = False


print(KayitFormu(kullanici_adi="deniz42", sifre="gizli-sifre", yas=25))
try:
    KayitFormu(kullanici_adi="d", sifre="123", yas=10)
except ValidationError as hata:
    for ayrinti in hata.errors():
        print(f"  - {ayrinti['loc'][0]}: {ayrinti['msg']}")
print(json.dumps(KayitFormu.model_json_schema()["required"], ensure_ascii=False))
