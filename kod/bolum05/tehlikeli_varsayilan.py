def gorev_ekle(gorev, liste=[]):      # DİKKAT: değiştirilebilir varsayılan değer!
    liste.append(gorev)
    return liste


print(gorev_ekle("süt al"))
print(gorev_ekle("fatura öde"))       # yepyeni bir liste bekliyoruz...


def gorev_ekle_dogru(gorev, liste=None):
    if liste is None:
        liste = []                    # her çağrıda yeni bir liste oluştur
    liste.append(gorev)
    return liste


print(gorev_ekle_dogru("süt al"))
print(gorev_ekle_dogru("fatura öde"))
