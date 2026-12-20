# Bölüm 7 — Alıştırma çözümleri
from dataclasses import dataclass, field
from enum import StrEnum


# --- Alıştırma 1: Dikdörtgen ---
class Dikdortgen:
    def __init__(self, en, boy):
        self.en = en
        self.boy = boy

    def alan(self):
        return self.en * self.boy

    def cevre(self):
        return 2 * (self.en + self.boy)

    def kare_mi(self):
        return self.en == self.boy

    def __repr__(self):
        return f"Dikdortgen(en={self.en}, boy={self.boy})"


d = Dikdortgen(3, 4)
print(d, d.alan(), d.cevre(), d.kare_mi())


# --- Alıştırma 2: Kredili hesap ---
class YetersizBakiyeHatasi(Exception):
    pass


class BankaHesabi:
    def __init__(self, sahip, bakiye=0):
        self.sahip = sahip
        self.bakiye = bakiye

    def cek(self, miktar):
        if miktar > self.bakiye:
            raise YetersizBakiyeHatasi("Yetersiz bakiye")
        self.bakiye -= miktar


class KrediliHesap(BankaHesabi):
    def __init__(self, sahip, bakiye=0, kredi_limiti=0):
        super().__init__(sahip, bakiye)
        self.kredi_limiti = kredi_limiti

    def cek(self, miktar):
        if self.bakiye - miktar < -self.kredi_limiti:
            raise YetersizBakiyeHatasi("Kredi limiti aşılıyor")
        self.bakiye -= miktar


hesap = KrediliHesap("Ali", bakiye=100, kredi_limiti=500)
hesap.cek(400)
print(f"Bakiye: {hesap.bakiye}")
try:
    hesap.cek(300)
except YetersizBakiyeHatasi as hata:
    print(f"Reddedildi: {hata}")


# --- Alıştırma 3: Kütüphane ---
@dataclass
class Kitap:
    baslik: str
    yazar: str
    yil: int
    odunc_verildi: bool = False


@dataclass
class Kutuphane:
    kitaplar: list[Kitap] = field(default_factory=list)

    def ekle(self, kitap):
        self.kitaplar.append(kitap)

    def odunc_ver(self, baslik):
        for kitap in self.kitaplar:
            if kitap.baslik == baslik:
                if kitap.odunc_verildi:
                    raise ValueError(f"'{baslik}' zaten ödünç verilmiş")
                kitap.odunc_verildi = True
                return kitap
        raise KeyError(baslik)

    def mevcut_kitaplar(self):
        return [k.baslik for k in self.kitaplar if not k.odunc_verildi]


kutuphane = Kutuphane()
kutuphane.ekle(Kitap("Tutunamayanlar", "Oğuz Atay", 1972))
kutuphane.ekle(Kitap("İnce Memed", "Yaşar Kemal", 1955))
kutuphane.odunc_ver("İnce Memed")
print(f"Mevcut: {kutuphane.mevcut_kitaplar()}")
try:
    kutuphane.odunc_ver("İnce Memed")
except ValueError as hata:
    print(f"Hata: {hata}")


# --- Alıştırma 4: Trafik lambası ---
class Isik(StrEnum):
    KIRMIZI = "kırmızı"
    SARI = "sarı"
    YESIL = "yeşil"


SONRAKI = {Isik.KIRMIZI: Isik.YESIL, Isik.YESIL: Isik.SARI, Isik.SARI: Isik.KIRMIZI}


def sonraki(isik):
    return SONRAKI[isik]


isik = Isik.KIRMIZI
for adim in range(6):
    print(f"{adim + 1}. adım: {isik}")
    isik = sonraki(isik)
