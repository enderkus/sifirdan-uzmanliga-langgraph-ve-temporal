"""Kitaptaki bütün örnekleri çalıştırıp denetleyen araç.

Kullanım:
    python araclar/kontrol.py                # her şeyi denetle
    python araclar/kontrol.py bolum12        # yolunda "bolum12" geçenleri denetle
    python araclar/kontrol.py --metin        # yalnızca metindeki >>> örneklerini denetle
    python araclar/kontrol.py --llm-url http://127.0.0.1:8083
                                             # dil modeli gerektiren örnekleri, Anthropic
                                             # Messages API uyumlu bir sunucuyla çalıştır

Dil modeli gerektiren örnekler (`# kontrol: llm`) şu sırayla bir model arar:
  1. --llm-url (ya da KITAP_LLM_URL ortam değişkeni): örnek kod hiç
     değiştirilmeden ANTHROPIC_BASE_URL ile bu sunucuya yönlendirilir.
  2. ANTHROPIC_API_KEY tanımlıysa ya da `ant auth login` yapılmışsa: gerçek Claude.
  3. Hiçbiri yoksa örnek atlanır (yanında .sahte.py dosyası varsa sahte modelle çalışır).

Langfuse gerektiren örnekler (`# kontrol: langfuse`), bağlantı bilgilerini
kod/bolum20/langfuse/.env dosyasından (yoksa LANGFUSE_* ortam değişkenlerinden) alır.
Sunucu çalışmıyorsa örnek atlanır; başlatmak için o klasörde `docker compose up -d --wait`.

Her örneğin çıktısı kod/_ciktilar/ altına kaydedilir; derleme betiği bu
çıktıları kitaba ekler. Böylece kitapta görünen her çıktı gerçekten üretilmiştir.
"""

from __future__ import annotations

import argparse
import doctest
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
KOD = KOK / "kod"
KAYNAK = KOK / "kaynak"
CIKTILAR = KOD / "_ciktilar"
LANGFUSE_KLASORU = KOD / "bolum20" / "langfuse"
PYTHON = sys.executable
SAHTE = KOK / "araclar" / "sahte_llm.py"
LLM_URL: str | None = None  # main() içinde ayarlanır


@dataclass
class Yonergeler:
    atla: bool = False
    girdi: str | None = None
    hata_beklenir: bool = False
    sahte_llm: bool = False
    llm: bool = False
    stderr: bool = False
    temporal: bool = False
    worker: str | None = None
    zaman: int = 90
    pytest: bool = False
    langfuse: bool = False
    gecici_klasor: bool = False
    ortam: dict[str, str] = field(default_factory=dict)


def yonergeleri_oku(dosya: Path) -> Yonergeler:
    y = Yonergeler()
    for satir in dosya.read_text(encoding="utf-8").splitlines():
        m = re.match(r"#\s*kontrol:\s*(.+)$", satir.strip())
        if not m:
            continue
        for parca in m.group(1).split(";"):
            parca = parca.strip()
            anahtar, _, deger = parca.partition(":")
            anahtar, deger = anahtar.strip(), deger.strip()
            if anahtar == "atla":
                y.atla = True
            elif anahtar == "girdi":
                y.girdi = deger.replace("\\n", "\n") + "\n"
            elif anahtar == "hata-beklenir":
                y.hata_beklenir = True
            elif anahtar == "sahte-llm":
                y.sahte_llm = True
            elif anahtar == "llm":
                y.llm = True
            elif anahtar == "stderr":
                y.stderr = True
            elif anahtar == "temporal":
                y.temporal = True
            elif anahtar == "worker":
                y.worker = deger
            elif anahtar == "zaman":
                y.zaman = int(deger)
            elif anahtar == "pytest":
                y.pytest = True
            elif anahtar == "langfuse":
                y.langfuse = True
            elif anahtar == "gecici-klasor":
                y.gecici_klasor = True
            elif anahtar == "ortam":
                k, _, v = deger.partition("=")
                y.ortam[k.strip()] = v.strip()
            else:
                raise ValueError(f"{dosya}: bilinmeyen yönerge {parca!r}")
    return y


