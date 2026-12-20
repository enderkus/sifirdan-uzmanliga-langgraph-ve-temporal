class YetersizBakiyeHatasi(Exception):
    """Hesapta işlem için yeterli para olmadığında fırlatılır."""


class BankaHesabi:
    """Basit bir banka hesabı."""

    def __init__(self, sahip, bakiye=0):
        self.sahip = sahip
        self.bakiye = bakiye
        self.hareketler = []

    def yatir(self, miktar):
        """Hesaba para yatırır."""
        if miktar <= 0:
            raise ValueError("Yatırılan miktar pozitif olmalı")
        self.bakiye += miktar
        self.hareketler.append(f"+{miktar}")

    def cek(self, miktar):
        """Hesaptan para çeker."""
        if miktar > self.bakiye:
            raise YetersizBakiyeHatasi(f"Bakiye {self.bakiye} TL, istenen {miktar} TL")
        self.bakiye -= miktar
        self.hareketler.append(f"-{miktar}")

    def __repr__(self):
        return f"BankaHesabi(sahip={self.sahip!r}, bakiye={self.bakiye})"


ayse = BankaHesabi("Ayşe", 1000)
mehmet = BankaHesabi("Mehmet")

ayse.yatir(500)
ayse.cek(200)
mehmet.yatir(300)

print(ayse)
print(mehmet)
print(f"Ayşe'nin hareketleri: {ayse.hareketler}")

try:
    mehmet.cek(1000)
except YetersizBakiyeHatasi as hata:
    print(f"İşlem reddedildi: {hata}")

print(type(ayse))
print(isinstance(ayse, BankaHesabi))
