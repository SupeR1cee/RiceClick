# RiceClick 米粒右键 v1.1.1 · Windows 与 Mac 正式版

**[下载 Windows x64 版](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.1/RiceClick-1.1.1-Windows-x64.zip)**　 **[下载 Mac 通用版](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.1/RiceClick-1.1.1-macOS-universal.dmg)**　 [图文安装指南](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.1/RiceClick-1.1.1-Install-zh.pdf)　 [校验值](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.1/SHA256SUMS)

## 这次更新

- 打开应用自动检查新版本。提醒窗显示当前版本、最新版本和更新内容，可稍后再看。
- Windows 版首次发布。单选文件用右键，多选用「发送到 → RiceClick」。
- Mac 新增工作台，图片压缩、识别文字、提取 MP3 等六个工具可以直接点开。
- 两端都加入毛玻璃效果和中英文切换。可以在通用设置里关闭毛玻璃。

## What's new

- See new versions and changes when you open RiceClick. Download at your convenience.
- Windows Explorer integration supports one selection or Send to for multiple files.
- The new Mac workbench puts six common tools within reach.
- Both systems offer a language switch and optional frosted glass.

## 第一次打开

**Windows 10 22H2 / 11，x64**　把 ZIP 完整解压到固定目录，运行 RiceClick.exe，进入「右键菜单」点「启用右键入口」。Windows 11 可能要先点「显示更多选项」。移动或删除程序前请移除入口。[Windows 使用说明](https://github.com/SupeR1cee/RiceClick/blob/v1.1.1/windows/README.md)

**macOS 14 及以上**　打开 DMG，把 RiceClick 拖到「应用程序」。打开一次后，在访达右键或「服务」中选择 RiceClick。升级前请先退出旧版，只保留一个使用中的副本。[Mac 使用说明](https://github.com/SupeR1cee/RiceClick/blob/v1.1.1/使用说明.md)

从旧版升级，请先手动安装这次更新。自 1.1.1 起，打开主窗口默认自动检查更新，无需填写仓库。在「关于与更新」可以关闭这项检查。程序不会自动下载安装。

Windows 包没有发布者签名。Mac 包使用本地临时签名，未通过 Apple 公证。请先核对来源与 SHA256SUMS。遇到恶意软件、文件损坏或校验不一致等提示时请停止安装，保留系统防护。

## 测试范围和附件

Windows 包在 GitHub 托管的 Windows Server 2025 x64 上验证。[查看测试记录](https://github.com/SupeR1cee/RiceClick/actions/runs/52925924683)。不同版本的 Windows 菜单、系统提示和显示效果可能不同。Mac 在 Apple 芯片上验证，Intel 版本通过 Rosetta 测试。模型使用模拟数据验证，实际可用性由服务商、模型和账户决定。

日常安装只需选择对应系统的一个安装包。带 source 或 sources 的 ZIP 供开发者使用，分别包含项目源码、Mac 音视频组件源码和 Windows 组件源码。RiceClick-update.json 供应用读取更新说明，无需手动下载。依赖保留各自许可。自动遮挡、OCR 和转写请人工复核，受保护的音乐平台专用格式会跳过。

## English

Extract the whole Windows x64 ZIP and run RiceClick.exe. Enable Explorer integration in the app or drop files into Home. For macOS 14 and later, drag RiceClick to Applications and use Finder → Services. Switch language at the lower left. All 71 local actions and 10 recipes work without a service key. Windows is unsigned. The universal Mac app is ad-hoc signed and has not been notarized by Apple. Check the source and SHA-256 values before opening.
