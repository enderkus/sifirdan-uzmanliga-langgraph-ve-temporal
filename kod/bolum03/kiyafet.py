sicaklik = float(input("Bugün hava kaç derece? "))

if sicaklik >= 30:
    print("Çok sıcak! İnce giyinin ve bol su için.")
elif sicaklik >= 20:
    print("Hava güzel, tişört yeterli.")
elif sicaklik >= 10:
    print("Serin, yanınıza bir ceket alın.")
else:
    print("Soğuk! Mont, atkı, bere...")

print("İyi günler!")
# kontrol: girdi: 14
