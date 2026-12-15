"""Collect build dependency notices and staged file inventory; not legal clearance."""
import argparse
import hashlib
import importlib.metadata as md
import json
import platform
import re
import shutil
import sys
from pathlib import Path

NAMES = ("PySide6_Essentials", "shiboken6", "python-vlc", "pyinstaller",
         "pyinstaller-hooks-contrib", "altgraph", "packaging", "pefile",
         "pywin32-ctypes", "setuptools")
NOTICE = re.compile(r"^(license|licence|copying|copyright|notice|authors|credits|third.party|thirdparty)([._ -]|$)", re.I)

def is_notice(p):
    return bool(NOTICE.search(p.name)) or any(x.lower() == "licenses" for x in p.parts)

def sha(p):
    with p.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--staging", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    stage, out = args.staging, args.out
    if not (stage / "FocusPlayer.exe").is_file():
        raise ValueError("Expected complete MSIX staging")
    notices = stage / "ThirdPartyLicenses"
    notices.mkdir(exist_ok=True)
    versions = []
    for name in NAMES:
        try:
            dist = md.distribution(name)
        except md.PackageNotFoundError:
            versions.append({"name": name, "status": "not installed"})
            continue
        target = notices / name
        target.mkdir(exist_ok=True)
        record = {"name": name, "version": dist.version,
                  "license_metadata": dist.metadata.get("License-Expression") or dist.metadata.get("License"),
                  "notices": []}
        for i, item in enumerate(dist.files or ()):
            p = Path(str(item))
            if not (is_notice(p) or p.name == "METADATA"):
                continue
            src = Path(dist.locate_file(item))
            if not src.is_file():
                continue
            dst = target / f"{i:04d}-{p.name}"
            shutil.copyfile(src, dst)
            record["notices"].append({"distribution_path": str(p), "copied": dst.name})
        versions.append(record)
    for filename in ("LICENSE.txt", "LICENSE", "README.txt"):
        src = Path(sys.base_prefix) / filename
        if src.is_file():
            d = notices / "CPython"
            d.mkdir(exist_ok=True)
            shutil.copyfile(src, d / filename)
    v = notices / "VLC"
    v.mkdir(exist_ok=True)
    for p in (stage / "VLC").iterdir():
        if p.is_file() and (is_notice(p) or p.name.lower().startswith(("readme", "thanks"))):
            shutil.copyfile(p, v / p.name)
    info = {"status": "REVIEW_REQUIRED_NOT_LICENSE_CLEARANCE",
            "python": sys.version, "platform": platform.platform(), "vlc": "3.0.24",
            "python_build_environment_distributions": versions,
            "note": "Build environment metadata is not a definitive SBOM. Review every staged binary and corresponding source."}
    (notices / "versions.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.copyfile("docs/LICENCAS-E-DISTRIBUICAO.md", notices / "REVIEW.md")
    (stage / "THIRD-PARTY-NOTICES.txt").write_text(
        "Focus Player uses Qt/PySide6, Shiboken6, CPython, python-vlc/libVLC and PyInstaller.\n"
        "See ThirdPartyLicenses/ for collected notices, versions and review status.\n"
        "See VLC/COPYING.LIB and VLC/COPYING.txt (when present).\n"
        "Third-party license rights are not limited by Focus Player authorship.\n"
        "Source references: https://github.com/pablopcsantos/focus-player/blob/main/docs/LICENCAS-E-DISTRIBUICAO.md\n"
        "Development build; this inventory does not certify license compliance.\n", encoding="utf-8")
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(notices, out / "ThirdPartyLicenses", dirs_exist_ok=True)
    inventory = [{"path": p.relative_to(stage).as_posix(), "bytes": p.stat().st_size, "sha256": sha(p)}
                 for p in sorted(stage.rglob("*")) if p.is_file()]
    (out / "staged-files.json").write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    print(f"Collected notices and inventory of {len(inventory)} staged files; review required.")

if __name__ == "__main__":
    main()
