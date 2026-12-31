<p align="center">
  <img src="docs/images/app-icon.png" width="108" alt="RiceClick">
</p>

# RiceClick 米粒右键

在访达或文件资源管理器里，选中文件，右键打开 RiceClick。比如收到 20 张大小不一的照片，选「投稿配图」就能统一限宽、压缩、编号，顺手做一份 Excel 清单。结果另存到新文件夹，原件留在原处。

**[下载 Windows x64 · ZIP](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.2/RiceClick-1.1.2-Windows-x64.zip)**　 **[下载 Mac 通用版 · DMG](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.2/RiceClick-1.1.2-macOS-universal.dmg)**　 [中文安装图解 · PDF](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.2/RiceClick-1.1.2-Install-zh.pdf)

[v1.1.2 正式版](https://github.com/SupeR1cee/RiceClick/releases/tag/v1.1.2) · [校验值](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.2/SHA256SUMS) · [English](docs/README.en.md) · [Windows 说明](windows/README.md) · [Mac 说明](使用说明.md) · [全部 71 项工具](docs/actions.md)

**1.1.2 更新**　Mac 的主窗口与任务弹窗恢复了系统标题栏，文字下方有稳定的底色。两端只提示适用于本机的更新。[查看改动](CHANGELOG.md)

## Windows 上第一次使用

1. 在 Windows 10 22H2 或 Windows 11 的 x64 电脑上，把 ZIP **全部解压**到固定位置，打开里面的 RiceClick.exe。请保留旁边的所有文件夹。
2. 左侧点「右键菜单」，再点「启用右键入口」。选一张 PNG 右键，找到「RiceClick 米粒右键」。Windows 11 可能要先点「显示更多选项」。
3. 点击后弹出快捷面板。多选文件用「发送到 → RiceClick」，也可以直接拖到工作台。准备移动或删除程序时先移除右键入口。

<p>
  <img src="docs/images/windows-shell.png" height="382" alt="Windows 经典右键菜单中的 RiceClick 米粒右键">
  <img src="docs/images/windows-picture.png" height="382" alt="选中 PNG 后的 RiceClick 快捷面板">
  <img src="docs/images/windows-folder.png" height="382" alt="选中文件夹后推荐分类、清单、查重和空间统计">
</p>

前两张图来自[同一次系统右键调用](https://github.com/SupeR1cee/RiceClick/actions/runs/52933253181)，第三张展示选择文件夹时的操作。测试环境为 Windows Server 2025 x64。系统负责显示第一层菜单，RiceClick 根据所选内容提供下一步操作。不同 Windows 版本的菜单、文字和图标位置会有差异。

<details>
<summary>查看 Windows 工作台和右键设置</summary>
<img src="docs/images/windows-home.png" width="820" alt="Windows 工作台">
<img src="docs/images/windows-menu.png" width="820" alt="启用和配置文件资源管理器右键入口">
<img src="docs/images/windows-settings.png" width="820" alt="切换毛玻璃、图片预览和操作推荐">
</details>

## Mac 上第一次使用

macOS 14 及以上，Apple 芯片与 Intel 共用一个安装包。打开 DMG，把 RiceClick 拖到「应用程序」。从那里打开一次，随后在访达选中文件，右键点「RiceClick 米粒右键」或在「服务」里找。工作台也可以选文件、选文件夹或直接拖入。

<img src="docs/images/general-zh.png" width="820" alt="Mac 工作台，左下角可切换简体中文和 English">

**下载提示**　Mac 版使用本地临时签名，尚未通过 Apple 公证。Windows 版未做发布者签名。首次打开可能出现系统提示。先核对仓库和文件校验值，遇到损坏、恶意软件提示或校验不符请停止安装。无需关闭系统防护。

## 常见用法

| 选中 | 可以做什么 |
| --- | --- |
| 图片、截图 | 压到 500 KB、去背景、拼图、加水印、识别文字和表格、遮挡敏感信息 |
| 视频、录音 | 检查音轨和分辨率、控制体积、提取 MP3、离线生成字幕 |
| PDF、Word、表格 | 合并和拆分 PDF、扫描件识字、对比正文、汇总 Excel |
| 文件夹 | 按示例编号、按类型或月份分类、生成清单、查重、打包 |

- **用一句话处理**　输入「把封面转成 JPG，宽度 900，再压到 500 KB」。常见要求可在本机识别。按 Windows 的 Ctrl + Enter 或 Mac 的 ⌘ + 回车，检查步骤和保存位置后再执行。
- **保存常用动作**　从 10 个[内置组合](examples/)开始，按需编排最多 12 步。可以顺序使用上一步的结果，也可以让每项操作分别使用原件。导出前请检查自定义文字。
- **界面设置**　左下角切换中英文，在「通用设置」调整毛玻璃、保存位置和推荐。系统的菜单样式由操作系统控制。
- **更新提醒**　默认在打开主窗口时查询 GitHub 正式版。有适合当前系统的新版时，直接列出版本号和改动。可选「查看下载」或「稍后提醒」。在「关于与更新」可随时手动检查或关闭启动检查。
- **可选 AI**　71 项本机工具不需要密钥，已包含处理程序。模型设置提供 18 个服务预设、3 个自定义位置和 6 种协议。填写所选服务的实际地址和模型，发送前核对内容与费用。

<details>
<summary>查看更新提醒和设置界面示例</summary>

提醒窗使用示例版本说明。从 1.1.1 开始，打开主窗口默认检查正式版。1.1.2 起，只提示适合当前平台的更新。如果最近只发布了另一个系统的安装包，应用会继续查找当前系统可用的版本。

<p>
  <img src="docs/images/mac-update-example.png" width="48%" alt="Mac 更新提醒示例">
  <img src="docs/images/windows-update-example.png" width="48%" alt="Windows 更新提醒示例">
</p>
<p>
  <img src="docs/images/mac-about.png" width="48%" alt="Mac 关于与更新">
  <img src="docs/images/windows-about.png" width="48%" alt="Windows 关于与更新">
</p>
</details>

请人工检查自动遮挡、文字识别、字幕和 AI 回答。受保护的音乐平台专用下载格式会提示并跳过。

[更新记录](CHANGELOG.md) · [构建与测试](docs/BUILD.md) · [隐私](PRIVACY.md) · [安全说明](SECURITY.md) · [旧版数据](docs/品牌与兼容性.md)

RiceClick © 2026 SupeR1cee · [MIT](LICENSE)。第三方组件保留各自许可，详见 [Mac 组件](THIRD_PARTY.md) 和 [Windows 组件](windows/THIRD_PARTY.md)。对应源码包随正式版提供。
