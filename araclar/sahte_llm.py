"""Örnekleri gerçek bir dil modeline bağlanmadan çalıştırmak için önyükleyici.

Kullanım:
    python araclar/sahte_llm.py <yanitlar.sahte.py> <calistirilacak_betik.py> [argümanlar...]

`<yanitlar.sahte.py>` dosyası bir `YANITLAR` listesi tanımlar. Listede `AIMessage`
nesneleri (ya da düz metinler) bulunur; yapısal çıktı isteyen çağrılar için
Pydantic nesneleri veya sözlükler de olabilir. Betikte oluşturulan her
`ChatAnthropic` örneği bu listeyi sırayla, ortak bir kuyruktan tüketir.

Böylece kitaptaki kod hiç değiştirilmeden, deterministik (her seferinde aynı)
yanıtlarla test edilebilir.
"""

from __future__ import annotations

import runpy
import sys
from typing import Any

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.runnables import RunnableLambda

if len(sys.argv) < 3:
    sys.exit("kullanım: sahte_llm.py <yanitlar.sahte.py> <betik.py> [arg...]")

_yanit_dosyasi, _betik = sys.argv[1], sys.argv[2]
_YANITLAR = list(runpy.run_path(_yanit_dosyasi)["YANITLAR"])


class _Kuyruk:
    """Bütün sahte model örneklerinin paylaştığı yanıt kuyruğu."""

    def __init__(self, ogeler: list[Any]) -> None:
        self._ogeler = list(ogeler)

    def __iter__(self) -> "_Kuyruk":
        return self

    def __next__(self) -> Any:
        if not self._ogeler:
            raise RuntimeError(
                "Sahte modelin hazır yanıtları bitti: .sahte.py dosyasına yanıt ekleyin."
            )
        return self._ogeler.pop(0)


_KUYRUK = _Kuyruk(_YANITLAR)


class SahteClaude(GenericFakeChatModel):
    """ChatAnthropic yerine geçen, hazır yanıtlar döndüren model."""

    model: str = "sahte-claude"
    max_tokens: int | None = None

    def __init__(self, **kwargs: Any) -> None:
        bilinen = {k: kwargs[k] for k in ("model", "max_tokens") if k in kwargs}
        super().__init__(messages=_KUYRUK, **bilinen)

    def bind_tools(self, tools: Any, **kwargs: Any) -> "SahteClaude":  # noqa: D401
        return self

    def with_structured_output(self, schema: Any, **kwargs: Any):  # noqa: ANN201
        return RunnableLambda(lambda _girdi: next(_KUYRUK))


import langchain_anthropic  # noqa: E402
import langchain_anthropic.chat_models as _cm  # noqa: E402

langchain_anthropic.ChatAnthropic = SahteClaude  # type: ignore[misc]
_cm.ChatAnthropic = SahteClaude  # type: ignore[misc]

import os  # noqa: E402

sys.argv = [_betik, *sys.argv[3:]]
sys.path[0] = os.path.dirname(os.path.abspath(_betik))


def _calistir(betik: str) -> None:
    """Betiği __main__ olarak çalıştırır; hata olursa önyükleyici satırlarını gizler."""
    import traceback

    try:
        runpy.run_path(betik, run_name="__main__")
    except SystemExit:
        raise
    except BaseException as hata:  # noqa: BLE001
        iz = hata.__traceback__
        hedef = os.path.abspath(betik)
        while iz is not None and os.path.abspath(iz.tb_frame.f_code.co_filename) != hedef:
            iz = iz.tb_next
        traceback.print_exception(type(hata), hata, iz)
        sys.exit(1)


_calistir(_betik)
