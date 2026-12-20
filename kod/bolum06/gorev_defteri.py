import json
from pathlib import Path

DOSYA = Path("gorevler.json")


def gorevleri_yukle():
    """Görevleri dosyadan okur; dosya yoksa ya da bozuksa boş liste döndürür."""
    try:
        metin = DOSYA.read_text(encoding="utf-8")
        return json.loads(metin)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        print("Uyarı: görev dosyası bozuk, boş listeyle başlanıyor.")
        return []


def gorevleri_kaydet(gorevler):
    """Görevleri okunaklı JSON olarak dosyaya yazar."""
    metin = json.dumps(gorevler, ensure_ascii=False, indent=2)
    DOSYA.write_text(metin, encoding="utf-8")


def gorev_ekle(gorevler, baslik):
    """Listeye yeni bir görev ekler ve yeni listeyi döndürür."""
    yeni = {"id": len(gorevler) + 1, "baslik": baslik, "tamamlandi": False}
    return gorevler + [yeni]


def gorev_tamamla(gorevler, gorev_id):
    """Belirtilen görevi tamamlanmış olarak işaretler."""
    return [
        {**g, "tamamlandi": True} if g["id"] == gorev_id else g
        for g in gorevler
    ]


# Örneğin her çalıştırmada aynı sonucu vermesi için temiz başlıyoruz.
DOSYA.unlink(missing_ok=True)

gorevler = gorevleri_yukle()
print(f"Başlangıçta {len(gorevler)} görev var.")

gorevler = gorev_ekle(gorevler, "LangGraph bölümünü oku")
gorevler = gorev_ekle(gorevler, "Temporal'ı kur")
gorevler = gorev_tamamla(gorevler, 1)
gorevleri_kaydet(gorevler)

print("Dosyaya yazılan içerik:")
print(DOSYA.read_text(encoding="utf-8"))

yeniden_okunan = gorevleri_yukle()
bekleyenler = [g["baslik"] for g in yeniden_okunan if not g["tamamlandi"]]
print(f"Bekleyen görevler: {bekleyenler}")
