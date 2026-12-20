# Bir kafede hesap hesaplayan küçük bir program

kahve_fiyati = 85.0
kurabiye_fiyati = 45.5
kahve_adedi = 3
kurabiye_adedi = 2
kdv_orani = 0.10          # %10

ara_toplam = kahve_fiyati * kahve_adedi + kurabiye_fiyati * kurabiye_adedi
kdv = ara_toplam * kdv_orani
toplam = ara_toplam + kdv

print("--- HESAP ---")
print(f"Kahve    : {kahve_adedi} x {kahve_fiyati:.2f} TL")
print(f"Kurabiye : {kurabiye_adedi} x {kurabiye_fiyati:.2f} TL")
print(f"Ara toplam: {ara_toplam:.2f} TL")
print(f"KDV (%{kdv_orani * 100:.0f}): {kdv:.2f} TL")
print(f"TOPLAM   : {toplam:.2f} TL")

kisi_sayisi = 2
print(f"Kişi başı: {toplam / kisi_sayisi:.2f} TL")
