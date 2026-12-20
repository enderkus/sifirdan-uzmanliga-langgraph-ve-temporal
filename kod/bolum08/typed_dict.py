from typing import Literal, NotRequired, TypedDict


class Mesaj(TypedDict):
    rol: Literal["kullanici", "asistan", "arac"]
    icerik: str


class SohbetDurumu(TypedDict):
    mesajlar: list[Mesaj]
    kullanici_adi: str
    ozet: NotRequired[str]        # bu anahtar olmayabilir


durum: SohbetDurumu = {
    "mesajlar": [{"rol": "kullanici", "icerik": "Merhaba!"}],
    "kullanici_adi": "Deniz",
}

print(type(durum))                # çalışma anında sıradan bir sözlük
print(durum["mesajlar"][0]["icerik"])
print("ozet" in durum)
print(SohbetDurumu.__annotations__.keys())
