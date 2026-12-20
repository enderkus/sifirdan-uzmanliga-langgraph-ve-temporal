def geri_say(baslangic):
    """Başlangıçtan 1'e kadar geri sayan bir üreteç."""
    print("  (geri sayım başladı)")
    while baslangic > 0:
        yield baslangic
        baslangic -= 1
    print("  (geri sayım bitti)")


sayac = geri_say(3)
print(type(sayac))
print(next(sayac))
print(next(sayac))
print("Arada başka işler yapabiliriz...")
print(next(sayac))
try:
    next(sayac)
except StopIteration:
    print("Üreteç tükendi.")

print("for ile:")
for sayi in geri_say(2):
    print(sayi)


def sonsuz_kimlik(onek):
    """Hiç bitmeyen bir kimlik üreteci: S-1, S-2, S-3, ..."""
    numara = 1
    while True:
        yield f"{onek}-{numara}"
        numara += 1


kimlikler = sonsuz_kimlik("S")
print([next(kimlikler) for _ in range(4)])
