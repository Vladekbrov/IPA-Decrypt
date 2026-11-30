import Security
import SwiftUI

// This separate app has no account form or access to IPA Decrypt's data container.
struct StoreIssue: LocalizedError {
    let message: String
    let diagnostic: String?
    let requiresAccountAction: Bool
    var errorDescription: String? { message }
}
enum Vault {
    static func randomBytes(length: Int) throws -> Data {
        var bytes = Data(count: length)
        let status = bytes.withUnsafeMutableBytes { SecRandomCopyBytes(kSecRandomDefault, length, $0.baseAddress!) }
        guard status == errSecSuccess else {
            throw StoreIssue(message: "Cannot create test identity", diagnostic: "probe/random", requiresAccountAction: false)
        }
        return bytes
    }
}

@main struct CompatibilityProbe: App {
    var body: some Scene { WindowGroup { ProbeView() } }
}

@MainActor private struct ProbeView: View {
    @State private var report = "尚未执行 / Not run"
    @State private var running = false
    @State private var task: Task<Void, Never>?
    @State private var runtime: NativeStoreLogin?

    var body: some View {
        NavigationStack {
            Form {
                Section("iAppVM 兼容性检查 / Compatibility check") {
                    Text("检查 WebKit / WebAssembly 验证运行时。不输入 Apple ID，不登录账户，不修改签名或 JIT 设置。")
                    Text("Tests the WebKit / WebAssembly proof runtime. No Apple ID or account sign-in. Does not change signing or JIT settings.")
                    Text("测试会连接 Apple 验证服务；首次运行可能需要数分钟。\nThe test contacts Apple proof services and may take a few minutes on first use.")
                        .font(.footnote).foregroundStyle(.secondary)
                }
                Section {
                    Button(running ? "检查中… / Checking…" : "开始检查 / Run check", action: run)
                        .disabled(running)
                    if running {
                        Button("取消 / Cancel", role: .cancel) { task?.cancel(); runtime?.close() }
                    }
                }
                Section("诊断结果 / Diagnostic result") {
                    Text(report).font(.system(.footnote, design: .monospaced)).textSelection(.enabled)
                    ShareLink("分享结果 / Share result", item: report).disabled(running)
                }
                Section {
                    Text("通过仅表示此运行时可初始化并签名固定测试文本，不表示 App Store 登录、下载或解密已适配。\nPassing only confirms runtime initialization and signing a fixed test payload. App Store sign-in, downloads and decryption remain separate checks.")
                        .font(.footnote).foregroundStyle(.secondary)
                }
            }
            .navigationTitle("IPA Compatibility Probe")
        }
        .onDisappear { task?.cancel(); runtime?.close() }
    }
    private func run() {
        running = true
        let started = Date()
        let prefix = "probe=0.1.0\nos=iOS \(UIDevice.current.systemVersion)\nbackend=webkit-wasm\nsap_mode=legacy\n"
        report = prefix + "stage=starting"
        task = Task { @MainActor in
            let folder = FileManager.default.temporaryDirectory.appendingPathComponent("compatibility-" + UUID().uuidString)
            defer {
                runtime?.close(); runtime = nil
                try? FileManager.default.removeItem(at: folder)
                running = false; task = nil
            }
            do {
                let engine = try NativeStoreLogin(directory: folder)
                runtime = engine
                let passed = try await engine.runtimeCheck(sign: true, legacySAP: true) { stage in
                    report = prefix + "stage=" + stage
                }
                try Task.checkCancellation()
                report += "\nresult=" + (passed ? "passed" : "failed")
            } catch is CancellationError { report += "\nresult=cancelled" }
            catch let issue as StoreIssue { report += "\nresult=failed\ndiagnostic=" + (issue.diagnostic ?? "probe/unknown") }
            catch { report += "\nresult=failed\ndiagnostic=probe/runtime" }
            report += "\nelapsed_seconds=\(Int(Date().timeIntervalSince(started)))"
        }
    }
}
