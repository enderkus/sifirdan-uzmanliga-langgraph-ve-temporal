class Hayvan:
    def __init__(self, ad):
        self.ad = ad

    def ses_cikar(self):
        return "..."

    def tanit(self):
        return f"Ben {self.ad}. {self.ses_cikar()}"


class Kedi(Hayvan):
    def ses_cikar(self):
        return "Miyav!"


class Kopek(Hayvan):
    def __init__(self, ad, cins):
        super().__init__(ad)          # üst sınıfın __init__'ini çalıştır
        self.cins = cins

    def ses_cikar(self):
        return "Hav hav!"

    def tanit(self):
        temel = super().tanit()       # üst sınıfın tanit() sonucunu al
        return f"{temel} ({self.cins} cinsiyim.)"


hayvanlar = [Kedi("Tekir"), Kopek("Karabaş", "Kangal"), Hayvan("Gizemli")]
for hayvan in hayvanlar:
    print(hayvan.tanit())

print(isinstance(hayvanlar[0], Hayvan))
print(issubclass(Kopek, Hayvan))
