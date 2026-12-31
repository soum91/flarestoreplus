# Changelog

## Unreleased private test candidate: original 1.5.3 (64) - 2026-12-30

- Added `patches/shared_container/FSPSharedContainer.m`: resolve the original shared-container request from the running process's actual signed App Groups, not an extension-local provisioning file; keep an accessible original group and require an OS-returned URL for every fallback. Apply the same mapping to the original shared UserDefaults suite.
- Added deterministic selection/error policy tests and a dynamically loaded Foundation hook/initializer-lifetime smoke test. The macOS/iOS compilation workflow is `shared-container-build.yml`; its result must pass before packaging this runtime.
- Added a hash-pinned private b63-to-b64 packager. It injects our runtime into the original app, Share, widget and iMessage executables while checking unchanged code/data sections, function addresses, existing libraries, original entitlement blobs and b63 UI runtime. Package and extension version/build become 1.5.3 (64).
- The app and extensions still require full re-signing with a common provisioned App Group. This cannot grant permissions removed by a signer. No proprietary IPA or signing material is published in this repository.
- [macOS/iOS CI passed](https://github.com/soum91/flarestoreplus/actions/runs/52872153557): 12 policy checks, 1,000 hook/initializer ownership cycles, runtime compilation and ad-hoc signature verification. All 5 private-input packager tests also passed locally; the integrated 13,825,767-byte IPA passed CRC and binary-preservation checks. Exact hashes and limitations are in `patches/shared_container/VALIDATION.md`.
- **Not a stable release or device-verified fix:** real Share Sheet/import behavior is unverified. False Update badges and background-refresh completion remain unresolved. The existing stable feed is not changed by these source commits.

## Unreleased: native checkpointed background-refresh engine - 2026-11-11

- Added `CheckpointedBackgroundRefresh.swift` in the native core library: deadline-bounded, resumable source batches (default 8 sources / 18 s), atomic progress checkpoints, failure rotation, source-set reconciliation, and distinct partial/full completion state.
- Added six Swift regression tests for 33-source multi-run completion, cancellation, failover, source-set changes, atomic persistence, and de-duplication. Local Swift 6.2 tests and GitHub Actions native-core CI passed.
- Reverse-engineered the user-supplied original executable enough to verify that an existing batch fetcher already runs, but confirmed the original async refresh manager is not linked to this new source module.
- **No original-app IPA released for this change**: replacing a private Swift async BG task by guessing ABI/call addresses would be unsafe and could cause signing, cache, or data corruption. The source host integration is documented under `native/BACKGROUND_REFRESH_INTEGRATION.md`. Issue #1 remains open.

## FlareStorePlus original 1.5.2 (63) - 2026-11-11

- Restored the refresh-time readout to **Repositories and Library**. The b62 fallback removed the Repositories line and the Library line vanished because the SwiftUI `SIGNED APPS` header was not reliably exposed as a UIKit label.
- Anchored both noninteractive, transparent lines to the **visible search field** rather than a section header, guessed screen location, or double-adjusted scroll offset. The readout moves with the search field or hides when that field leaves the supported visible region.
- Kept timestamp semantics honest: `Cache saved` and `BG ran` are separate persisted values. Neither claims a successful fetch of all remote repositories.
- Built the iOS arm64 runtime in macOS CI; hash-verified the b62-to-b63 repackaging, original executable preservation, embedded dylib integrity, and ZIP checks.
- Released **1.5.2 (63)** to the existing unlisted Google Drive JSON feed without changing its subscribed URL.
- **Not device verified:** visibility depends on SwiftUI exposing a searchable UIKit field; the previous false Update indicator and native per-app auto-update switch are not fixed by this release. IPA must be re-signed.

## FlareStorePlus original 1.5.1 (62) - 2026-11-11

- Removed the injected Repositories refresh text entirely after b60/b61 placed it across repository cards on device. b62 explicitly clears the label outside the Library tab.
- Preserved the working Library-tab cache/background readout. No changes to native refresh scheduling, signing certificates, installed-app registry, or auto-update selection records.
- Bumped the public app version from 1.5.0 to **1.5.1** (build 62) so FlareStore's semantic-version update detection can distinguish this release even if it ignores build numbers.
- Built the arm64 runtime with GitHub Actions; repackaged from the hash-verified original b61 IPA. Verified ZIP CRC, installed bundle identity, original executable binary, and embedded runtime SHA-256.
- Published IPA and updated the owner's existing Google Drive source.json/repo.json in place. The feed URL did not change.
- **Limitations:** requires re-signing; no real-device verification of b62. Per-app Auto-update control and false Update badge are separate unresolved items.

## FlareStorePlus original b61 - 2026-11-11

- Fixed the b60 label overlapping repository cards by removing guessed screen coordinates and the extra scroll-offset subtraction.
- Refresh text is now attached to a recognisable native search/header view in the active Repos or Library scroll hierarchy. If no safe anchor is present, it is hidden instead of covering the list.
- Replaced misleading `Last refresh` text with explicit `Cache saved` and `BG ran` timestamps. The former reflects `repositoryCacheDate`; the latter reflects `backgroundRefreshLastRun`. Neither is a verified timestamp of a successful complete fetch across all sources.
- No certificate, signing, update ledger, repository data, scheduler, or auto-update preferences were modified.
- Compiled iOS arm64 runtime in GitHub Actions, validated b60-to-b61 IPA ZIP and original executable preservation, and published b61 in the existing Google Drive JSON feed.
- **Unverified on device:** SwiftUI's search/header view might not be exposed to UIKit; in that case the readout intentionally stays hidden. Per-app auto-update toggle and accurate successful-source-refresh instrumentation are not yet implemented.

## FlareStorePlus original b60 - 2026-11-11

- Replaced b59's top-level floating status with a transparent, noninteractive label attached to the Repos/Library scrolling content.
- Read the repository's saved refresh timestamp from `repositoryCacheDate` and show the separate iOS background run time from `backgroundRefreshLastRun`. This fixes conflating the last background run with the latest repository cache update.
- Removed the b59 action sheet and its shortcuts to unrelated Settings pages. Kept the original foreground interval checks, iOS background scheduling, signing, installation ledger, and bundle identity unchanged.
- Compiled the arm64 runtime in macOS CI, verified package integrity, and published the original b60 IPA through the existing owner-controlled Google Drive source URL.
- **Open work:** native per-app Auto-update toggle on each app detail page. The original preference `autoUpdate.keys.v1` exists, but its app identity format and the original SwiftUI detail action have not been verified. No untested direct writes or fake toggle were shipped. The exact inline position still needs real-device confirmation.

## Original FlareStorePlus b59 Library controls - 2026-11-11

- Added a tappable Library status for the original app's recorded last completed background refresh, with its summary and a convenient route to the existing Settings tab.
- Exposed shortcuts for the original background-refresh and per-app automatic-update settings without creating competing schedulers or signing logic.
- Compiled the arm64 iOS runtime in macOS CI and packaged the verified owner-supplied original b58 into b59, preserving bundle identity, original executable, and declared background tasks.
- Published b59 to the owner's existing unlisted Google Drive source JSON without changing its URL.
- **Not yet device-tested:** Library button placement, original Settings navigation, or automatic installation. iOS controls when background tasks run. The earlier false Update badge remains unresolved.

## Original FlareStorePlus b58 Library preview - 2026-11-10

- Added a separately compiled iOS Library status extension that reads and displays the original app's recorded last background refresh, without altering background task scheduling (`e412a950`, `patches/original_runtime/FlareStorePlusRuntime.m`).
- Linked the required CoreGraphics framework and verified an arm64 dylib build on macOS Actions (`94d66198`, `.github/workflows/original-runtime-build.yml`).
- Added exact-input b57-to-b58 packaging that retains the original bundle ID and previous binary hooks, with integrity checks (`e412a950`, `patches/original_runtime/build_b58.py`).
- Added exact-SHA support for the owner's signed b57 IPA and verified b58 preserves all other source ZIP members (apart from executable, Info.plist, new runtime and patch manifest) ([`500ed3b2`](https://github.com/soum91/flarestoreplus/commit/500ed3b2b2a5a4658f7de03ba23cc33d3791bb81); `patches/original_runtime/build_b58.py`).
- **Unverified:** actual display on device. **Not fixed:** the original app's false Update badges and three-component version handling. This is a personal, separately signed binary preview, not a GitHub Release or a source-rebuild IPA.

## [source-v0.1-build.10] - 2026-11-10

## Verified changes since source-v0.1-build.5

- Document original FlareStore's existing background scheduling and Library gap ([`38225122`](https://github.com/soum91/flarestoreplus/commit/38225122022458f0776ea2c5e34769dab41ee7e9); `RE_NOTES.md`)
- Preserve EmberSign plist and register background update task correctly ([`a7dd755e`](https://github.com/soum91/flarestoreplus/commit/a7dd755ef1b48aa7298ed01bbcd2692bc3da5325); `rebuilt/library_upgrade.py`, `rebuilt/test_library_upgrade.py`)
- Use stable startup anchor after EmberSign injection for background refresh ([`7c0db173`](https://github.com/soum91/flarestoreplus/commit/7c0db1733f06d02348f19ba72d5d6755f492f6d4); `rebuilt/library_upgrade.py`)
- Match library integration test to pinned EmberSign startup hook ([`a98534a1`](https://github.com/soum91/flarestoreplus/commit/a98534a172edc1a416ab9e4b6b48fde110bf30bb); `rebuilt/test_library_upgrade.py`)
- Fix background refresh initialization after EmberSign bootstrap ([`e4bfa39f`](https://github.com/soum91/flarestoreplus/commit/e4bfa39f96daa1ecfaffd7bcc0e92bf0bed0ceb3); `rebuilt/library_upgrade.py`)
- Fix Library update comparison and add timed background refresh ([`c941da2c`](https://github.com/soum91/flarestoreplus/commit/c941da2c5a2bfcab30dac8999ef62df8daadac4b); `.github/workflows/source-build.yml`, `README.md`, `rebuilt/library_upgrade.py`, and 3 more)

[Inspect exact code changes](https://github.com/soum91/flarestoreplus/compare/source-v0.1-build.5...source-v0.1-build.10)

This log records verified, release-specific changes. The [Factual release changelog](.github/workflows/release-changelog.yml) GitHub Action adds entries based on the actual commits between published releases. Entries are not fabricated for older versions that have not been audited.

