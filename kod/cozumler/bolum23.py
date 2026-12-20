# Bölüm 23 — Alıştırma çözümleri
import asyncio
from datetime import timedelta

from temporalio import activity, workflow
from temporalio.client import Client
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError, ApplicationError
from temporalio.worker import Worker

KUYRUK = "bolum23-cozum"
DENEMELER: dict[str, int] = {}          # activity'ler worker sürecinde çalışır; sayaç orada tutulur


# --- Alıştırma 1: Toplam süre sınırı ---
@activity.defn
async def hep_basarisiz() -> str:
    DENEMELER["hep_basarisiz"] = activity.info().attempt
    raise ConnectionError("servis kapalı")


# --- Alıştırma 2: Hata türüyle kalıcılık ---
@activity.defn
async def banka_istegi() -> str:
    DENEMELER["banka_istegi"] = activity.info().attempt
    raise ConnectionError("banka servisi yanıt vermiyor")


# --- Alıştırma 3: İndirme simülasyonu ---
INDIRILEN_PARCALAR: list[int] = []
COKME_NOKTALARI = {1: 7, 2: 15}          # deneme -> çökeceği parça


@activity.defn
async def dosya_indir(parca_sayisi: int) -> str:
    info = activity.info()
    baslangic = info.heartbeat_details[0] + 1 if info.heartbeat_details else 1
    for parca in range(baslangic, parca_sayisi + 1):
        await asyncio.sleep(0.05)
        if COKME_NOKTALARI.get(info.attempt) == parca:
            raise ConnectionError(f"{parca}. parçada bağlantı koptu")
        INDIRILEN_PARCALAR.append(parca)
        activity.heartbeat(parca)
    return f"{info.attempt}. denemede tamamlandı"


# --- Alıştırma 4: Hız sınırı taklidi ---
class SahteAPIHatasi(Exception):
    def __init__(self, status_code: int):
        super().__init__(f"HTTP {status_code}")
        self.status_code = status_code


KALICI = {400, 401, 403, 404, 413, 422}


@activity.defn
async def sahte_llm(durum_kodu: int) -> str:
    deneme = activity.info().attempt
    try:
        if deneme <= 2:
            raise SahteAPIHatasi(durum_kodu)
        return f"cevap ({deneme}. denemede)"
    except SahteAPIHatasi as hata:
        if hata.status_code in KALICI:
            raise ApplicationError(str(hata), type="LLMIstekHatasi", non_retryable=True) from hata
        raise


@workflow.defn
class CozumAkisi:
    @workflow.run
    async def run(self) -> list[str]:
        sonuclar = []
        try:
            await workflow.execute_activity(hep_basarisiz, schedule_to_close_timeout=timedelta(seconds=10))
        except ActivityError as hata:
            # Bir sonraki deneme toplam süreyi aşacağı için Temporal beklemeden vazgeçer ve
            # bir TimeoutError değil, SON denemenin hatasını iletir.
            sonuclar.append(f"1) neden: {type(hata.cause).__name__} ({hata.cause})")
        try:
            await workflow.execute_activity(
                banka_istegi, start_to_close_timeout=timedelta(seconds=5),
                retry_policy=RetryPolicy(maximum_attempts=3, non_retryable_error_types=["ConnectionError"]))
        except ActivityError as hata:
            sonuclar.append(f"2) yeniden denenmedi: {hata.cause}")
        sonuclar.append("3) " + await workflow.execute_activity(
            dosya_indir, 20, start_to_close_timeout=timedelta(minutes=1),
            heartbeat_timeout=timedelta(seconds=2), retry_policy=RetryPolicy(initial_interval=timedelta(seconds=1))))
        for kod in (429, 401):
            try:
                cevap = await workflow.execute_activity(
                    sahte_llm, kod, start_to_close_timeout=timedelta(seconds=5),
                    retry_policy=RetryPolicy(initial_interval=timedelta(seconds=1), maximum_attempts=5))
                sonuclar.append(f"4) {kod}: {cevap}")
            except ActivityError as hata:
                sonuclar.append(f"4) {kod}: hemen bırakıldı ({hata.cause})")
        return sonuclar


async def main():
    client = await Client.connect("localhost:7233")
    async with Worker(client, task_queue=KUYRUK, workflows=[CozumAkisi],
                      activities=[hep_basarisiz, banka_istegi, dosya_indir, sahte_llm]):
        for satir in await client.execute_workflow(CozumAkisi.run, id="bolum23-cozum", task_queue=KUYRUK):
            print(satir)
    print(f"1) deneme sayısı: {DENEMELER['hep_basarisiz']} (1+2+4 sn bekleme 10 sn'ye sığdı)")
    print(f"2) deneme sayısı: {DENEMELER['banka_istegi']}")
    print(f"3) her parça bir kez indirildi mi? {sorted(INDIRILEN_PARCALAR) == list(range(1, 21))}")


if __name__ == "__main__":
    asyncio.run(main())
# kontrol: temporal
