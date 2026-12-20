def ortalama(sayilar: list[float]) -> float:
    """Sayıların ortalamasını döndürür."""
    return sum(sayilar) / len(sayilar)


def kullanici_bul(kullanici_id: int) -> str | None:
    """Kullanıcının adını döndürür; bulunamazsa None."""
    kullanicilar = {1: "Ayşe", 2: "Mehmet"}
    return kullanicilar.get(kullanici_id)


print(ortalama([80.0, 90.5, 70.0]))
print(kullanici_bul(1))
print(kullanici_bul(99))

# Tip ipuçları çalışma anında ZORLANMAZ. Bu satır "yanlış" ama Python itiraz etmez:
print(kullanici_bul("1"))
print(ortalama.__annotations__)
