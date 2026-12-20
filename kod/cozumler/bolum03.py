# Bölüm 3 — Alıştırma çözümleri

# --- Alıştırma 1: Not hesaplayıcı ---
puan = int(input("Puan: "))
if puan < 0 or puan > 100:
    print("Geçersiz puan")
elif puan >= 90:
    print("AA")
elif puan >= 80:
    print("BA")
elif puan >= 70:
    print("BB")
elif puan >= 60:
    print("CB")
elif puan >= 50:
    print("CC")
else:
    print("FF")

# --- Alıştırma 2: FizzBuzz ---
# "Hem 3'e hem 5'e bölünme" durumu en dar koşuldur; en başta kontrol edilmeli.
for sayi in range(1, 21):
    if sayi % 15 == 0:
        print("FizzBuzz")
    elif sayi % 3 == 0:
        print("Fizz")
    elif sayi % 5 == 0:
        print("Buzz")
    else:
        print(sayi)

# --- Alıştırma 3: Şifre denemesi ---
dogru_sifre = "python123"
giris_basarili = False
for deneme in range(3):
    sifre = input("Şifre: ")
    if sifre == dogru_sifre:
        giris_basarili = True
        break
    print(f"Yanlış şifre. Kalan hak: {2 - deneme}")

if giris_basarili:
    print("Hoş geldiniz!")
else:
    print("Hesabınız kilitlendi.")

# --- Alıştırma 4: Rakam toplamı ---
sayi_metni = input("Bir sayı: ")
rakam_toplami = 0
for rakam in sayi_metni:
    rakam_toplami += int(rakam)
print(f"Rakamların toplamı: {rakam_toplami}")
# kontrol: girdi: 85\nsifre\npython123\n4096