def temizle(metin: str, klasor: Path | None = None) -> str:
    """Çıktıdaki makineye özgü yolları gizler."""
    site = str(Path(PYTHON).resolve().parent.parent / "lib")
    yerine = [(str(klasor) + os.sep, "")] if klasor else []
    yerine += [
        (str(KOD) + os.sep, ""),
        (str(KOK) + os.sep, ""),
        (site, ".venv/lib"),
        (str(Path.home()), "~"),
    ]
    yerine.insert(0, (str(Path(sys.base_prefix) / "lib"), ".../lib"))
    for eski, yeni in yerine:
        metin = metin.replace(eski, yeni)
    metin = re.sub(r"\x1b\[[0-9;]*m", "", metin)               # renk kodları
    metin = re.sub(r" in \d+\.\d+s\b", " in N.NNs", metin)        # pytest süresi
    metin = re.sub(r"0x[0-9a-f]{6,}", "0x...", metin)
    # Çok uzun günlük satırlarını (ör. Temporal çekirdeğinin uyarıları) kitap için kısalt
    return "\n".join(s if len(s) <= 400 else s[:240] + " …(satır kısaltıldı)" for s in metin.split("\n"))


def port_acik_mi(port: int = 7233) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


_SUNUCU: subprocess.Popen | None = None


def temporal_sunucusunu_hazirla() -> None:
    global _SUNUCU
    if port_acik_mi():
        return
    cli = os.environ.get("TEMPORAL_CLI") or shutil.which("temporal")
    if cli:
        komut = [cli, "server", "start-dev", "--log-level", "error", "--headless"]
    else:
        komut = [PYTHON, str(KOK / "araclar" / "temporal_sunucu.py")]
    print("  (Temporal geliştirme sunucusu başlatılıyor...)")
    _SUNUCU = subprocess.Popen(
        komut, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True
    )
    for _ in range(120):
        if port_acik_mi():
            time.sleep(1.0)
            return
        time.sleep(0.5)
    raise RuntimeError("Temporal sunucusu başlatılamadı")


def langfuse_ortami() -> dict[str, str] | None:
    """Çalışan bir Langfuse sunucusunun bağlantı bilgileri; sunucu yoksa None."""
    env = LANGFUSE_KLASORU / ".env"
    if env.exists():
        degerler = dict(
            satir.split("=", 1)
            for satir in env.read_text(encoding="utf-8").splitlines()
            if "=" in satir and not satir.startswith("#")
        )
        bilgi = {
            "LANGFUSE_PUBLIC_KEY": degerler["LANGFUSE_INIT_PROJECT_PUBLIC_KEY"],
            "LANGFUSE_SECRET_KEY": degerler["LANGFUSE_INIT_PROJECT_SECRET_KEY"],
            "LANGFUSE_BASE_URL": "http://localhost:3000",
        }
    elif os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY"):
        bilgi = {
            "LANGFUSE_PUBLIC_KEY": os.environ["LANGFUSE_PUBLIC_KEY"],
            "LANGFUSE_SECRET_KEY": os.environ["LANGFUSE_SECRET_KEY"],
            "LANGFUSE_BASE_URL": os.environ.get("LANGFUSE_BASE_URL", "http://localhost:3000"),
        }
    else:
        return None
    try:
        urllib.request.urlopen(bilgi["LANGFUSE_BASE_URL"] + "/api/public/health", timeout=3)
    except OSError:
        return None
    return bilgi


def komut_olustur(dosya: Path, y: Yonergeler, gercek: bool) -> list[str]:
    if y.pytest:
        return [PYTHON, "-m", "pytest", "-q", "-p", "no:cacheprovider", dosya.name]
    sahte_dosya = dosya.with_name(dosya.stem + ".sahte.py")
    sahte_kullan = y.sahte_llm or (y.llm and not llm_var() and sahte_dosya.exists())
    if sahte_kullan and not gercek:
        if not sahte_dosya.exists():
            raise FileNotFoundError(f"{sahte_dosya} bulunamadı")
        return [PYTHON, str(SAHTE), str(sahte_dosya), dosya.name]
    if y.girdi is not None:
        return [PYTHON, str(KOK / "araclar" / "yanki.py"), dosya.name]
    return [PYTHON, str(dosya) if y.gecici_klasor else dosya.name]


