# BF6 Weapon Hub · 战地风云 6 配枪收益率与数据查询工具

覆盖当前版本 69 把可改装武器与 6000 余项配件参数（数据同步至 `2026-12-08`，构建 `20261208_1208`）。工具不再按游戏面板的四维进度条凑数，而是把开镜耗时、子弹初速、后坐回正、连射散布与持续交战换弹统一折算成有效击杀时间（`eTTK`，单位毫秒），用来计算每把枪的优势交战距离、100 点满配组合、未满级时的配件升级顺序以及不同距离下的弹匣取舍。

### 在线页面与离线客户端

| 入口 | 适用场景 | 链接 |
|---|---|---|
| 在线宽屏配装大厅 | 电脑或平板浏览器直接打开，包含配枪思路说明、69 把枪三套打法切换、各距离 eTTK 曲线与弹匣对比表 | [打开宽屏网页大厅](https://ianchang-ty.github.io/bf6-weapon-hub/hall.html) |
| 手机端速查页（PWA） | 对局间隙单手查配装，支持浏览器“添加到主屏幕”离线使用，查看满配与升级顺序 | [打开手机端速查页](https://ianchang-ty.github.io/bf6-weapon-hub/) |
| 离线客户端下载 | Windows 单文件免安装 `.exe`（支持 100 点自由拼装实时重算与双枪同屏对比）、零权限 Android `.apk` | [前往 Releases 下载](https://github.com/ianchang-ty/bf6-weapon-hub/releases/latest) |
| 页内 Markdown 报告 | 直接在仓库内查阅各枪种满配总表（单枪明细默认折叠）与补丁变动记录 | [本版收益率报告](./docs/reports/bf6/20261208_1208/YIELD_REPORT.md) / [版本平衡改动](./docs/reports/bf6/20261208_1208/PATCH_DIFF.md) |

## 当前版本数据小结（`2026-12-08`）

### 近期补丁主要变动（`2026-11-10` → `2026-12-08`）
- 精确射手步枪（DMR）整体输出节奏放缓：`Mk 1 Mod 0` 弹匣由 20 发砍至 11 发（爆头倍率上调至 `1.75×`，对爆头率要求变高，持续容错下降）；`M39 EMR`（`+33.4%`）、`VSSM`（`+20.9%`）、`SVDM`（单发后坐 `1.3° → 2.2°`，`+14.7%`）、`GRT-CPS`（`+10.1%`）中远距满配耗时均有增加；只有 `SVK-8.6` 满配 eTTK 缩短了 `9.4%`。
- 两脚架与握把荚舱效果重做：从原先的“降低后坐力档位”改为压低连射散布扩张（`×0.333`），更适合机枪和中远距架点。
- 通用瞄具扩充：60 多把武器新增了 `FML 1.00 倍` 基础红点与侧置热成像选项。完整逐枪对比见 [版本差异报告](./docs/reports/bf6/20261208_1208/PATCH_DIFF.md)。

### 各距离段全自动武器满配 eTTK 参考
下表数值为对应距离段的满配期望击杀耗时（计入开镜、飞行时间、脱靶率与持续交战换弹，数值越小越快）。包含霰弹、DMR 与栓狙在内的全 69 把武器排名可在 [在线宽屏大厅](https://ianchang-ty.github.io/bf6-weapon-hub/hall.html) 按距离段筛选。

| 交战距离 | 常见交战场景 | 当前满配 eTTK 靠前代表 |
|---|---|---|
| 近距 `0–15m` | 室内、楼梯口、掩体拐角 | `SCW-10` (241ms) · `TR-7` (243ms) · `RSPR` (257ms) · `SG 553R` (260ms) |
| 中近 `15–35m` | 街巷掩体、据点外围 | `M277` (461ms) · `SCW-10` (487ms) · `M16A4` (493ms) · `TR-7` (495ms) · `M433` (499ms) |
| 中距 `35–60m` | 开阔通道、跨街区架枪 | `M277` (693ms) · `L85A3` (701ms) · `Mk 24` (706ms) · `SOR-556 Mk2` (711ms) · `B36A4` (717ms) |
| 远距 `60–100m` | 高地、长走廊封锁（远距通常建议换 DMR 或栓狙） | `M277` (1117ms) · `M250` (1155ms) · `L85A3` (1288ms) · `B36A4` (1299ms) |

### 100 点预算分配与实战打法要点

1. **先换同点数平替件，再按 `ms/点` 挑核心件，不必硬凑满 100 点**  
   44 把全自动枪里有 40 把存在 0 点净成本提升（比如把原厂消焰器换成同为 10 点的制退器，不加点数就能拿到约四分之一的总收益）。花点数购买的配件里，单点收益排在前面的是低温枪管（均值 `6.1 ms/点`）、阻手器（`4.5 ms/点`）、驱动握把（`3.4 ms/点`）和直角握把（`3.1 ms/点`）。  
   另外配件收益边际递减很明显，通常花掉一半预算就能拿到七成以上的满配提升。没必要为了凑整 100 点硬塞带负面惩罚的配件；比如栓动狙击枪核心只需要换出直拉枪栓实现开镜连拉，多出来的点数留空往往比乱装高惩罚枪口更顺手。

2. **弹匣选大还是选小看交战距离**  
   `0–15m` 高频绕后冲点时，44 把全自动枪里有 42 把维持原厂或小弹匣更快，优先保住开镜和换弹速度。到了 `15m+` 中远距正面推进或架线时，约七成全自动枪换大弹匣综合耗时更低：只要没跨过负面红线（开镜变慢超过 `50ms` 或换弹变慢超过 `25%`），一个弹匣多收一两名敌人、少触发一次两秒多的换弹，比省十几毫秒开镜更划算。

3. **避免边走边开镜扫射或跳射**  
   解包散布中位数显示，全自动枪站立静止开镜散布只有 `0.05°`，一旦移动开镜会放大到 `0.35°`（7 倍），跳跃开镜放大到 `0.60°`（12 倍）。腰射则是下蹲收紧 `25%`、卧倒收紧 `50%`，跳射恶化 `75%`。

4. **按距离切换开火节奏**  
   `0–10m` 配激光直接腰射或滑铲抢先手，省掉 `200ms` 以上的开镜动作；`10–40m` 遇敌先松方向键急停或秒蹲再开镜连射；`40m+` 连射散布很快见顶，改用 3 到 5 发短点射（间隔约 `0.18–0.22s` 让散布回落）比按死左键打得更快。

## 界面预览

### 在线宽屏配装大厅
支持按距离段与枪种筛选，查看单枪在“近战机动 / 中距控枪 / 远距架点”三套打法下的 100 点配装、未满级升级顺序与弹匣对比（点击图片可直接打开在线页面）：

<p align="center">
  <a href="https://ianchang-ty.github.io/bf6-weapon-hub/hall.html">
    <img src="./docs/assets/preview-web-hall.svg" alt="在线宽屏配装大厅界面示意" width="880" />
  </a>
</p>

### Windows 桌面端与手机端速查页
电脑端单文件 `.exe` 支持 100 点全槽位自由拼装实时重算、双枪 5–100m 同屏对比与副屏窗口置顶；手机端离线 PWA 与零权限 APK 适合对局间隙单手速查。

<p align="center">
  <a href="https://github.com/ianchang-ty/bf6-weapon-hub/releases/latest">
    <img src="./docs/assets/preview-desktop.svg" alt="Windows 桌面端工作台界面示意" width="880" />
  </a>
</p>
<p align="center">
  <a href="https://ianchang-ty.github.io/bf6-weapon-hub/">
    <img src="./docs/assets/preview-mobile.svg" alt="手机端配装速查界面示意" width="360" />
  </a>
</p>

## 版本记录与历史归档

仓库随游戏补丁做迭代归档：当前版本数据直接展开，旧版快照折叠保留以便回溯对比（完整时间线见 [docs/reports/bf6/README.md](./docs/reports/bf6/README.md)）。

### 当前版本：`v1.1`（数据 `2026-12-08` · eTTK 交换收益率模型）
- 在线入口：[宽屏网页大厅](https://ianchang-ty.github.io/bf6-weapon-hub/hall.html) / [手机端速查 PWA](https://ianchang-ty.github.io/bf6-weapon-hub/) / [Releases 离线客户端](https://github.com/ianchang-ty/bf6-weapon-hub/releases/latest)
- 文字报告：[`2026-12-08` 配件交换收益率报告](./docs/reports/bf6/20261208_1208/YIELD_REPORT.md) / [`11-10 → 12-08` 版本差异报告](./docs/reports/bf6/20261208_1208/PATCH_DIFF.md)
- 本版改动：同步 `2026-12-08` 全 69 把武器解包参数；加入持续交战弹匣评估（多目标分摊换弹、中远距弱化开镜权重与负面惩罚上限）；补齐配枪思路与姿态/点射说明页；网页、PWA、APK 与 Windows `.exe` 数据保持同步。

<details>
<summary><b>历史数据版本：v1.0 基线快照（数据 2026-11-10，构建 20261110_1022）</b></summary>

- 说明：保留 `2026-11-10` 补丁前的基线数据与计算结果，用于对比后续补丁对各武器 eTTK 与满配方案的影响。
- 归档链接：
  - [打开 `2026-11-10` 历史版宽屏网页大厅](https://ianchang-ty.github.io/bf6-weapon-hub/archive/20261110_1022/hall.html)
  - [查看 `2026-11-10` 配件交换收益率报告（Markdown）](./docs/reports/bf6/20261110_1022/YIELD_REPORT.md)

</details>

<details>
<summary><b>早期版本归档：第一代游戏面板四维（控制/精准/腰射/机动）分类手册</b></summary>

- 说明：初版按游戏面板四维经验权重选配，没法直接量化单件配件快了多少毫秒，也不好衡量中远距大弹匣省下的换弹时间。`v1.1` 起已改用上面的 `eTTK` 交换收益率模型。
- 归档链接：旧版四维手册已同步至 `2026-12-08` 数据并折叠了单枪明细，习惯对照游戏内进度条的玩家可以查看 [docs/WEAPON_GUIDE.md](./docs/WEAPON_GUIDE.md)。

</details>

## 权限说明与配装计算引擎

<details>
<summary><b>客户端权限边界与反作弊隔离说明</b></summary>

所有客户端均为独立的外部静态资料查询与数值计算工具，不与游戏进程产生交互（详见 [SECURITY.md](./SECURITY.md)）：

| 维度 | 手机端（Mobile PWA + Android APK） | 电脑端（`BF6WeaponHub.exe`） |
|---|---|---|
| 用途定位 | 对局间隙单手查距离分级、满配组合、升级顺序与本机收藏 | 开局前大屏研究：100 点自由拼装重算、双枪 5–100m 曲线对比、副屏窗口置顶 |
| 进程与网络隔离 | 纯本地读取与存储，无外部 CDN、第三方字体或统计脚本 | 不枚举或读取游戏进程内存，不挂全局键鼠钩子，无 DirectX/Vulkan 画面注入 |
| 系统权限 | Android 版 `AndroidManifest.xml` 声明 0 项系统权限（不含 `INTERNET` 联网权限）；PWA 启用 `default-src 'none'` CSP | 嵌入 `asInvoker` 清单不申请管理员 UAC 提权；数据包内嵌于单文件 `.exe` 内存解压，无网络请求、运行期零写盘 |

</details>

<details>
<summary><b>通用配装计算引擎（lab/）与本地构建说明</b></summary>

### 1. 游戏更新后同步数据（`lab/` 引擎）
`lab/` 是一套不绑定具体游戏的 FPS 配件交换收益率计算脚本，只依赖 Python 3 标准库。游戏发新补丁后可以一键拉取新快照、重算收益率、生成版本差异报告并打包双端离线数据：

```bash
python -m lab update bf6                    # 拉取新数据、计算收益率、生成差异报告、归档旧版并打包双端数据
python -m lab analyze bf6 --skill 0.85      # 按指定压枪水平（0~1）重算
python -m lab analyze example --level 9     # 示例游戏（5 配件槽预算制），仅使用 9 级前解锁的配件
python -m unittest discover -s tests        # 运行单元测试与数据包/文档链接自检
```

其他射击游戏按 `configs/example.json` 与 `data/raw/example/v1/weapons.json` 的格式提供 JSON 武器配件表即可接入。具体数学模型、参数校准方式与适配器接口见 [docs/ENGINE.md](./docs/ENGINE.md)。

### 2. 本地编译 Windows 单文件 `.exe`
直接调用 Windows 10/11 系统自带的 `.NET Framework` 编译器，无需额外安装 SDK：

```powershell
powershell -ExecutionPolicy Bypass -File ./desktop-win/build.ps1
```

编译产物输出到 `./dist/BF6WeaponHub.exe`，构建脚本会自动运行 `--self-test` 校验内存解压与计算结果。

### 3. 目录结构

```text
├── .github/workflows/     # 部署 GitHub Pages（含历史归档页）与自动构建 EXE / APK
├── configs/               # 各游戏模型参数配置（压枪水平、距离权重先验、弹匣惩罚上限等）
├── data/                  # 手机端与桌面端离线数据包、各版本收益率结果（data/yield）
├── desktop-win/           # Windows C# WPF 单文件工作台源码与 asInvoker 清单
├── docs/                  # 界面预览图、引擎说明（ENGINE.md）与各版本报告（docs/reports）
├── lab/                   # 配件交换收益率计算核心（core / adapters / report）
├── mobile-android/        # 零权限原生 Android WebView 离线封装工程
├── mobile-pwa/            # 无外部依赖的离线手机网页应用
├── tests/                 # 核心算法、CSP 策略与文档链接自检测试
├── tools/                 # 双端数据包打包与参数校准脚本
└── SECURITY.md            # 客户端权限边界与进程隔离说明
```

</details>

## 数据来源与免责声明

- 武器基础弹道与配件解包数值参考社区数据站 [BF6 Tracker](https://battlefield6tracker.com/zh/weapons)（当前同步版本 `2026-12-08`，构建 `20261208_1208`）。本项目为非官方开源数据计算工具，与 EA / DICE 无关。
- 所有客户端均为独立外部资料查询与数学计算器，不读取或干预游戏客户端。
