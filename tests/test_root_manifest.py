"""Części systemowe (tools/root) instaluje revo-aktualizator tylko wtedy, gdy zgadzają się z podpisanym MANIFEST.
Ten test przypomina o ponownym podpisaniu: bash tools/podpisz-root.sh"""
import hashlib
from pathlib import Path

R = Path(__file__).resolve().parents[1]


def test_manifest_aktualny():
    lines = (R / "tools/root/MANIFEST").read_text().splitlines()
    pliki = {l.split("  ", 1)[1]: l.split("  ", 1)[0] for l in lines}
    biezace = sorted(str(p.relative_to(R)) for p in (R / "tools/root").iterdir() if p.is_file() and not p.name.startswith("MANIFEST"))
    assert sorted(k for k in pliki if k.startswith("tools/root/")) == biezace, "nowy plik w tools/root – podpisz: bash tools/podpisz-root.sh"
    for path, h in pliki.items():
        assert hashlib.sha256((R / path).read_bytes()).hexdigest() == h, f"{path} zmieniony – podpisz: bash tools/podpisz-root.sh"
    assert (R / "tools/root/MANIFEST.sig").exists()