def llm_var() -> bool:
    """Dil modeli gerektiren örnekler için bir model erişimi var mı?"""
    if LLM_URL or os.environ.get("ANTHROPIC_API_KEY"):
        return True
    ant = shutil.which("ant")
    if ant:
        durum = subprocess.run([ant, "auth", "status"], capture_output=True, text=True)
        return "(active) *" in durum.stdout
    return False


def ortam_olustur(dosya: Path, y: Yonergeler) -> dict[str, str]:
    ortam = dict(os.environ)
    if y.llm and LLM_URL:
        ortam["ANTHROPIC_BASE_URL"] = LLM_URL
        ortam["ANTHROPIC_API_KEY"] = "yerel-test-anahtari"
    ortam["PYTHONPATH"] = str(dosya.parent)
    ortam["PYTHONIOENCODING"] = "utf-8"
    ortam["PYTHONDONTWRITEBYTECODE"] = "1"
    ortam["PYTHONUNBUFFERED"] = "1"          # çıktı sırası terminaldekiyle aynı olsun
    ortam["NO_COLOR"] = "1"
    ortam.setdefault("COLUMNS", "100")
    ortam.update(y.ortam)
    return ortam


def calistir(dosya: Path, gercek: bool) -> tuple[bool, str]:
    y = yonergeleri_oku(dosya)
    if not y.hata_beklenir:
        compile(dosya.read_text(encoding="utf-8"), str(dosya), "exec")
    if y.atla:
        return True, "atlandı (sözdizimi tamam)"
    sahte_var = dosya.with_name(dosya.stem + ".sahte.py").exists()
    if y.llm and not llm_var() and not sahte_var and not gercek:
        return True, "ATLANDI: dil modeli gerekiyor (--llm-url verin ya da ANTHROPIC_API_KEY tanımlayın)"
    if y.temporal:
        temporal_sunucusunu_hazirla()
    if y.langfuse:
        bilgi = langfuse_ortami()
        if bilgi is None:
            return True, (
                "ATLANDI: Langfuse sunucusu çalışmıyor "
                "(kod/bolum20/langfuse içinde: docker compose up -d --wait)"
            )
        y.ortam = {**bilgi, **y.ortam}

    isci: subprocess.Popen | None = None
    if y.worker:
        isci_dosya = dosya.parent / y.worker
        iy = yonergeleri_oku(isci_dosya)
        if iy.langfuse:
            iy.ortam = {**(langfuse_ortami() or {}), **iy.ortam}
        isci = subprocess.Popen(
            komut_olustur(isci_dosya, iy, gercek),
            cwd=isci_dosya.parent,
            env=ortam_olustur(isci_dosya, iy),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True,
        )
        time.sleep(3.0)
        if isci.poll() is not None:
            return False, "worker hemen kapandı:\n" + (isci.stdout.read() if isci.stdout else "")

    calisma_klasoru = Path(tempfile.mkdtemp(prefix="kitap-")) if y.gecici_klasor else dosya.parent
    try:
        sonuc = subprocess.run(
            komut_olustur(dosya, y, gercek),
            cwd=calisma_klasoru,
            env=ortam_olustur(dosya, y),
            input=y.girdi,
            capture_output=True,
            text=True,
            timeout=y.zaman,
        )
    except subprocess.TimeoutExpired as e:
        return False, f"zaman aşımı ({y.zaman} sn)\n{e.stdout or ''}\n{e.stderr or ''}"
    finally:
        if y.gecici_klasor:
            shutil.rmtree(calisma_klasoru, ignore_errors=True)
        if isci is not None:
            os.killpg(isci.pid, signal.SIGINT)
            try:
                isci.wait(timeout=15)
            except subprocess.TimeoutExpired:
                os.killpg(isci.pid, signal.SIGKILL)

    cikti = sonuc.stdout
    if sonuc.stderr and (y.hata_beklenir or y.stderr or sonuc.returncode != 0):
        cikti += sonuc.stderr
    cikti = temizle(cikti, dosya.parent)

    basarili = (sonuc.returncode != 0) if y.hata_beklenir else (sonuc.returncode == 0)
    if basarili:
        hedef = CIKTILAR / dosya.relative_to(KOD)
        hedef = hedef.with_name(hedef.name + ".txt")
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_text(cikti, encoding="utf-8")
    return basarili, cikti if not basarili else f"tamam ({len(cikti.splitlines())} satır çıktı)"


