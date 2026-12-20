gizli_sayi = 37          # 6. bölümde bunu rastgele seçmeyi öğreneceğiz
deneme_sayisi = 0
bulundu = False

print("1 ile 100 arasında bir sayı tuttum. Bakalım bulabilecek misiniz?")

while not bulundu:
    tahmin = int(input("Tahmininiz: "))
    deneme_sayisi += 1

    if tahmin < gizli_sayi:
        print("Daha büyük bir sayı söyleyin.")
    elif tahmin > gizli_sayi:
        print("Daha küçük bir sayı söyleyin.")
    else:
        bulundu = True

print(f"Tebrikler! {deneme_sayisi} denemede buldunuz.")
# kontrol: girdi: 50\n25\n37
