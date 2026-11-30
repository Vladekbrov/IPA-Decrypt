# IPA Decrypt · iOS 1.1.1 / macOS 1.2.0

## iOS 1.1.1 (build 11)

- Use the TCI interpreter for the native App Store engine, removing its need for dynamic executable memory and addressing the known permission-switch crash path in #3 and startup failure in #4.
- Bundle and verify seven pinned native resources; first sign-in no longer extracts them from an Apple restore image on the device.
- Distinguish missing, corrupt or unreadable resources and individual SAP setup/signing failures.

The maintainer confirmed successful sign-in in iAppVM. Cold-start resource loading, no-account provisioning, SAP signing, executable-memory denial regression and package checks passed. The original LCSign / TrollStore device configurations, downloads and decryption still require separate acceptance.

## 中文

iOS 登录引擎改用无需动态可执行内存的 TCI 解释器，并随包提供、校验原生登录资源。改进首次登录兼容性及资源／SAP 错误诊断。维护者已确认 iAppVM 可以登录；原 issue 中的 LCSign／TrollStore 真机组合及完整下载、解密仍待回测。

## Downloads / 下载

- `IPA-Decrypt-iOS-1.1.1-unsigned.ipa` — iOS 16+; install using a signing or installation method supported by your device.
- `IPA-Decrypt-macOS-1.2.0-arm64.dmg` — unchanged Mac package; Apple Silicon, macOS 15+. Ad-hoc signed, not notarized.
- `IPA-Decrypt-source.zip` and `SHA256SUMS` included. Generated runtime resources must be prepared when building from source; see the build guide.

The iOS asset is byte-for-byte identical to the build 11 compatibility package tested by the maintainer.
