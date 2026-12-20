from contextlib import contextmanager


class VeritabaniBaglantisi:
    """Bağlantıyı açıp kapatan bir bağlam yöneticisi (taklit)."""

    def __init__(self, adres):
        self.adres = adres

    def __enter__(self):
        print(f"[{self.adres}] bağlantı açıldı")
        return self

    def __exit__(self, hata_tipi, hata, iz):
        print(f"[{self.adres}] bağlantı kapatıldı")
        return False              # hata varsa yutma, yukarı ilet

    def sorgula(self, sql):
        if "DROP" in sql:
            raise PermissionError("Bu sorguya izin yok")
        return f"'{sql}' için 3 satır"


with VeritabaniBaglantisi("db.ornek.com") as db:
    print(db.sorgula("SELECT * FROM siparisler"))

try:
    with VeritabaniBaglantisi("db.ornek.com") as db:
        db.sorgula("DROP TABLE siparisler")
        print("Bu satıra hiç ulaşılmaz.")
except PermissionError as hata:
    print(f"Hata yakalandı: {hata}")


@contextmanager
def bolum(baslik):
    """Bir işin başında ve sonunda başlık yazan basit bağlam yöneticisi."""
    print(f"=== {baslik} başlıyor ===")
    try:
        yield
    finally:
        print(f"=== {baslik} bitti ===")


with bolum("Rapor"):
    print("Rapor hazırlanıyor...")
