"""Integrate the tested compatibility runtime into the exact owner-supplied b63.

No proprietary bytes or signing material are uploaded to the patch repository.
Output is a private re-signing candidate, not a signed or device-verified release.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import plistlib
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

import lief

SOURCE_SHA = "b68caa89d7ce609943d7f76462715e4c36fdbd45bdf30c33a857145dc69cf0c0"
APP = "Payload/FlareStore iOS.app/"
MAIN = APP + "FlareStore iOS"
LIBRARY = APP + "Frameworks/FSPSharedContainer.dylib"
ORIGINAL_RUNTIME = APP + "Frameworks/FlareStorePlusRuntime.dylib"
TARGETS = [
    MAIN,
    APP + "PlugIns/FlareStore iOS Share.appex/FlareStore iOS Share",
    APP + "PlugIns/FlareStore iMessage.appex/FlareStore iMessage",
    APP + "PlugIns/FlareStore iOS WidgetExtension.appex/FlareStore iOS WidgetExtension",
]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse(data: bytes):
    fat = lief.MachO.parse(list(data))
    if fat is None or len(fat) != 1:
        raise ValueError("Expected a thin arm64 Mach-O")
    binary = fat.at(0)
    if binary.header.cpu_type != lief.MachO.Header.CPU_TYPE.ARM64:
        raise ValueError("Expected arm64")
    return binary


def inject(data: bytes, dependency: str) -> bytes:
    binary = parse(data)
    if binary.find_library(dependency):
        raise ValueError("Shared-container runtime already injected")
    # Rebuilding a load command must not relocate Swift code/data or patch hooks.
    sections = {(s.segment_name, s.name): (s.virtual_address, bytes(s.content))
                for s in binary.sections}
    starts = list(binary.function_starts.functions)
    existing = [l.name for l in binary.libraries]
    signature = bytes(binary.code_signature.content) if binary.has_code_signature else None
    binary.add_library(dependency)
    # Retain the old entitlement blob as re-signer input. Its code hashes become
    # INVALID after injection; the full package must be re-signed before use.
    # Removing the blob here can make a re-signer lose extension App Groups.
    with tempfile.TemporaryDirectory(prefix="fsp-b64-macho-") as temp:
        output = Path(temp) / "executable"
        binary.write(str(output))
        patched = output.read_bytes()
    checked = parse(patched)
    for key, (address, content) in sections.items():
        section = next((s for s in checked.sections if (s.segment_name, s.name) == key), None)
        if section is None or section.virtual_address != address or bytes(section.content) != content:
            raise ValueError(f"Unsafe Mach-O rewrite changed section {key}")
    if list(checked.function_starts.functions) != starts:
        raise ValueError("Function addresses changed")
    if [l.name for l in checked.libraries] != existing + [dependency]:
        raise ValueError("Existing dependencies changed")
    after_signature = bytes(checked.code_signature.content) if checked.has_code_signature else None
    if signature != after_signature:
        raise ValueError("Original entitlement/signature input changed")
    return patched


def build(source: Path, dylib: Path, expected_dylib_sha: str, destination: Path) -> dict:
    if source.resolve() == destination.resolve():
        raise ValueError("Never overwrite the supplied IPA")
    source_bytes = source.read_bytes()
    if sha(source_bytes) != SOURCE_SHA:
        raise ValueError("Unknown IPA; expected the exact b63 Library source")
    runtime = dylib.read_bytes()
    if sha(runtime) != expected_dylib_sha:
        raise ValueError("Compiled runtime SHA-256 mismatch")
    library = parse(runtime)
    if library.header.file_type != lief.MachO.Header.FILE_TYPE.DYLIB:
        raise ValueError("Expected a dylib")
    for marker in (b"FSPSelectSharedGroup", b"SecTaskCopyValueForEntitlement",
                   b"containerURLForSecurityApplicationGroupIdentifier:", b"initWithSuiteName:"):
        if marker not in runtime:
            raise ValueError(f"Compiled runtime lacks {marker!r}")
    replacements = {}
    with zipfile.ZipFile(source) as original:
        if original.testzip() is not None:
            raise ValueError("Source ZIP has invalid CRC")
        names = original.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Duplicate source ZIP paths")
        for name in names:
            if "\\" in name or PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts:
                raise ValueError("Unsafe ZIP member")
        metadata = plistlib.loads(original.read(APP + "Info.plist"))
        if (metadata.get("CFBundleIdentifier"), metadata.get("CFBundleVersion")) != (
                "com.Flare.FlareStore-iOS", "63"):
            raise ValueError("Unexpected app identity")
        if LIBRARY in names:
            raise ValueError("Runtime already packaged")
        for target in TARGETS:
            if b"group.com.Flare.FlareStore" not in original.read(target):
                raise ValueError(f"Missing original group reference: {target}")
            dependency = ("@loader_path/Frameworks/" if target == MAIN else
                          "@loader_path/../../Frameworks/") + "FSPSharedContainer.dylib"
            replacements[target] = inject(original.read(target), dependency)
        # Keep extension versions aligned with the installed app, including FlareQuic.
        for name in names:
            if name == APP + "Info.plist" or (name.startswith(APP + "PlugIns/")
                                            and name.count("/") == 4 and name.endswith("/Info.plist")):
                info = plistlib.loads(original.read(name))
                info["CFBundleShortVersionString"] = "1.5.3"
                info["CFBundleVersion"] = "64"
                replacements[name] = plistlib.dumps(info, fmt=plistlib.FMT_BINARY)
        manifest = {
            "author": "soum91", "version": "1.5.3", "build": "64",
            "source_sha256": SOURCE_SHA, "runtime_sha256": expected_dylib_sha,
            "injected_targets": TARGETS,
            "changes": ["Resolve original shared container from actual signed App Groups",
                        "Keep original accessible container; deterministic OS-checked fallback",
                        "Use the same mapping for shared UserDefaults suites"],
            "preserved": ["bundle identifiers", "original code and data sections", "b63 UI runtime",
                          "signer preferences", "update ledger", "background scheduler"],
            "limitations": ["Requires full re-signing of app, extensions and dylibs",
                            "Main app and extensions must retain a common provisioned App Group",
                            "Cannot grant entitlements removed by the signer",
                            "On-device Share Sheet/import flow unverified",
                            "False Update badges and background refresh remain unresolved"],
        }
        destination.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(destination, "w") as result:
            for item in original.infolist():
                data = replacements[item.filename] if item.filename in replacements else original.read(item.filename)
                # zipfile mutates CRC/size fields of the supplied ZipInfo. Do not
                # mutate the input archive's metadata before read-back validation.
                result.writestr(copy.copy(item), data)
            item = zipfile.ZipInfo(LIBRARY)
            item.compress_type = zipfile.ZIP_DEFLATED
            item.external_attr = 0o100755 << 16
            result.writestr(item, runtime)
            result.writestr("PatchSource/patch_manifest_b64.json", json.dumps(manifest, indent=2),
                            compress_type=zipfile.ZIP_DEFLATED)
        with zipfile.ZipFile(destination) as checked:
            if checked.testzip() is not None:
                raise ValueError("Output ZIP CRC failed")
            for name in names:
                expected = replacements[name] if name in replacements else original.read(name)
                if checked.read(name) != expected:
                    raise ValueError(f"Unexpected output change: {name}")
            if checked.read(LIBRARY) != runtime:
                raise ValueError("Runtime mismatch")
            if checked.read(ORIGINAL_RUNTIME) != original.read(ORIGINAL_RUNTIME):
                raise ValueError("b63 UI runtime changed")
    return {"output": str(destination), "sha256": sha(destination.read_bytes()),
            "size": destination.stat().st_size, "version": "1.5.3", "build": "64",
            "modified_executables": len(TARGETS), "device_verified": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--dylib", required=True, type=Path)
    parser.add_argument("--dylib-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.input, args.dylib, args.dylib_sha256, args.output), indent=2))
