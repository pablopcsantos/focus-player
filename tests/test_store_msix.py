"""Preflight MSIX correctness without Windows SDK or real publisher identity."""
import hashlib
import json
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
    def test_optional_startup_opens_the_player(self):
        root = ET.fromstring(make_manifest(NAME, PUBLISHER, DISPLAY, VERSION))
        desktop = "{http://schemas.microsoft.com/appx/manifest/desktop/windows10}"
        extension = root.find(f".//{desktop}Extension[@Category='windows.startupTask']")
        self.assertIsNotNone(extension)
        self.assertEqual(extension.get("Executable"), "FocusPlayer.exe")
        task = extension.find(desktop + "StartupTask")
        self.assertEqual(task.get("TaskId"), "FocusPlayerStartup")
        self.assertEqual(task.get("Enabled"), "false")

    def test_reserved_partner_center_identity_is_exact(self):
        identity = json.loads(Path("store/identity.json").read_text(encoding="utf-8"))
        self.assertEqual(identity["package_identity_name"], "pablopcdsantos.FocusPlayer")
        self.assertEqual(identity["package_identity_publisher"], "CN=A3E973B8-1411-4314-B754-F3DADD99C070")
        self.assertEqual(identity["publisher_display_name"], "pablopcdsantos")
        self.assertEqual(identity["package_family_name"], "pablopcdsantos.FocusPlayer_hs8prrfh4q9y2")
        self.assertEqual(identity["package_sid"], "S-1-15-2-2773707184-3770864893-1275656492-4243042960-2144263872-2037831866-281401886")
        self.assertEqual(identity["default_version"], "1.0.3.0")
        self.assertEqual(identity["package_display_name"], "FocusPlayer")
        manifest = ET.fromstring(make_manifest(
            identity["package_identity_name"],
            identity["package_identity_publisher"],
            identity["publisher_display_name"],
            identity["default_version"],
            identity["package_display_name"],
        ))
        expected = manifest.find("{" + FOUNDATION + "}Identity")
        self.assertEqual(expected.get("Name"), identity["package_identity_name"])
        self.assertEqual(expected.get("Publisher"), identity["package_identity_publisher"])
        self.assertEqual(expected.get("Version"), identity["default_version"])
        ns = {"m": FOUNDATION, "uap": UAP}
        self.assertEqual(manifest.findtext("m:Properties/m:DisplayName", namespaces=ns), identity["package_display_name"])
        self.assertEqual(manifest.find("m:Applications/m:Application/uap:VisualElements", ns).get("DisplayName"), identity["package_display_name"])
        self.assertEqual([x.get("Name") for x in manifest.findall("m:Dependencies/m:TargetDeviceFamily", ns)], ["Windows.Desktop"])

    def test_local_test_signature_not_used_for_store_submission(self):
        build = Path("store/build_msix.ps1").read_text(encoding="utf-8")
        signer = Path("store/sign_local_test.ps1").read_text(encoding="utf-8")
        ci = Path(".github/workflows/store.yml").read_text(encoding="utf-8")
        self.assertIn('$localTest = $env:FOCUS_STORE_LOCAL_TEST_ONLY -eq "1"', build)
        self.assertIn('"_LOCAL-TEST"', build)
        self.assertIn('if ($localTest) {', build)
        self.assertIn('store\\sign_local_test.ps1', build.replace('"$PSScriptRoot\\sign_local_test.ps1"', 'store\\sign_local_test.ps1'))
        self.assertIn("New-SelfSignedCertificate", signer)
        self.assertIn("Export-Certificate", signer)
        self.assertIn("Export-PfxCertificate", signer)
        self.assertIn("Cert:\\CurrentUser\\My", signer)
        self.assertIn("Remove-Item -LiteralPath $pfx", signer)
        self.assertIn("Unexpected certificate subject", signer)
        self.assertIn("FocusPlayer-MSIX-LOCAL-TEST", ci)
        self.assertIn("FocusPlayer-MSIX-STORE", ci)
        self.assertIn("prepare_local_test_from_unsigned.ps1", ci)
        self.assertIn('$env:FOCUS_STORE_LOCAL_TEST_ONLY = "0"', ci)
        self.assertIn("dist/LocalTest/*_LOCAL-TEST.msix", ci)
        self.assertIn("dist/LocalTest/FocusPlayer-LOCAL-TEST-PUBLIC.cer", ci)
        self.assertNotIn("*.pfx", ci)
        self.assertIn("Original Store package changed", ci)
        self.assertIn("Store artifact must be unsigned", ci)
        self.assertIn("TrustedPeople", build)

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

    def test_manifest_rejects_incorrect_reserved_name(self):
        for bad_name in ("Focus Player", "focusplayer", "FocusPlayer ", ""):
            with self.subTest(display_name=bad_name):
                with self.assertRaisesRegex(ValueError, "DisplayName"):
                    make_manifest(NAME, PUBLISHER, DISPLAY, VERSION, bad_name)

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
        check(msix, NAME, PUBLISHER, VERSION, "FocusPlayer", DISPLAY)
        with self.assertRaisesRegex(ValueError, "DisplayName"):
            check(msix, NAME, PUBLISHER, VERSION, "Focus Player", DISPLAY)
        with self.assertRaisesRegex(ValueError, "PublisherDisplayName"):
            check(msix, NAME, PUBLISHER, VERSION, "FocusPlayer", "Other publisher")

        # Verify the actual archived manifest, not just the supplied expected value.
        for field in ("properties", "visuals"):
            with self.subTest(field=field):
                bad_msix = self.root / f"bad-{field}.msix"
                with ZipFile(msix) as original, ZipFile(bad_msix, "w", ZIP_STORED) as bad:
                    for member in original.namelist():
                        payload = original.read(member)
                        if member == "AppxManifest.xml":
                            root = ET.fromstring(payload)
                            if field == "properties":
                                root.find(f"{{{FOUNDATION}}}Properties/{{{FOUNDATION}}}DisplayName").text = "Focus Player"
                            else:
                                root.find(f"{{{FOUNDATION}}}Applications/{{{FOUNDATION}}}Application/{{{UAP}}}VisualElements").set("DisplayName", "Focus Player")
                            payload = ET.tostring(root, encoding="utf-8")
                        bad.writestr(member, payload)
                with self.assertRaisesRegex(ValueError, "DisplayName"):
                    check(bad_msix, NAME, PUBLISHER, VERSION, "FocusPlayer", DISPLAY)

    def test_rejects_bad_hash_without_writing_staging(self):
        stage = self.root / "failed"
        with self.assertRaises(ValueError):
            prepare(self.exe_dir, self.zip, "a" * 64, stage,
                    NAME, PUBLISHER, DISPLAY, VERSION, self.lgpl)
        self.assertFalse(stage.exists())


if __name__ == "__main__":
    unittest.main()
