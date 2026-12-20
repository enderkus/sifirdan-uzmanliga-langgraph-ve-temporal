# Her "adım", bir durum sözlüğü alıp yalnızca DEĞİŞEN alanları döndüren bir fonksiyon.
# Bu, İkinci Kısım'da LangGraph ile kuracağımız yapının el yapımı bir minyatürü.


def temizle(durum):
    """Metnin başındaki-sonundaki boşlukları atar, tek satıra indirir."""
    temiz = " ".join(durum["metin"].split())
    return {"metin": temiz}


def kelimeleri_say(durum):
    """Metindeki kelime sayısını hesaplar."""
    return {"kelime_sayisi": len(durum["metin"].split())}


def ozetle(durum):
    """Metnin ilk birkaç kelimesinden kısa bir özet çıkarır."""
    kelimeler = durum["metin"].split()
    if durum["kelime_sayisi"] > 8:
        ozet = " ".join(kelimeler[:8]) + "..."
    else:
        ozet = durum["metin"]
    return {"ozet": ozet}


def calistir(adimlar, baslangic_durumu):
    """Adımları sırayla çalıştırır; her adımın döndürdüğünü duruma ekler."""
    durum = dict(baslangic_durumu)          # orijinali bozmamak için kopya
    for adim in adimlar:
        guncelleme = adim(durum)
        print(f"{adim.__name__:>15} -> {guncelleme}")
        durum.update(guncelleme)
    return durum


boru_hatti = [temizle, kelimeleri_say, ozetle]
girdi = {"metin": "   LangGraph,  yapay zekâ ajanlarını\n   adım adım ilerleyen birer graf olarak tarif etmenizi sağlar.  "}

son_durum = calistir(boru_hatti, girdi)
print()
print("Son durum:")
for anahtar, deger in son_durum.items():
    print(f"  {anahtar}: {deger!r}")
