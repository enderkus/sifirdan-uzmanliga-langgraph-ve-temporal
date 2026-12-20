from dataclasses import dataclass, field, asdict


@dataclass
class Urun:
    ad: str
    fiyat: float
    adet: int = 1

    def toplam(self):
        return self.fiyat * self.adet


@dataclass
class Sepet:
    musteri: str
    urunler: list[Urun] = field(default_factory=list)

    def ekle(self, urun):
        self.urunler.append(urun)

    def tutar(self):
        return sum(u.toplam() for u in self.urunler)


@dataclass(frozen=True)
class Konum:
    enlem: float
    boylam: float


kalem = Urun("Kalem", 15.0, 4)
defter = Urun("Defter", 45.0)
print(kalem)
print(kalem == Urun("Kalem", 15.0, 4))       # alan alan karşılaştırılır

sepet = Sepet("Elif")
sepet.ekle(kalem)
sepet.ekle(defter)
print(f"{sepet.musteri} için tutar: {sepet.tutar():.2f} TL")
print(asdict(sepet))                          # iç içe sözlüğe dönüştür

izmir = Konum(38.42, 27.14)
print(izmir)
try:
    izmir.enlem = 0.0
except Exception as hata:
    print(f"{type(hata).__name__}: {hata}")
