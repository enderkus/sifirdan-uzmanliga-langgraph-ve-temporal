from pydantic import BaseModel, Field, ValidationError


class Adres(BaseModel):
    sehir: str
    posta_kodu: str = Field(pattern=r"^\d{5}$", description="5 haneli posta kodu")


class Musteri(BaseModel):
    ad: str = Field(min_length=2)
    yas: int = Field(ge=18, le=120, description="Müşterinin yaşı")
    eposta: str
    adres: Adres
    etiketler: list[str] = []


# Doğru veri: metin olarak gelen "34" sayıya çevrilir (dönüştürme, coercion)
veri = {
    "ad": "Elif",
    "yas": "34",
    "eposta": "elif@ornek.com",
    "adres": {"sehir": "Bursa", "posta_kodu": "16000"},
}
musteri = Musteri.model_validate(veri)
print(musteri)
print(type(musteri.yas), musteri.adres.sehir)

# Sözlüğe ve JSON'a dönüştürme
print(musteri.model_dump())
print(musteri.model_dump_json())

# Hatalı veri: Pydantic bütün sorunları tek seferde, ayrıntılı olarak raporlar
hatali = {
    "ad": "E",
    "yas": 15,
    "adres": {"sehir": "Bursa", "posta_kodu": "16"},
}
try:
    Musteri.model_validate(hatali)
except ValidationError as hata:
    print(f"{hata.error_count()} hata bulundu:")
    for ayrinti in hata.errors():
        yer = ".".join(str(p) for p in ayrinti["loc"])
        print(f"  - {yer}: {ayrinti['msg']}")
