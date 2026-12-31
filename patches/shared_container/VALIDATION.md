# b64 private test candidate validation

- Original input: FlareStorePlus original 1.5.2 (63), SHA-256 `b68caa89d7ce609943d7f76462715e4c36fdbd45bdf30c33a857145dc69cf0c0`.
- Integrated candidate: `FlareStorePlus-ORIGINAL-1.5.3-b64.ipa`, 13,825,767 bytes, SHA-256 `10f86e04dc707c7ceb123c654b7768066d8108e3ba283068dafbbfcd071a59fe`.
- Compiled arm64 iOS runtime: SHA-256 `497bd7591bf68011b87fe38c53fdaa34ed4265490823dcb410003e7c2a20959d`, SDK build and ad-hoc runtime signature verification passed.
- [Successful macOS/iOS build](https://github.com/soum91/flarestoreplus/actions/runs/52872153557): 12 policy checks; dynamically loaded runtime hooks with 1,000 defaults initializer/ownership cycles; installed-version source gate; packager input checks.
- All 5 local packager tests passed using the exact private input and compiled runtime, including the full IPA build. Four injected executables preserve every original code/data section, function-start address, existing dependency and entitlement blob. Old signatures require replacement by the user's signer.
- Output ZIP CRC checks passed. Main app and all five app/extension bundle plists report 1.5.3 (64). Existing bundle identifiers and the b63 UI runtime are unchanged.
- Existing repository Python tests: 25 passed. Independent rebuild tests: 4 passed; these do not establish original-app runtime behavior.

Not tested: installation/signing with the user's current certificate, common
App Group retention after signing, actual Share Sheet file staging/import on an
iPhone, widgets and iMessage on-device. No stable-feed update or public IPA
release is claimed. False Update badges and background-fetch completion remain
unresolved.
