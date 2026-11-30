import Foundation
@main struct StoreEngineFailureTests {
    static func main() {
        precondition(StoreEngineFailure.message(for: "login/assets-bundle-missing").contains("安装包缺少"))
        precondition(StoreEngineFailure.message(for: "login/assets-bundle-integrity").contains("校验失败"))
        precondition(StoreEngineFailure.message(for: "login/assets-bundle-permission").contains("无法读取"))
        let assets = StoreEngineFailure.message(for: "login/sap-assets HTTP 503")
        precondition(assets.contains("运行资源") && !assets.contains("503"))
        precondition(StoreEngineFailure.message(for: "login/sap-initialize").contains("初始化"))
        precondition(StoreEngineFailure.message(for: "login/sap-certificate").contains("连接"))
        precondition(StoreEngineFailure.message(for: "login/sap-sign").contains("签名"))
        precondition(StoreEngineFailure.message(for: "login/sap").contains("不足以判断"))
        precondition(StoreEngineFailure.message(for: "login/sap-assets secret@example.com") == assets)
        precondition(StoreEngineFailure.message(for: nil) == StoreEngineFailure.message(for: "unknown"))
        print("PASS Store engine errors: phase-specific presentation, legacy diagnostic fallback and raw suffix exclusion")
    }
}
