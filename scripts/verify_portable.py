"""Validate that the portable archive contains the two Windows executables."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile

archive = Path("dist/FocusPlayer-Windows-x64.zip")
checksums = Path("dist/SHA256SUMS.txt")
expected = {"FocusPlayer.exe", "FocusPlayer-Foco.exe", "FocusPlayer.ico", "LEIA-ME.txt", "TESTES-WINDOWS-HOME.md", "Diagnosticar-FocusPlayer.cmd", "Ferramentas/Verificar-Politicas-Windows.ps1", "Ferramentas/DIAGNOSTICO-WINDOWS-11-HOME.md",
            "Ferramentas/Diagnostico-ControleApps.ps1", "Ferramentas/New-FocusAuditPolicy.ps1",
            "Ferramentas/APPLOCKER-AUDITORIA.md", "Ferramentas/Test-FocusAuditPolicy.ps1",
            "Ferramentas/New-FocusStrictAuditPolicy.ps1", "Ferramentas/Get-FocusAppLockerEvents.ps1",
            "Ferramentas/AppLocker-FocusAudit.template.xml", "Ferramentas/ETAPA-2-BLOQUEIO-APPS.md"}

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
    strict = bundle.read("Ferramentas/AppLocker-FocusAudit.template.xml").decode("utf-8")
    import xml.etree.ElementTree as ET
    rules = ET.fromstring(strict).findall("./RuleCollection")
    assert len(rules)==1 and rules[0].attrib.get("EnforcementMode")=="AuditOnly"
    deny = rules[0].findall("./FilePathRule")
    assert len(deny)==2 and deny[1].attrib.get("Action")=="Deny"
    assert deny[1].attrib.get("UserOrGroupSid")=="__FOCUS_SID__"
    icon = bundle.read("FocusPlayer.ico")
    assert icon[:4] == b"\x00\x00\x01\x00" and icon[4] == 7, "Expected 7 icon sizes"
    assert b"\x89PNG\r\n\x1a\n" in icon, "PNG-compressed frames absent from icon"
    readme = bundle.read("LEIA-ME.txt").decode("utf-8")
    assert "nao garante bloqueio absoluto" in readme.casefold(), "Required warning absent"

sha = sha256(archive.read_bytes()).hexdigest()
expected_line = f"{sha}  {archive.name}"
assert checksums.read_text().strip() == expected_line, "SHA256 mismatch"
print(f"Package verified: {archive.name}, both EXEs, README and SHA256.")
