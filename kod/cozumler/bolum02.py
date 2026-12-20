# Bölüm 2 — Alıştırma çözümleri

# --- Alıştırma 1: Sıcaklık çevirici ---
celsius = float(input("Sıcaklık (°C): "))
fahrenheit = celsius * 9 / 5 + 32
print(f"{celsius:.1f} °C = {fahrenheit:.1f} °F")

# --- Alıştırma 2: Saniye çözümleyici ---
toplam_saniye = int(input("Saniye: "))
saat = toplam_saniye // 3600
kalan = toplam_saniye % 3600
dakika = kalan // 60
saniye = kalan % 60
print(f"{saat} saat {dakika} dakika {saniye} saniye")

# --- Alıştırma 3: Ad düzeltici ---
ad = input("Adınız: ").strip().capitalize()
soyad = input("Soyadınız: ").strip().upper()
print(f"{ad} {soyad}")

# --- Alıştırma 4: Tahmin et ---
print(17 // 5)            # 3
print(17 % 5)             # 2
print("3" * 3)            # 333  (metin tekrarı)
print(int("3") * 3)       # 9    (sayı çarpımı)
print(len("Merhaba Dünya"))  # 13 (boşluk da bir karakterdir)
print("python"[-2])       # o
# kontrol: girdi: 36.6\n5000\n  aHMET  \n  yılmaz
