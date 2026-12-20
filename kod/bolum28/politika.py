"""İade politikası: saf, belirlenimci Python. Dil modeli burada karar vermez."""
from datetime import date

IADE_SURESI_GUN = 14
OTOMATIK_ONAY_SINIRI = 1000.0


def politika_karari(kategori: str, siparis: dict | None, musteri: str, bugun: str) -> tuple[str, str]:
    """(karar, gerekçe) döndürür. karar: "onay", "insan_onayi", "ret" ya da "yonlendir"."""
    if kategori != "iade":
        return "yonlendir", "Talep iade dışı bir konu; müşteri hizmetleri ekibine aktarıldı."
    if siparis is None:
        return "ret", "Mesajda geçerli bir sipariş numarası bulunamadı."
    if siparis["musteri"] != musteri:
        return "ret", "Sipariş, talebi gönderen müşteriye ait değil."
    if siparis["teslim_tarihi"] is None:
        return "ret", "Sipariş henüz teslim edilmemiş."
    gecen = (date.fromisoformat(bugun) - date.fromisoformat(siparis["teslim_tarihi"])).days
    if gecen > IADE_SURESI_GUN:
        return "ret", f"Teslimattan bu yana {gecen} gün geçmiş; iade süresi {IADE_SURESI_GUN} gün."
    if siparis["tutar"] <= OTOMATIK_ONAY_SINIRI:
        return "onay", "Tutar otomatik onay sınırının altında."
    return "insan_onayi", f"Tutar ({siparis['tutar']:.0f} TL) otomatik onay sınırını aşıyor."
# kontrol: atla
