"""Validate that the portable archive contains the two Windows executables."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile

archive = Path("dist/FocusPlayer-Windows-x64.zip")
checksums = Path("dist/SHA256SUMS.txt")
expected = {"FocusPlayer.exe", "FocusPlayer-Foco.exe", "FocusPlayer.ico", "LEIA-ME.txt",
            "Ferramentas/Diagnostico-ControleApps.ps1", "Ferramentas/New-FocusAuditPolicy.ps1",
            "Ferramentas/APPLOCKER-AUDITORIA.md", "Ferramentas/Test-FocusAuditPolicy.ps1"}

assert archive.is_file() and archive.stat().st_size > 0, "Portable ZIP missing"
with ZipFile(archive) as bundle:
    assert bundle.testzip() is None, "Corrupt entry in portable ZIP"
    names = set(bundle.namelist())
    assert names == expected, f"Unexpected archive contents: {names ^ expected}"
    for name in ("FocusPlayer.exe", "FocusPlayer-Foco.exe"):
        data = bundle.read(name)
        assert len(data) > 2048 and data[:2] == b"MZ", f"{name} is not a valid PE candidate"
    audit = bundle.read("Ferramentas/New-FocusAuditPolicy.ps1").decode("utf-8")
    assert "EnforcementMode','AuditOnly" in audit, "AppLocker policy must be audit-only"
    # Reject a direct policy application statement, leaving ordinary documentation alone.
    import re
    assert re.search(r"(?im)^\s*(?:&\s*)?(?:Set-AppLockerPolicy|Import-AppLockerPolicy)\s", audit) is None, (
        "AppLocker generator must never apply a policy"
    )
    icon = bundle.read("FocusPlayer.ico")
    assert icon[:4] == b"\x00\x00\x01\x00" and icon[4] >= 5, "Icon is not multi-size ICO"
    readme = bundle.read("LEIA-ME.txt").decode("utf-8")
    assert "nao garante bloqueio absoluto" in readme.casefold(), "Required warning absent"

sha = sha256(archive.read_bytes()).hexdigest()
expected_line = f"{sha}  {archive.name}"
assert checksums.read_text().strip() == expected_line, "SHA256 mismatch"
print(f"Package verified: {archive.name}, both EXEs, README and SHA256.")
