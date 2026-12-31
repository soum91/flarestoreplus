# Original FlareStorePlus shared-container test patch

Author: soum91. This is an integrated binary compatibility patch for the exact
private, user-supplied original 1.5.2 (63), not the independent EmberSign rebuild.

## Verified cause in the supplied package

The Share extension's fallback reads App Groups from `embedded.mobileprovision`
in its own main bundle. The supplied extension has no such file. Only the
containing app has one. Both executables also request the original developer's
`group.com.Flare.FlareStore`, which may not be granted by a replacement signer.
An embedded profile's allowlist alone does not establish the entitlements of the
installed, re-signed process.

## Implemented change

The new runtime reads the running process's actual App Group entitlement via
Security. It preserves an accessible original container; otherwise it tries only
signed group identifiers in a deterministic order and accepts only an OS-returned
container URL. The same mapping is applied to the original shared UserDefaults
suite. No fabricated paths, sandbox changes, profile edits, or hardcoded
certificate-specific group identifiers are used.

The packager injects that runtime into the main app, Share extension, widget and
iMessage extension. FlareQuic does not reference the old group and is not patched.
All app/extension versions are set to 1.5.3 (64). Original identifiers, code/data
sections, existing patch hooks and b63's UI runtime are preserved. Existing
extension entitlement blobs are retained as re-signer input; their old signatures
are invalid after patching and are not installation-ready.

## Signing requirement and limits

Fully re-sign the app, every extension and both runtime dylibs. The main app and
extensions must retain a common App Group authorized by their signing profile.
Do not strip App Groups or remove the Share extension. This patch cannot restore
permissions removed by a signer or grant groups absent from the profile. With
multiple groups, give the app and its extensions the same authorized list so
their deterministic selection agrees.

Keep this as a private test candidate until the signed real-device flow is
verified: Files -> share a valid IPA -> FlareStore -> staged import -> Library.
Repeat with another file and a cloud-provider file; verify visible error handling.
Compilation, policy tests and package checks do not prove on-device import works.
False Update badges and background scheduling are not changed by this patch.

## Build and checks

The `shared-container-build.yml` workflow compiles against the real iOS SDK,
runs Foundation policy tests and a dynamically loaded hook lifetime smoke test,
and retains only our runtime in the public tooling repository. The proprietary
IPA and provisioning material must never be uploaded there.

```sh
python3 scripts/check_version_ui.py
FSP_B63_IPA=/private/path/b63.ipa FSP_RUNTIME=/private/path/FSPSharedContainer.dylib \
  python3 -m unittest discover -s patches/shared_container -p 'test_*.py' -v
python3 patches/shared_container/build_b64.py \
  --input /private/path/b63.ipa --dylib /private/path/FSPSharedContainer.dylib \
  --dylib-sha256 COMPILED_RUNTIME_SHA256 --output /private/path/b64.ipa
```
