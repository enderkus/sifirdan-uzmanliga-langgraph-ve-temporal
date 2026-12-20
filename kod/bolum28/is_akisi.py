"""İade talebinin Temporal workflow'u: grafı çalıştırır, insan onayını bekler, süreyi denetler."""
import asyncio
from datetime import timedelta

from temporalio import workflow
from temporalio.langgraph import graph

with workflow.unsafe.imports_passed_through():
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.types import Command

    from paylasilan import IadeSonucu, IadeTalebi, TalepDurumu


@workflow.defn
class IadeAkisi:
    def __init__(self) -> None:
        self.asama = "inceleniyor"
        self.soru: str | None = None
        self.cevap: str | None = None

    @workflow.query
    def durum(self) -> TalepDurumu:
        return TalepDurumu(self.asama, self.soru)

    @workflow.update
    def karar_ver(self, cevap: str) -> str:
        self.cevap = cevap.strip().lower()
        return f"Karar kaydedildi: {self.cevap}"

    @karar_ver.validator
    def karari_dogrula(self, cevap: str) -> None:
        if self.asama != "onay_bekliyor":
            raise ValueError("Bu talep şu anda onay beklemiyor.")
        if cevap.strip().lower() not in ("evet", "hayır"):
            raise ValueError("Karar 'evet' ya da 'hayır' olmalı.")

    async def karar_bekle(self, sure_sn: float) -> str:
        """Yetkilinin kararını bekler; süre dolarsa "zaman aşımı" döndürür."""
        try:
            await workflow.wait_condition(lambda: self.cevap is not None, timeout=timedelta(seconds=sure_sn))
        except asyncio.TimeoutError:
            return "zaman aşımı"
        return self.cevap

    @workflow.run
    async def run(self, talep: IadeTalebi) -> IadeSonucu:
        ajan = graph("iade").compile(checkpointer=InMemorySaver())
        yapilandirma = {"configurable": {"thread_id": workflow.info().workflow_id}}
        sonuc = await ajan.ainvoke({
            "talep_no": workflow.info().workflow_id,
            "musteri": talep.musteri,
            "musteri_mesaji": talep.mesaj,
            "bugun": workflow.now().date().isoformat(),        # belirlenimci "bugün"
        }, yapilandirma)

        while "__interrupt__" in sonuc:                         # graf bir yetkili kararı bekliyor
            self.asama, self.soru, self.cevap = "onay_bekliyor", sonuc["__interrupt__"][0].value, None
            cevap = await self.karar_bekle(talep.onay_suresi_sn)
            self.asama, self.soru = "inceleniyor", None
            sonuc = await ajan.ainvoke(Command(resume=cevap), yapilandirma)

        self.asama = "tamamlandi"
        return IadeSonucu(karar=sonuc["karar"], karar_nedeni=sonuc["karar_nedeni"],
                          musteri_yaniti=sonuc["musteri_yaniti"], iade_no=sonuc.get("iade_no"))
# kontrol: atla
