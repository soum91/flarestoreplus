"""Local integration checks. Point FSP_B63_IPA at the private user-supplied IPA."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
import zipfile

spec = importlib.util.spec_from_file_location("build_b64", Path(__file__).with_name("build_b64.py"))
b64 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b64)


class PackageTests(unittest.TestCase):
    def test_unknown_source_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.ipa"
            source.write_bytes(b"not the user-provided IPA")
            with self.assertRaisesRegex(ValueError, "Unknown IPA"):
                b64.build(source, Path(directory) / "missing.dylib", "", Path(directory) / "out.ipa")

    def test_source_overwrite_rejected(self):
        source = Path("unchanged.ipa")
        with self.assertRaisesRegex(ValueError, "Never overwrite"):
            b64.build(source, Path("unused.dylib"), "", source)

    @unittest.skipUnless(os.environ.get("FSP_B63_IPA"), "requires private b63 source")
    def test_every_injection_preserves_code_data_and_entitlements(self):
        with zipfile.ZipFile(os.environ["FSP_B63_IPA"]) as original:
            for target in b64.TARGETS:
                with self.subTest(target=target):
                    dependency = ("@loader_path/Frameworks/" if target == b64.MAIN else
                                  "@loader_path/../../Frameworks/") + "FSPSharedContainer.dylib"
                    patched = b64.inject(original.read(target), dependency)
                    self.assertTrue(b64.parse(patched).find_library(dependency))
                    with self.assertRaisesRegex(ValueError, "already injected"):
                        b64.inject(patched, dependency)

    @unittest.skipUnless(os.environ.get("FSP_B63_IPA"), "requires private b63 source")
    def test_wrong_runtime_digest_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = Path(directory) / "wrong.dylib"
            runtime.write_bytes(b"not our compiled runtime")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                b64.build(Path(os.environ["FSP_B63_IPA"]), runtime, "0" * 64, Path(directory) / "out.ipa")

    @unittest.skipUnless(os.environ.get("FSP_RUNTIME"), "requires compiled shared-container runtime")
    def test_full_package(self):
        import plistlib
        with tempfile.TemporaryDirectory() as directory:
            runtime = Path(os.environ["FSP_RUNTIME"])
            output = Path(directory) / "preview.ipa"
            result = b64.build(Path(os.environ["FSP_B63_IPA"]), runtime,
                               b64.sha(runtime.read_bytes()), output)
            self.assertEqual(result["modified_executables"], 4)
            self.assertFalse(result["device_verified"])
            with zipfile.ZipFile(output) as packaged:
                self.assertIsNone(packaged.testzip())
                for name in packaged.namelist():
                    if name == b64.APP + "Info.plist" or (name.startswith(b64.APP + "PlugIns/")
                                                         and name.count("/") == 4 and name.endswith("/Info.plist")):
                        info = plistlib.loads(packaged.read(name))
                        self.assertEqual(info["CFBundleVersion"], "64")
                        self.assertEqual(info["CFBundleShortVersionString"], "1.5.3")


if __name__ == "__main__":
    unittest.main()
