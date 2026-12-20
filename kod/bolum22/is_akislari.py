"""Workflow: siparişin adımlarını ve sırasını tarif eder."""
from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from aktiviteler import kargoya_ver, karttan_cek, stok_ayir
    from paylasilan import Siparis, SiparisSonucu


@workflow.defn
class SiparisAkisi:
    @workflow.run
    async def run(self, siparis: Siparis) -> SiparisSonucu:
        workflow.logger.info("Sipariş işleniyor: %s", siparis.siparis_no)
        zaman_asimi = timedelta(seconds=5)

        odeme_kodu = await workflow.execute_activity(karttan_cek, siparis, start_to_close_timeout=zaman_asimi)
        await workflow.execute_activity(stok_ayir, siparis, start_to_close_timeout=zaman_asimi)
        takip_no = await workflow.execute_activity(kargoya_ver, siparis, start_to_close_timeout=zaman_asimi)

        return SiparisSonucu(siparis.siparis_no, odeme_kodu, takip_no)
