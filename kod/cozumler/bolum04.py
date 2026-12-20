# Bölüm 4 — Alıştırma çözümleri

# --- Alıştırma 1: Not istatistikleri ---
notlar = [72, 85, 90, 64, 85, 100, 58]
print(f"En yüksek: {max(notlar)}, en düşük: {min(notlar)}")
print(f"Ortalama: {sum(notlar) / len(notlar):.2f}")
print(f"70 üstü: {[n for n in notlar if n > 70]}")
print(f"Farklı not sayısı: {len(set(notlar))}")

# --- Alıştırma 2: Telefon rehberi ---
rehber = {"Ali": "0555 111 22 33", "Ayşe": "0532 444 55 66", "Can": "0544 777 88 99"}
ad = input("Kimi arıyorsunuz? ")
print(rehber.get(ad, "Kayıt bulunamadı"))

# --- Alıştırma 3: Envanter ---
stok = {"kalem": 40, "defter": 15, "silgi": 0, "cetvel": 7}
print(f"Tükenenler: {[urun for urun, adet in stok.items() if adet == 0]}")
print(f"Azalanlar: {[urun for urun, adet in stok.items() if 0 < adet < 10]}")
print(f"Toplam adet: {sum(stok.values())}")
print(f"Yeni stok: {({urun: adet + 5 for urun, adet in stok.items()})}")

# --- Alıştırma 4: Sohbet özeti ---
sohbet = [
    {"rol": "kullanici", "icerik": "Merhaba! İstanbul'da hava nasıl?"},
    {"rol": "asistan", "icerik": "Hava durumu aracına bakıyorum..."},
    {"rol": "arac", "icerik": "18°C, parçalı bulutlu"},
    {"rol": "asistan", "icerik": "İstanbul'da hava 18°C ve parçalı bulutlu."},
    {"rol": "kullanici", "icerik": "Teşekkürler!"},
]
for sira, mesaj in enumerate(sohbet, start=1):
    print(f"{sira}. [{mesaj['rol'].upper()}] {mesaj['icerik']}")
uzunlar = [m for m in sohbet if len(m["icerik"]) > 20]
print(f"20 karakterden uzun mesaj sayısı: {len(uzunlar)}")
# kontrol: girdi: Ayşe
