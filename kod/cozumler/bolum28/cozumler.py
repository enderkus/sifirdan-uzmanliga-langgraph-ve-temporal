"""Bölüm 28 alıştırmalarının çözümleri (testleri test_cozumler.py içinde)."""
import re
from datetime import timedelta

from temporalio import activity, workflow

with workflow.unsafe.imports_passed_through():
    import veri
    from is_akisi import IadeAkisi
    from paylasilan import IadeSonucu, IadeTalebi
    from politika import politika_karari

# --- Alıştırma 1: VIP müşteriler ---
VIP_ONAY_SINIRI = 5000.0


def politika_karari_vip(kategori: str, siparis: dict | None, musteri: str, bugun: str,
                        vip: bool = False) -> tuple[str, str]:
    karar, neden = politika_karari(kategori, siparis, musteri, bugun)
    if vip and karar == "insan_onayi" and siparis["tutar"] <= VIP_ONAY_SINIRI:
        return "onay", "VIP müşteri; tutar VIP otomatik onay sınırının altında."
    return karar, neden


# --- Alıştırma 2: Yetkiliye hatırlatma ---
@activity.defn
async def yetkiliye_hatirlat(talep_no: str) -> None:
    veri.eposta_gonder("Yetkili", f"{talep_no} numaralı iade talebi kararınızı bekliyor.")


@workflow.defn
class HatirlatmaliIadeAkisi(IadeAkisi):
    async def karar_bekle(self, sure_sn: float) -> str:
        cevap = await super().karar_bekle(sure_sn / 2)              # sürenin ilk yarısı
        if cevap != "zaman aşımı":
            return cevap
        await workflow.execute_activity(yetkiliye_hatirlat, workflow.info().workflow_id,
                                        start_to_close_timeout=timedelta(seconds=10))
        return await super().karar_bekle(sure_sn / 2)               # ikinci yarı

    @workflow.run
    async def run(self, talep: IadeTalebi) -> IadeSonucu:
        return await super().run(talep)


# --- Alıştırma 3: Yanıt denetçisi ---
INGILIZCE_KELIMELER = {"the", "your", "you", "we", "will", "regarding", "request", "please", "thank", "and"}


def yanit_sorunlari(yanit: str, musteri: str) -> list[str]:
    """Boş liste: yanıt gönderilebilir. Değilse, bulunan sorunlar."""
    sorunlar = []
    if f"Sayın {musteri}" not in yanit:
        sorunlar.append("hitap eksik")
    if "Müşteri Hizmetleri" not in yanit:
        sorunlar.append("imza eksik")
    kelimeler = re.findall(r"[a-zA-ZçğıöşüÇĞİÖŞÜ]+", yanit.lower())
    ingilizce = [k for k in kelimeler if k in INGILIZCE_KELIMELER]
    if len(ingilizce) >= 2:
        sorunlar.append(f"İngilizce kelimeler: {', '.join(ingilizce)}")
    if re.search(r"[a-zçğıöşü][A-Z]", yanit):                     # "süreciRegarding" gibi yapışık kelimeler
        sorunlar.append("bozuk kelime birleşimi")
    if len(kelimeler) > 120:
        sorunlar.append("çok uzun")
    return sorunlar
# kontrol: atla
