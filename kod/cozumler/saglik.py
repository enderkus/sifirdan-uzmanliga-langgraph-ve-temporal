"""Bölüm 6, Alıştırma 2: Sağlık hesapları modülü."""


def bki_hesapla(kilo, boy):
    """Kilo (kg) ve boydan (m) beden kitle indeksini hesaplar."""
    return kilo / boy**2


def bki_yorumla(bki):
    """Beden kitle indeksini bir kategoriye çevirir."""
    if bki < 18.5:
        return "Zayıf"
    if bki < 25:
        return "Normal"
    if bki < 30:
        return "Fazla kilolu"
    return "Obez"


if __name__ == "__main__":
    print(bki_yorumla(bki_hesapla(70, 1.75)))
