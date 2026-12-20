# Bir listedeki ilk asal sayıyı bulan program.
# Asal sayı: 1'den büyük olan ve yalnızca 1'e ve kendisine bölünebilen sayı.

sayilar = [8, 15, 21, 23, 30, 31]

for sayi in sayilar:
    asal_mi = True
    for bolen in range(2, sayi):
        if sayi % bolen == 0:
            asal_mi = False
            break            # bir bölen bulduk; aramaya devam etmenin anlamı yok

    if not asal_mi:
        print(f"{sayi} asal değil, geçiyorum.")
        continue             # döngünün başına dön, sıradaki sayıya geç

    print(f"İlk asal sayı: {sayi}")
    break                    # aradığımızı bulduk, dış döngüden çık
