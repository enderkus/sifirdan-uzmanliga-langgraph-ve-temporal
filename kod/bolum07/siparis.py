from dataclasses import dataclass, field
from enum import StrEnum


class SiparisDurumu(StrEnum):
    BEKLIYOR = "bekliyor"
    ODENDI = "ödendi"
    KARGODA = "kargoda"
    TESLIM_EDILDI = "teslim edildi"
    IPTAL = "iptal"


# Hangi durumdan hangi durumlara geçilebilir?
GECISLER = {
    SiparisDurumu.BEKLIYOR: {SiparisDurumu.ODENDI, SiparisDurumu.IPTAL},
    SiparisDurumu.ODENDI: {SiparisDurumu.KARGODA, SiparisDurumu.IPTAL},
    SiparisDurumu.KARGODA: {SiparisDurumu.TESLIM_EDILDI},
    SiparisDurumu.TESLIM_EDILDI: set(),
    SiparisDurumu.IPTAL: set(),
}


class GecersizGecisHatasi(Exception):
    pass


@dataclass
class Siparis:
    siparis_no: str
    urunler: list[str]
    durum: SiparisDurumu = SiparisDurumu.BEKLIYOR
    gecmis: list[str] = field(default_factory=list)

    def durumu_degistir(self, yeni_durum):
        if yeni_durum not in GECISLER[self.durum]:
            raise GecersizGecisHatasi(f"'{self.durum}' durumundan '{yeni_durum}' durumuna geçilemez")
        self.gecmis.append(f"{self.durum} -> {yeni_durum}")
        self.durum = yeni_durum


siparis = Siparis("S-1001", ["Kitap", "Kalem"])
print(f"Yeni sipariş: {siparis.siparis_no}, durum: {siparis.durum}")

siparis.durumu_degistir(SiparisDurumu.ODENDI)
siparis.durumu_degistir(SiparisDurumu.KARGODA)

try:
    siparis.durumu_degistir(SiparisDurumu.IPTAL)
except GecersizGecisHatasi as hata:
    print(f"Hata: {hata}")

siparis.durumu_degistir(SiparisDurumu.TESLIM_EDILDI)
print(f"Son durum: {siparis.durum}")
print("Geçmiş:")
for adim in siparis.gecmis:
    print(f"  {adim}")

print(SiparisDurumu.KARGODA == "kargoda")     # StrEnum, metinle karşılaştırılabilir
print([d.name for d in SiparisDurumu])
