"""input() ile okunan değerleri ekrana da yazan önyükleyici.

Terminalde kullanıcının yazdığı metin ekranda görünür, ama yakalanan çıktıda
görünmez. Kitapta okurun göreceği ekranın aynısını göstermek için input()'u
yazılan değeri yankılayan bir sürümle değiştiririz.
"""

import builtins
import os
import runpy
import sys


def _input(istem: object = "") -> str:
    sys.stdout.write(str(istem))
    sys.stdout.flush()
    satir = sys.stdin.readline()
    if not satir:
        raise EOFError
    satir = satir.rstrip("\n")
    sys.stdout.write(satir + "\n")
    return satir


builtins.input = _input
betik = sys.argv[1]
sys.argv = sys.argv[1:]
sys.path[0] = os.path.dirname(os.path.abspath(betik))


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


_calistir(betik)
