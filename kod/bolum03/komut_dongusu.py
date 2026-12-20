# Kullanıcı "çıkış" diyene kadar komutları işleyen küçük bir asistan.

alisveris_sepeti = 0

print("Komutlar: ekle, çıkar, sepet, çıkış")

while True:
    komut = input("> ").strip().lower()

    match komut:
        case "ekle":
            alisveris_sepeti += 1
            print("Sepete bir ürün eklendi.")
        case "çıkar":
            if alisveris_sepeti > 0:
                alisveris_sepeti -= 1
                print("Sepetten bir ürün çıkarıldı.")
            else:
                print("Sepet zaten boş.")
        case "sepet":
            print(f"Sepette {alisveris_sepeti} ürün var.")
        case "çıkış":
            print("Görüşmek üzere!")
            break
        case _:
            print(f"'{komut}' komutunu anlamadım.")
# kontrol: girdi: ekle\nekle\nsepet\nçıkar\nuç\nçıkış
