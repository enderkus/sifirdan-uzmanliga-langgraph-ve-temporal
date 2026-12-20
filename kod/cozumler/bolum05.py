# Bölüm 5 — Alıştırma çözümleri


# --- Alıştırma 1: Beden kitle indeksi ---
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


for ad, kilo, boy in [("Ali", 55, 1.80), ("Ayşe", 62, 1.68), ("Can", 95, 1.75)]:
    bki = bki_hesapla(kilo, boy)
    print(f"{ad}: {bki:.1f} -> {bki_yorumla(bki)}")


# --- Alıştırma 2: Esnek ortalama ---
def ortalama(*sayilar):
    """Verilen sayıların ortalamasını döndürür; sayı yoksa None."""
    if not sayilar:
        return None
    return sum(sayilar) / len(sayilar)


print(ortalama(10, 20, 30))
print(ortalama())


# --- Alıştırma 3: Metin araçları ---
def metin_analizi(metin):
    """Bir metin hakkında temel istatistikleri sözlük olarak döndürür."""
    kelimeler = metin.split()
    return {
        "karakter": len(metin),
        "kelime": len(kelimeler),
        "en_uzun": max(kelimeler, key=len) if kelimeler else None,
        "ters": metin[::-1],
    }


print(metin_analizi("Fonksiyonlar programların yapı taşlarıdır"))


# --- Alıştırma 4: Minyatür grafı genişletmek ---
def kucult(durum):
    """Metni küçük harfe çevirir."""
    return {"metin": durum["metin"].lower()}


def ajan_ara(durum):
    """Metinde 'ajan' kelimesinin geçip geçmediğini kaydeder."""
    return {"ajan_var_mi": "ajan" in durum["metin"]}


def calistir(adimlar, baslangic_durumu):
    durum = dict(baslangic_durumu)
    for adim in adimlar:
        durum.update(adim(durum))
    return durum


print(calistir([kucult, ajan_ara], {"metin": "Bir AJAN araç kullanır"}))
