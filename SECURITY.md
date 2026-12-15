# 客户端权限边界与隔离说明

本项目手机端、Windows 桌面端及 GitHub Actions 构建脚本均按运行所需的最低权限配置，避免多余的系统授权与后台行为。

## 手机端（Mobile PWA & Android APK）

| 项目 | 具体限制措施 |
|---|---|
| 系统权限 | 0 项系统权限。`AndroidManifest.xml` 未声明任何 `<uses-permission>`（不包含 `android.permission.INTERNET` 联网权限），不申请定位、相机、存储、通知、自启或剪贴板权限；设置 `allowBackup="false"` 关闭云端备份导出。 |
| WebView 限制 | Android 原生壳开启 `setBlockNetworkLoads(true)`、`setAllowContentAccess(false)`、`setAllowFileAccessFromFileURLs(false)`，并拦截所有非 `file:///android_asset/www/` 路径的加载请求。 |
| CSP 内容安全策略 | PWA 启用 `default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; manifest-src 'self'; connect-src 'self'`，不使用内联脚本、外部 CDN 或统计代码；离线宽屏页 `hall.html` 同样锁定 `default-src 'none'`。 |
| 本地存储 | 仅用浏览器同源 `localStorage` 记录用户加星收藏的武器代号，不采集个人身份或设备信息。 |

## 电脑端（Windows `BF6WeaponHub.exe`）

| 项目 | 具体限制措施 |
|---|---|
| 运行权限 | 嵌入 `app.manifest` 声明 `<requestedExecutionLevel level="asInvoker" uiAccess="false" />`，以普通用户权限运行，不触发管理员 UAC 提权弹窗。 |
| 与游戏进程隔离 | 不访问游戏进程：无 `OpenProcess` / `ReadProcessMemory` 调用，不做进程列表枚举，不注册全局键鼠钩子（`SetWindowsHookEx`），无 DirectX/Vulkan 画面覆盖层。“窗口置顶”仅切换自身 WPF 窗口的 `Topmost` 属性，不与反作弊驱动交互。 |
| 网络连接 | 不含网络请求代码：未引用 `HttpClient`、`WebClient` 或 `Socket`，不监听本地端口，无后台遥测或自动检查更新。 |
| 磁盘读写 | 启动与运行期间不写盘。GZip 数据包直接内嵌在单文件 `.exe` 资源段中，通过内存 `MemoryStream` 解压读取，不往 `%TEMP%`、`%APPDATA%` 或注册表写临时文件。仅在用户点击“导出配装单 (.txt)”并在系统保存对话框确认路径后写入该文本文件。 |

## GitHub Actions 构建流水线

- 所有 Workflow 顶层默认设为 `permissions: { contents: read }` 只读权限。
- `pages.yml` 先跑完 `lab` 引擎单元测试，仅在发布步骤按需开启 `pages: write` 与 `id-token: write`，部署 `mobile-pwa/`、最新宽屏页 `hall.html` 及历史归档 `archive/<build>/hall.html`。
- `release.yml` 在构建完 Android APK 后会自动运行 `apkanalyzer manifest permissions` 检查权限列表，若发现任何多出的权限声明则直接终止构建；仅在推送 `v*` 标签发版时开启 `contents: write`。
