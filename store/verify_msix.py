"""Verify the produced MSIX payload and identity without signing it."""
from argparse import ArgumentParser
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

NS = {"m": "http://schemas.microsoft.com/appx/manifest/foundation/windows10"}


def check(path: Path, identity_name: str, publisher: str, version: str) -> None:
    with ZipFile(path) as bundle:
        assert bundle.testzip() is None, "MSIX archive is corrupted"
        members = set(bundle.namelist())
        required = {
            "AppxManifest.xml", "AppxBlockMap.xml", "FocusPlayer.exe",
            "VLC/libvlc.dll", "VLC/libvlccore.dll", "VLC/COPYING.LIB",
            "Assets/StoreLogo.png", "Assets/Square150x150Logo.png",
            "Assets/Square44x44Logo.png", "THIRD-PARTY-NOTICES.txt"
        }
        missing = required - members
        if missing:
            raise ValueError(f"Missing MSIX files: {sorted(missing)}")
        if not any(n.startswith("VLC/plugins/") and n.lower().endswith(".dll") for n in members):
            raise ValueError("MSIX has no libVLC plugin modules")
        manifest = ET.fromstring(bundle.read("AppxManifest.xml"))
        identity = manifest.find("m:Identity", NS)
        if identity is None or any((
            identity.get("Name") != identity_name,
            identity.get("Publisher") != publisher,
            identity.get("Version") != version,
            identity.get("ProcessorArchitecture") != "x64"
        )):
            raise ValueError("MSIX manifest identity does not match Partner Center inputs")
        app = manifest.find("m:Applications/m:Application", NS)
        if app is None or app.get("Executable") != "FocusPlayer.exe":
            raise ValueError("MSIX cannot launch FocusPlayer.exe")
    print(f"Verified offline x64 MSIX: {path} ({path.stat().st_size:,} bytes)")


def main():
    parser = ArgumentParser()
    parser.add_argument("--msix", type=Path, required=True)
    parser.add_argument("--identity-name", required=True)
    parser.add_argument("--publisher", required=True)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    check(args.msix, args.identity_name, args.publisher, args.version)


if __name__ == "__main__":
    main()
