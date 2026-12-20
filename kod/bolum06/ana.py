import hesaplar
from hesaplar import indirim_uygula

sepet_tutari = 1000

indirimli = indirim_uygula(sepet_tutari, 10)
son_tutar = hesaplar.kdv_ekle(indirimli)

print(f"Sepet: {sepet_tutari} TL")
print(f"%10 indirimle: {indirimli:.2f} TL")
print(f"KDV (%{hesaplar.KDV_ORANI * 100:.0f}) dahil: {son_tutar:.2f} TL")
print(f"hesaplar modülünün adı: {hesaplar.__name__}")
print(f"bu dosyanın adı: {__name__}")
