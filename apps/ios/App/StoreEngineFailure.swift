import Foundation

/// Presentation of allowlisted stages only; never includes a raw native error.
enum StoreEngineFailure {
    static func message(for diagnostic: String?) -> String {
        switch diagnostic?.split(separator: " ").first {
        case "login/assets-bundle-missing", "login/assets-bundle-path":
            return "安装包缺少 Apple 登录资源。请使用完整的最新安装包重新导入，保留原有账户数据。"
        case "login/assets-bundle-integrity":
            return "安装包中的 Apple 登录资源校验失败。请重新下载完整安装包后导入。"
        case "login/assets-bundle-permission", "login/assets-bundle-read", "login/assets-bundle-configuration":
            return "无法读取安装包中的 Apple 登录资源。请保留诊断码并反馈安装方式。"
        case "login/sap-assets":
            return "无法准备首次登录所需的 Apple 运行资源。请检查网络与可用存储后重试；这不是账户密码校验结果。"
        case "login/sap-runtime":
            return "Apple 设备证明组件未能启动。请保留诊断码并反馈设备型号、系统版本和安装方式。"
        case "login/sap-initialize", "login/sap-exchange":
            return "Apple 设备证明会话初始化失败，尚未完成账户验证。请保留诊断码以便排查。"
        case "login/sap-certificate", "login/sap-setup":
            return "Apple 设备证明服务连接或返回数据异常，尚未完成账户验证。请检查网络后重试。"
        case "login/sap-sign":
            return "App Store 请求签名未能生成。请保留诊断码以便排查。"
        default:
            return "App Store 设备证明阶段失败。当前诊断不足以判断具体原因，不代表账户密码错误。"
        }
    }
}
