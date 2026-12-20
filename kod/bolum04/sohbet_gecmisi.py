# Bir yapay zekâ asistanıyla yapılmış bir sohbetin kaydı.
# Her mesaj bir sözlük; sohbetin tamamı bu sözlüklerden oluşan bir liste.
sohbet = [
    {"rol": "kullanici", "icerik": "Merhaba! İstanbul'da hava nasıl?"},
    {"rol": "asistan", "icerik": "Hava durumu aracına bakıyorum...",
     "arac_cagrisi": {"ad": "hava_durumu", "argumanlar": {"sehir": "İstanbul"}}},
    {"rol": "arac", "icerik": "18°C, parçalı bulutlu"},
    {"rol": "asistan", "icerik": "İstanbul'da hava 18°C ve parçalı bulutlu."},
    {"rol": "kullanici", "icerik": "Teşekkürler!"},
]

# Kaç mesaj var, kim kaç mesaj yazmış?
print(f"Toplam mesaj: {len(sohbet)}")
rol_sayilari = {}
for mesaj in sohbet:
    rol = mesaj["rol"]
    rol_sayilari[rol] = rol_sayilari.get(rol, 0) + 1
print(f"Rollere göre: {rol_sayilari}")

# Asistan hangi araçları çağırmış?
for mesaj in sohbet:
    if "arac_cagrisi" in mesaj:
        cagri = mesaj["arac_cagrisi"]
        print(f"Araç çağrısı: {cagri['ad']}({cagri['argumanlar']})")

# Yalnızca kullanıcının yazdıklarını al
kullanici_mesajlari = [m["icerik"] for m in sohbet if m["rol"] == "kullanici"]
print(f"Kullanıcı mesajları: {kullanici_mesajlari}")

# Son mesaj kimden?
son_mesaj = sohbet[-1]
print(f"Son mesaj: {son_mesaj['rol']} -> {son_mesaj['icerik']}")

# Sohbete yeni bir mesaj ekle
sohbet.append({"rol": "asistan", "icerik": "Rica ederim, iyi günler!"})
print(f"Yeni mesajdan sonra toplam: {len(sohbet)}")
