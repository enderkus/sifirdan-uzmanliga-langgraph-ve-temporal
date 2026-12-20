metin = """Bir ajan düşünür. Ajan bir araç seçer, aracı çalıştırır ve
sonucu gözlemler. Sonuç yeterli değilse ajan yeniden düşünür. Yeterliyse
ajan cevabını verir."""

# 1) Metni temizleyip kelimelere ayır
temiz = metin.lower().replace(".", "").replace(",", "")
kelimeler = temiz.split()          # argümansız split() her türlü boşluktan böler

# 2) Her kelimenin kaç kez geçtiğini say
sayaclar = {}
for kelime in kelimeler:
    sayaclar[kelime] = sayaclar.get(kelime, 0) + 1

# 3) Sayaçları büyükten küçüğe sırala, en sık geçen 3 kelimeyi göster
siralanmis = sorted(sayaclar.items(), key=lambda cift: cift[1], reverse=True)

print(f"Toplam kelime: {len(kelimeler)}, farklı kelime: {len(sayaclar)}")
print("En sık geçenler:")
for kelime, adet in siralanmis[:3]:
    print(f"  {kelime:<10} {adet}")
