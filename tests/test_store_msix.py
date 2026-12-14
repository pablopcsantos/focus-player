"""Preflight MSIX correctness without Windows SDK or real publisher identity."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_STORED

from store.prepare_msix import (
    FOUNDATION, UAP, UAP10, RESCAP, copy_vlc_runtime,
    make_manifest, prepare, validate_identity, verify_zip_hash,
)
from store.verify_msix import check


# Synthetic only for automated unit tests; never a real Store product identity.
NAME = "UnitTests.FocusPlayer"
PUBLISHER = "CN=Automated Unit Tests"
DISPLAY = "Unit Tests"
VERSION = "1.0.0.0"


class StoreManifestTests(unittest.TestCase):
    def test_rejects_placeholders_and_versions(self):
        for name, publisher, version in (
            ("", PUBLISHER, VERSION),
            ("Example.FocusPlayer", PUBLISHER, VERSION),
            (NAME, "", VERSION),
            (NAME, "CN=Placeholder", VERSION),
            (NAME, PUBLISHER, "1.0.0.1"),
            (NAME, PUBLISHER, "0.0.0.0"),
            (NAME, PUBLISHER, "1.2.70000.0"),
            (NAME, PUBLISHER, "bad"),
        ):
            with self.subTest(name=name, publisher=publisher, version=version):
                with self.assertRaises(ValueError):
                    validate_identity(name, publisher, DISPLAY, version)

    def test_manifest_has_correct_schema_and_minimum_privilege(self):
        xml = make_manifest(NAME, PUBLISHER, DISPLAY, VERSION)
        root = ET.fromstring(xml)
        ns = {"m": FOUNDATION, "uap": UAP, "rescap": RESCAP}
        identity = root.find("m:Identity", ns)
        self.assertEqual(identity.get("Name"), NAME)
        self.assertEqual(identity.get("Publisher"), PUBLISHER)
        self.assertEqual(identity.get("Version"), VERSION)
        self.assertEqual(identity.get("ProcessorArchitecture"), "x64")
        self.assertEqual(root.find("m:Capabilities/rescap:Capability", ns).get("Name"),
                         "runFullTrust")
        app = root.find("m:Applications/m:Application", ns)
        self.assertEqual(app.get("Executable"), "FocusPlayer.exe")
        self.assertEqual(app.get("EntryPoint"), "Windows.FullTrustApplication")
        self.assertEqual(app.get("{" + UAP10 + "}RuntimeBehavior"), "packagedClassicApp")
        self.assertEqual(app.get("{" + UAP10 + "}TrustLevel"), "mediumIL")
        visuals = root.find("m:Applications/m:Application/uap:VisualElements", ns)
        self.assertTrue(visuals.get("Square44x44Logo").endswith(".png"))
        self.assertEqual(
            {item.get("Language") for item in root.findall("m:Resources/m:Resource", ns)},
            {"pt-BR", "es-ES", "en-US"}
        )


class StoreOfflinePackageTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.exe_dir = self.root / "app"
        self.exe_dir.mkdir()
        (self.exe_dir / "FocusPlayer.exe").write_bytes(b"MZ test exe")
        (self.exe_dir / "_internal").mkdir()
        (self.exe_dir / "_internal" / "Qt6Core.dll").write_bytes(b"MZ test qt")
        self.zip = self.root / "vlc-windows-x64.zip"
        with ZipFile(self.zip, "w", ZIP_STORED) as zip_file:
            prefix = "vlc-3.0.24/"
            for rel, body in {
                "libvlc.dll": b"MZ libvlc",
                "libvlccore.dll": b"MZ libvlccore",
                "plugins/codec/libcodec_plugin.dll": b"MZ fake plugin",
                "COPYING.txt": b"GPL test license",
                "vlc.exe": b"MZ VLC standalone GUI should not be bundled",
            }.items():
                zip_file.writestr(prefix + rel, body)
        self.digest = hashlib.sha256(self.zip.read_bytes()).hexdigest()
        self.lgpl = self.root / "COPYING.LIB"
        self.lgpl.write_bytes(b"LGPL-2.1 license placeholder for unit test\n" * 1000)

    def tearDown(self):
        self.temp.cleanup()

    def test_pinned_checksum(self):
        self.assertEqual(verify_zip_hash(self.zip, self.digest), self.digest)
        with self.assertRaises(ValueError):
            verify_zip_hash(self.zip, "a" * 64)
        with self.assertRaises(ValueError):
            verify_zip_hash(self.zip, "")

    def test_bundles_only_libvlc_not_vlc_gui(self):
        dest = self.root / "VLC"
        contents = copy_vlc_runtime(self.zip, dest)
        self.assertIn("libvlc.dll", contents)
        self.assertTrue((dest / "libvlccore.dll").is_file())
        self.assertTrue((dest / "plugins/codec/libcodec_plugin.dll").is_file())
        self.assertTrue((dest / "COPYING.txt").is_file())
        self.assertFalse((dest / "vlc.exe").exists())

    def test_full_staging_and_verify_archive_structure(self):
        stage = self.root / "MSIX-staging"
        meta = prepare(self.exe_dir, self.zip, self.digest, stage,
                       NAME, PUBLISHER, DISPLAY, VERSION, self.lgpl)
        self.assertEqual(meta["identity"], NAME)
        self.assertEqual(meta["vlc_sha256"], self.digest)
        self.assertTrue((stage / "AppxManifest.xml").is_file())
        self.assertTrue((stage / "Assets/Square44x44Logo.scale-200.png").is_file())
        self.assertTrue((stage / "Assets/Square150x150Logo.scale-400.png").is_file())
        self.assertTrue((stage / "THIRD-PARTY-NOTICES.txt").is_file())
        self.assertFalse((stage / "VLC/vlc.exe").exists())

        # MakeAppx adds AppxBlockMap.xml; emulate just that file to test validator.
        msix = self.root / "test.msix"
        with ZipFile(msix, "w", ZIP_STORED) as archive:
            for path in stage.rglob("*"):
                if path.is_file():
                    archive.write(path, path.relative_to(stage).as_posix())
            archive.writestr("AppxBlockMap.xml", "test")
        check(msix, NAME, PUBLISHER, VERSION)

    def test_rejects_bad_hash_without_writing_staging(self):
        stage = self.root / "failed"
        with self.assertRaises(ValueError):
            prepare(self.exe_dir, self.zip, "a" * 64, stage,
                    NAME, PUBLISHER, DISPLAY, VERSION, self.lgpl)
        self.assertFalse(stage.exists())


if __name__ == "__main__":
    unittest.main()
