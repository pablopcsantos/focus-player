"""Static contract and simulated decisions for the AppLocker AUDIT-ONLY template.

The tests validate intended XML semantics only; they do not verify real
AppLocker policy enforcement on Windows Home.
"""
from pathlib import Path
import fnmatch
import xml.etree.ElementTree as ET

p=Path("security/AppLocker-FocusAudit.template.xml")
root=ET.parse(p).getroot()
assert root.tag=="AppLockerPolicy" and root.attrib.get("Version")=="1"
coll=list(root.findall("./RuleCollection"))
assert len(coll)==1 and coll[0].attrib=={"Type":"Exe","EnforcementMode":"AuditOnly"}
rules=coll[0].findall("FilePathRule")
assert len(rules)==2, "Only explicit Everyone Allow and dedicated account Deny permitted"
allow,deny=rules
assert allow.attrib["Action"]=="Allow" and allow.attrib["UserOrGroupSid"]=="S-1-1-0"
assert deny.attrib["Action"]=="Deny" and deny.attrib["UserOrGroupSid"]=="__FOCUS_SID__"
assert allow.find("./Conditions/FilePathCondition").attrib["Path"]=="*"
assert deny.find("./Conditions/FilePathCondition").attrib["Path"]=="*"
allow_exc=allow.findall("./Exceptions/*")
assert not allow_exc
excs=[e.attrib["Path"] for e in deny.findall("./Exceptions/FilePathCondition")]
assert len(excs)>=6 and len(excs)==len(set(excs)), "Exceptions missing or duplicated"
assert "__PLAYER_EXE__" in excs and "__FOCUS_EXE__" in excs
assert "%WINDIR%\\explorer.exe" in excs, "Login shell must not be denied in prototype"
assert not any(p.endswith("\\*") or p=="*" for p in excs), "No directory-wide exception"
assert not any("cmd.exe" in p.lower() or "powershell" in p.lower()
               or "regedit" in p.lower() for p in excs), "Unsafe system tool exception"
assert all("Description" in rule.attrib for rule in rules)
def applies(sid,exe):
    if sid!="S-1-5-21-STUDY":
        return "allowed-other-account"
    # The deny-* rule overrides the allow-* rule, except its exact exceptions.
    pp=exe.casefold().replace("/", "\\")
    expanded=[x.replace("__PLAYER_EXE__",r"C:\Program Files\FocusPlayer\FocusPlayer.exe")
               .replace("__FOCUS_EXE__",r"C:\Program Files\FocusPlayer\FocusPlayer-Foco.exe")
               .replace("%WINDIR%",r"C:\Windows")
               .replace("%SYSTEM32%",r"C:\Windows\System32")
               .casefold() for x in excs]
    if any(fnmatch.fnmatchcase(pp,x) for x in expanded):
        return "would-allow"
    return "would-deny"
sid="S-1-5-21-STUDY"
assert applies(sid,r"C:\Program Files\FocusPlayer\FocusPlayer.exe")=="would-allow"
assert applies(sid,r"C:\Program Files\FocusPlayer\FocusPlayer-Foco.exe")=="would-allow"
assert applies(sid,r"C:\Windows\explorer.exe")=="would-allow"  # known limitation
for exe in [r"C:\Windows\System32\cmd.exe",
            r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
            r"C:\Windows\notepad.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Users\FocusStudy\Downloads\random.exe"]:
    assert applies(sid,exe)=="would-deny", exe
assert applies("S-1-5-21-ADMIN",r"C:\Windows\System32\cmd.exe")=="allowed-other-account"
wrapper=Path("scripts/New-FocusStrictAuditPolicy.ps1").read_text(encoding="utf-8")
assert "AppLocker-FocusAudit.template.xml" in wrapper
assert "Get-LocalGroupMember" in wrapper and "Get-LocalUser" in wrapper
assert "Set-AppLockerPolicy" not in wrapper, "Generator must never apply policies"
assert "AuditOnly" in wrapper and "Enabled" not in [
    s for s in wrapper.splitlines() if "EnforcementMode" in s and "Enabled" in s
], "No enforcement switching"
monitor=Path("scripts/Get-FocusAppLockerEvents.ps1").read_text(encoding="utf-8")
assert "8003" in monitor and "8004" in monitor and "Get-WinEvent" in monitor
print("AppLocker strict audit template contract and offline decisions passed")
