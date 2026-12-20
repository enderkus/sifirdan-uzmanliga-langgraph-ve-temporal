# Bölüm 6 — Alıştırma çözümleri
import json
import tempfile
from pathlib import Path

import saglik  # Alıştırma 2'nin modülü: kod/cozumler/saglik.py


# --- Alıştırma 1: Güvenli sayı girişi ---
def sayi_iste(soru):
    """Geçerli bir tam sayı girilene kadar sormaya devam eder."""
    while True:
        try:
            return int(input(soru))
        except ValueError:
            print("Lütfen geçerli bir sayı girin.")


yas = sayi_iste("Yaşınız: ")
print(f"Girilen yaş: {yas}")

# --- Alıştırma 2: Modüle ayırmak ---
bki = saglik.bki_hesapla(68, 1.72)
print(f"BKİ: {bki:.1f} ({saglik.bki_yorumla(bki)})")


# --- Alıştırma 3: Doğrulayan fonksiyon ---
def eposta_dogrula(adres):
    """Adres geçersizse ValueError fırlatır, geçerliyse adresi döndürür."""
    if adres.count("@") != 1:
        raise ValueError("Adreste tam olarak bir '@' olmalı")
    kullanici, alan = adres.split("@")
    if not kullanici or not alan:
        raise ValueError("'@' işaretinin iki yanında da metin olmalı")
    if "." not in alan:
        raise ValueError("Alan adında nokta olmalı")
    return adres


for adres in ["ayse@ornek.com", "ayse.ornek.com", "@ornek.com", "ayse@ornek", "a@b@c.com"]:
    try:
        eposta_dogrula(adres)
        print(f"{adres}: geçerli")
    except ValueError as hata:
        print(f"{adres}: geçersiz ({hata})")


# --- Alıştırma 4: Kalıcı sayaç ---
def calistirma_sayisini_artir(dosya):
    """Dosyadaki sayacı bir artırır, yeni değeri kaydedip döndürür."""
    try:
        sayac = json.loads(dosya.read_text(encoding="utf-8"))["sayac"]
    except FileNotFoundError:
        sayac = 0
    sayac += 1
    dosya.write_text(json.dumps({"sayac": sayac}), encoding="utf-8")
    return sayac


# Gerçek programda dosya Path("sayac.json") olurdu ve program her çalıştığında
# bir kez çağrılırdı. Burada üç çalıştırmayı geçici bir klasörde taklit ediyoruz.
with tempfile.TemporaryDirectory() as klasor:
    sayac_dosyasi = Path(klasor) / "sayac.json"
    for _ in range(3):
        print(f"Bu program {calistirma_sayisini_artir(sayac_dosyasi)}. kez çalıştırıldı.")
# kontrol: girdi: otuz\n30
