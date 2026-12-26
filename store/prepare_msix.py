"""Stage an offline, versioned Windows Desktop MSIX for Microsoft Store.

No manifest identity is invented. Supply the exact values from Partner Center.
The libVLC distribution must be an official Windows x64 ZIP with a pinned hash.
Run as: python -m store.prepare_msix --help
"""
from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import stat
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from scripts.build_icon import make_png

FOUNDATION = "http://schemas.microsoft.com/appx/manifest/foundation/windows10"
UAP = "http://schemas.microsoft.com/appx/manifest/uap/windows10"
UAP10 = "http://schemas.microsoft.com/appx/manifest/uap/windows10/10"
RESCAP = "http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
DESKTOP = "http://schemas.microsoft.com/appx/manifest/desktop/windows10"
ET.register_namespace("desktop", DESKTOP)
ET.register_namespace("", FOUNDATION)
ET.register_namespace("uap", UAP)
ET.register_namespace("uap10", UAP10)
ET.register_namespace("rescap", RESCAP)


def q(namespace: str, name: str) -> str:
    return f"{{{namespace}}}{name}"


def validate_identity(name: str, publisher: str, publisher_display: str,
                      version: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", name or ""):
        raise ValueError("Use exactly Package/Identity/Name from Partner Center")
    if any(x in name.lower() for x in ("example", "placeholder", "sample")):
        raise ValueError("Placeholder package name is not acceptable")
    if not publisher or not publisher.startswith("CN=") or len(publisher) < 8:
        raise ValueError("Use exactly Package/Identity/Publisher from Partner Center")
    if any(x in publisher.lower() for x in ("example", "placeholder", "sample")):
        raise ValueError("Placeholder publisher is not acceptable")
    if not publisher_display or not publisher_display.strip():
        raise ValueError("PublisherDisplayName must be provided from Partner Center")
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.0", version or ""):
        raise ValueError("Store version must be A.B.C.0 (final part reserved)")
    pieces = [int(n) for n in version.split(".")]
    if not 1 <= pieces[0] <= 65535 or any(n > 65535 for n in pieces):
        raise ValueError("MSIX package version parts must be 0..65535, major >= 1")


def verify_zip_hash(path: Path, pinned_sha256: str) -> str:
    expected = pinned_sha256.strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("The official VLC x64 ZIP requires its pinned SHA-256")
    h = hashlib.sha256()
    with path.open("rb") as fp:
        while chunk := fp.read(1024 * 1024):
            h.update(chunk)
    if h.hexdigest() != expected:
        raise ValueError("VLC SHA-256 mismatch; packaging aborted")
    return h.hexdigest()


def copy_vlc_runtime(vlc_archive: Path, destination: Path) -> list[str]:
    """Copy required libVLC DLLs/plugins + notices, but not VLC's separate GUI."""
    with ZipFile(vlc_archive) as archive:
        members = [info for info in archive.infolist() if not info.is_dir()]
        matches = [
            info.filename for info in members
            if PurePosixPath(info.filename).name.lower() == "libvlc.dll"
        ]
        if len(matches) != 1:
            raise ValueError("VLC ZIP must contain exactly one libvlc.dll")
        prefix = matches[0][:-len("libvlc.dll")]
        root_files = {"libvlc.dll", "libvlccore.dll"}
        legal_names = {
            "COPYING", "COPYING.LIB", "COPYING.TXT",
            "AUTHORS", "AUTHORS.TXT", "README", "README.TXT", "THANKS", "THANKS.TXT"
        }
        copied = []
        for info in members:
            filename = info.filename
            if not filename.startswith(prefix):
                continue
            rel = filename[len(prefix):]
            path = PurePosixPath(rel)
            if not rel or path.is_absolute() or ".." in path.parts:
                raise ValueError("Unsafe path in VLC archive")
            # Reject symlinks to avoid injecting out-of-tree files.
            if (info.external_attr >> 16) & 0o170000 == stat.S_IFLNK:
                raise ValueError(f"Unexpected symbolic link: {filename}")
            first = path.parts[0].lower()
            if len(path.parts) == 1:
                include = path.name.lower().endswith(".dll") or path.name.upper() in legal_names
            else:
                include = first in ("plugins", "locale", "share") and not path.name.lower().endswith(".exe")
            if not include:
                continue
            target = destination.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, target.open("wb") as output:
                shutil.copyfileobj(source, output)
            copied.append(rel)
    for name in root_files:
        if not (destination / name).is_file():
            raise ValueError(f"Official VLC ZIP missing {name}")
    if not (destination / "plugins").is_dir() or not list((destination / "plugins").rglob("*.dll")):
        raise ValueError("libVLC plugin directory is absent or empty")
    # The VLC 3.0.24 Windows ZIP carries COPYING.txt, but not COPYING.LIB.
    # The LGPL-2.1 license is supplied separately from the VideoLAN source
    # distribution with its own pinned SHA-256 during staging.
    return copied


def make_manifest(name: str, publisher: str, publisher_display: str,
                  version: str, display_name: str = "FocusPlayer") -> bytes:
    validate_identity(name, publisher, publisher_display, version)
    if display_name != "FocusPlayer":
        raise ValueError("DisplayName must exactly match the reserved name: FocusPlayer")
    pkg = ET.Element(q(FOUNDATION, "Package"), {"IgnorableNamespaces": "uap10 desktop"})
    ET.SubElement(pkg, q(FOUNDATION, "Identity"), {
        "Name": name, "Publisher": publisher, "Version": version,
        "ProcessorArchitecture": "x64"
    })
    props = ET.SubElement(pkg, q(FOUNDATION, "Properties"))
    for key, content in (
        ("DisplayName", display_name),
        ("PublisherDisplayName", publisher_display),
        ("Description", "Focused offline video playback"),
        ("Logo", r"Assets\StoreLogo.png"),
    ):
        ET.SubElement(props, q(FOUNDATION, key)).text = content
    resources = ET.SubElement(pkg, q(FOUNDATION, "Resources"))
    for lang in ("pt-BR", "es-ES", "en-US"):
        ET.SubElement(resources, q(FOUNDATION, "Resource"), {"Language": lang})
    deps = ET.SubElement(pkg, q(FOUNDATION, "Dependencies"))
    ET.SubElement(deps, q(FOUNDATION, "TargetDeviceFamily"), {
        "Name": "Windows.Desktop",
        "MinVersion": "10.0.19041.0",
        "MaxVersionTested": "10.0.26100.0",
    })
    caps = ET.SubElement(pkg, q(FOUNDATION, "Capabilities"))
    ET.SubElement(caps, q(RESCAP, "Capability"), {"Name": "runFullTrust"})
    apps = ET.SubElement(pkg, q(FOUNDATION, "Applications"))
    app = ET.SubElement(apps, q(FOUNDATION, "Application"), {
        "Id": "FocusPlayer",
        "Executable": "FocusPlayer.exe",
        "EntryPoint": "Windows.FullTrustApplication",
        q(UAP10, "TrustLevel"): "mediumIL",
        q(UAP10, "RuntimeBehavior"): "packagedClassicApp",
    })
    ET.SubElement(app, q(UAP, "VisualElements"), {
        "DisplayName": display_name,
        "Description": "Focused offline video playback",
        "Square150x150Logo": r"Assets\Square150x150Logo.png",
        "Square44x44Logo": r"Assets\Square44x44Logo.png",
        "BackgroundColor": "#151922",
    })
    extensions = ET.SubElement(app, q(FOUNDATION, "Extensions"))
    startup = ET.SubElement(extensions, q(DESKTOP, "Extension"), {
        "Category": "windows.startupTask", "Executable": "FocusPlayer.exe",
        "EntryPoint": "Windows.FullTrustApplication",
    })
    ET.SubElement(startup, q(DESKTOP, "StartupTask"), {
        "TaskId": "FocusPlayerStartup", "Enabled": "false", "DisplayName": display_name,
    })
    return ET.tostring(pkg, encoding="utf-8", xml_declaration=True)


def build_assets(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for base_size, base_name in ((44, "Square44x44Logo"), (150, "Square150x150Logo")):
        (directory / f"{base_name}.png").write_bytes(make_png(base_size))
        for scale, factor in ((100, 1), (200, 2), (400, 4)):
            (directory / f"{base_name}.scale-{scale}.png").write_bytes(make_png(base_size * factor))
    (directory / "StoreLogo.png").write_bytes(make_png(50))


def prepare(exe_dir: Path, vlc_zip: Path, expected_sha256: str,
            staging: Path, name: str, publisher: str, publisher_display: str,
            version: str, lgpl_file: Path | None = None,
            display_name: str = "FocusPlayer") -> dict:
    validate_identity(name, publisher, publisher_display, version)
    if not exe_dir.is_dir() or not (exe_dir / "FocusPlayer.exe").is_file():
        raise ValueError("Build PyInstaller --onedir with FocusPlayer.exe first")
    if not vlc_zip.is_file():
        raise FileNotFoundError("Supply the official VLC Windows x64 ZIP")
    digest = verify_zip_hash(vlc_zip, expected_sha256)
    if staging.exists():
        shutil.rmtree(staging)
    shutil.copytree(exe_dir, staging)
    copied = copy_vlc_runtime(vlc_zip, staging / "VLC")
    destination_license = staging / "VLC" / "COPYING.LIB"
    if lgpl_file is not None:
        if not lgpl_file.is_file():
            raise FileNotFoundError("LGPL 2.1 license file not found")
        shutil.copy2(lgpl_file, destination_license)
    if not destination_license.is_file() or destination_license.stat().st_size < 20000:
        raise ValueError("Complete libVLC LGPL-2.1 COPYING.LIB license is mandatory")
    build_assets(staging / "Assets")
    (staging / "AppxManifest.xml").write_bytes(
        make_manifest(name, publisher, publisher_display, version, display_name)
    )
    # License notice for redistributed VLC/Qt components.
    (staging / "THIRD-PARTY-NOTICES.txt").write_text(
        "FocusPlayer includes the libVLC 3.x runtime from VideoLAN.\n"
        "libVLC's LGPL license is under VLC/COPYING.LIB.\n"
        "Qt/PySide6 Essentials license information: https://www.qt.io/licensing/\n"
        "VLC sources and license information: https://www.videolan.org/vlc/libvlc.html\n"
        "Verify all plugin/codec licenses before Microsoft Store submission.\n",
        encoding="utf-8",
    )
    return {
        "identity": name, "version": version, "publisher": publisher,
        "vlc_sha256": digest, "vlc_files": len(copied),
        "staging": str(staging), "msix_filename": f"{name}_{version}_x64.msix",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe-dir", required=True, type=Path)
    ap.add_argument("--vlc-zip", required=True, type=Path)
    ap.add_argument("--vlc-sha256", required=True)
    ap.add_argument("--lgpl-license", type=Path, required=True)
    ap.add_argument("--staging", default="dist/MSIX-staging", type=Path)
    ap.add_argument("--identity-name", required=True)
    ap.add_argument("--publisher", required=True)
    ap.add_argument("--publisher-display-name", required=True)
    ap.add_argument("--display-name", required=True, help="Exact reserved name in Partner Center")
    ap.add_argument("--version", required=True)
    args = ap.parse_args()
    summary = prepare(args.exe_dir, args.vlc_zip, args.vlc_sha256,
                      args.staging, args.identity_name, args.publisher,
                      args.publisher_display_name, args.version, args.lgpl_license,
                      args.display_name)
    for key, value in summary.items():
        print(f"{key}={value}")


if __name__ == "__main__":
    main()
