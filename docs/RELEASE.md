# RiceClick 米粒右键 v1.1.0 · Windows 与 Mac 正式版

**[下载 Windows x64 版](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.0/RiceClick-1.1.0-Windows-x64.zip)**　 **[下载 Mac 通用版](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.0/RiceClick-1.1.0-macOS-universal.dmg)**　 [图文安装指南](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.0/RiceClick-1.1.0-Install-zh.pdf)　 [校验值](https://github.com/SupeR1cee/RiceClick/releases/download/v1.1.0/SHA256SUMS)

## 这次更新

- Windows 首发。单选用资源管理器右键，多选可用「发送到 → RiceClick」。在应用里可以分别查看图片、视频、文件夹的快捷菜单。
- Mac 新增工作台。图片压缩、图片转文字、转 MP3、视频检查、合并 PDF、批量改名都可以直接点开。
- 两端都可以切换毛玻璃效果。简体中文和 English 并排显示，点一下即可切换。
- 71 项本机工具和 10 组常用动作可离线使用。AI 为可选功能，连接自己的服务前请检查发送的文字和费用。

## 第一次打开

**Windows 10 22H2 / 11，x64**　把 ZIP 完整解压到固定目录，运行 RiceClick.exe，进入「右键菜单」点「启用右键入口」。Windows 11 可能要先点「显示更多选项」。移动或删除程序前请移除入口。[Windows 使用说明](https://github.com/SupeR1cee/RiceClick/blob/v1.1.0/windows/README.md)

**macOS 14 及以上**　打开 DMG，把 RiceClick 拖到「应用程序」。打开一次后，在访达右键或「服务」中选择 RiceClick。升级前请先退出旧版，只保留一个使用中的副本。[Mac 使用说明](https://github.com/SupeR1cee/RiceClick/blob/v1.1.0/使用说明.md)

Windows 包没有发布者签名。Mac 包使用本地临时签名，未通过 Apple 公证。请先核对来源与 SHA256SUMS。遇到恶意软件、文件损坏或校验不一致等提示时请停止安装，保留系统防护。

## 测试范围和附件

Windows 包在 GitHub 托管的 Windows Server 2025 x64 上验证。[查看测试记录](https://github.com/SupeR1cee/RiceClick/actions/runs/52922189887)。不同版本的 Windows 菜单、系统提示和显示效果可能不同。Mac 在 Apple 芯片上验证，Intel 版本通过 Rosetta 测试。模型使用模拟数据验证，实际可用性由服务商、模型和账户决定。

日常安装只需选择对应系统的一个安装包。带 source 或 sources 的 ZIP 供开发者使用，分别包含项目源码、Mac 音视频组件源码和 Windows 组件源码。依赖保留各自许可。自动遮挡、OCR 和转写请人工复核，受保护的音乐平台专用格式会跳过。

## English

Extract the whole Windows x64 ZIP and run RiceClick.exe. Enable Explorer integration in the app or drop files into Home. For macOS 14 and later, drag RiceClick to Applications and use Finder → Services. Switch language at the lower left. All 71 local actions and 10 recipes work without a service key. Windows is unsigned. The universal Mac app is ad-hoc signed and has not been notarized by Apple. Check the source and SHA-256 values before opening.
