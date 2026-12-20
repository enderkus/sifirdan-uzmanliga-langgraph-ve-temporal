def kare_yazdir(sayi):
    print(sayi * sayi)        # sonucu ekrana yazar, ama geri vermez


def kare_hesapla(sayi):
    return sayi * sayi        # sonucu çağırana geri verir


sonuc1 = kare_yazdir(4)
sonuc2 = kare_hesapla(4)

print(f"sonuc1 = {sonuc1}")
print(f"sonuc2 = {sonuc2}")
print(f"sonuc2 + 1 = {sonuc2 + 1}")