def metin_ornekleri(desen: str | None) -> int:
    """kaynak/*.md içindeki >>> örneklerini doctest ile denetler."""
    hata = 0
    ayirici = doctest.DocTestParser()
    for md in sorted(KAYNAK.glob("*.md")):
        if desen and desen not in md.name:
            continue
        metin = md.read_text(encoding="utf-8")
        metin = "\n".join("" if s.lstrip().startswith("```") else s for s in metin.splitlines())
        test = ayirici.get_doctest(metin, {"__name__": "__main__"}, md.name, str(md), 0)
        if not test.examples:
            continue
        kosucu = doctest.DocTestRunner(
            optionflags=doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE, verbose=False
        )
        eski_cwd = os.getcwd()
        os.chdir(CIKTILAR.parent / "_metin_alani")
        try:
            kosucu.run(test)
        finally:
            os.chdir(eski_cwd)
        s = kosucu.summarize(verbose=False)
        durum = "TAMAM" if s.failed == 0 else "HATA"
        print(f"[{durum}] {md.name}: {s.attempted} etkileşimli örnek, {s.failed} hata")
        hata += s.failed
    return hata


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("desen", nargs="?")
    ap.add_argument("--metin", action="store_true", help="yalnızca >>> örnekleri")
    ap.add_argument("--gercek", action="store_true", help="sahte model yerine gerçek Claude kullan")
    ap.add_argument("--llm-url", default=os.environ.get("KITAP_LLM_URL"),
                    help="Anthropic Messages API uyumlu sunucu (ör. http://127.0.0.1:8083)")
    a = ap.parse_args()
    global LLM_URL
    LLM_URL = a.llm_url

    (KOD / "_metin_alani").mkdir(parents=True, exist_ok=True)
    toplam_hata = metin_ornekleri(a.desen)
    if a.metin:
        return 1 if toplam_hata else 0

    dosyalar = sorted(
        p
        for p in KOD.rglob("*.py")
        if "_ciktilar" not in p.parts
        and "_metin_alani" not in p.parts
        and "__pycache__" not in p.parts
        and not p.name.endswith(".sahte.py")
        and p.name != "conftest.py"
        and (a.desen is None or a.desen in str(p.relative_to(KOD)))
    )
    basarisiz = []
    try:
        for d in dosyalar:
            bas = time.time()
            try:
                ok, mesaj = calistir(d, a.gercek)
            except Exception as e:  # noqa: BLE001
                ok, mesaj = False, f"{type(e).__name__}: {e}"
            sure = time.time() - bas
            print(f"[{'TAMAM' if ok else 'HATA '}] {d.relative_to(KOD)} ({sure:.1f} sn) {mesaj if ok else ''}")
            if not ok:
                print("        " + mesaj.replace("\n", "\n        "))
                basarisiz.append(d)
    finally:
        if _SUNUCU is not None:
            os.killpg(_SUNUCU.pid, signal.SIGTERM)
    print(f"\n{len(dosyalar)} dosya, {len(basarisiz)} hata, metin örneklerinde {toplam_hata} hata")
    return 1 if (basarisiz or toplam_hata) else 0


if __name__ == "__main__":
    sys.exit(main())
