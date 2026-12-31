# RiceClick 米粒右键 · Windows x64

支持 64 位 Windows 10（22H2）和 Windows 11。建议使用 Windows 11。无需单独安装 Python、Office 或 FFmpeg。

1. 从 SupeR1cee/RiceClick 的 Releases 选择 Windows-x64.zip，在 Windows 文件资源管理器中右键选「全部解压」。不要在压缩包里运行，也不要单独移动 EXE。
2. 把整个 RiceClick 文件夹放到固定的本机位置，例如用户目录里的 Apps 文件夹。双击 RiceClick.exe。未使用商业代码签名证书，系统可能提醒未知发布者。请核对来源与 SHA256SUMS。遇到安全软件报毒、文件损坏或校验不符时请停止，不要关闭安全防护。
3. 如遇 MSVCP140 系列组件缺失，请从微软官方页面安装适用于 x64 的 Visual C++ 运行库，再重试。https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist
4. 主窗口可直接拖入文件或文件夹。左下角可切换简体中文与 English。在「通用设置」调整毛玻璃、预览、推荐和保存位置。
5. 打开「右键菜单 → 启用右键入口」。单选文件、文件夹或文件夹背景后右键找 RiceClick，Windows 11 通常在「显示更多选项」中。多选时用「发送到 → RiceClick」，也可将多份文件拖到主窗口。想先看看不同类型的快捷操作，在「右键菜单」点图片、视频或文件夹。
6. 首次体验可选一张普通 PNG，点「用一句话处理」输入「图片压到 500 KB」。按 Ctrl+Enter 确认计划，查看输出位置，再点执行。每次创建新目录，原件保留。
7. 如需问答，先在「模型与密钥」选择服务、协议、地址、自己的模型名和 API Key。只接受远程 HTTPS 或本机回环地址。调用前核对文本与目的地，可能计费。密钥只在本机为当前 Windows 用户加密保存。不要分享设置文件夹。
8. 移动、升级或卸载前先在「右键菜单」移除入口。退出后再移动或删除程序文件夹。个人设置位于 %LOCALAPPDATA%\RiceClick，按需清空历史、移除密钥。输出文件不会随卸载删除。

Windows 版的 OCR、抠图和人脸识别使用本地模型。结果请人工复核。专用受保护音频跳过，旧 .doc 先另存为 .docx。目录遍历跳过链接和目录联接。请在本地磁盘操作，不要选网络共享路径。批量操作和语音识别需留足临时空间。图片对比为单步预览，压缩后可能缩小尺寸。文档转 PDF 为纯文本重排。

## 更新提醒

打开工作台时，RiceClick 默认在后台读取 SupeR1cee/RiceClick 的 GitHub 正式版本号和更新说明。如果最新发行版只包含 Mac 安装包，会在最近的正式版中查找 Windows x64 安装包。只在有适用的新版本时，弹窗会列出版本、改动和下载入口。选「稍后提醒」会在下次打开时再次检查。「查看下载」只打开对应的 GitHub 发布页面。可在「关于与更新」手动检查或关闭启动检查。右键处理文件时不会单独发起版本检查。检查更新不上传文件、路径或模型密钥。

## English

Extract the whole Windows-x64 ZIP to a stable folder on a local drive. Launch RiceClick.exe, then switch the language at bottom left. If MSVCP140.dll is missing, install the Microsoft Visual C++ x64 Redistributable from Microsoft. Unsigned builds may trigger warnings. Verify the publisher and checksums first and keep security protections on.

Use Choose files, drop onto the window or opt into Explorer integration under Explorer menu. For Windows 11 try Show more options. For multiple files use Send to → RiceClick. Remove the menu before moving or deleting the portable directory. User settings remain in %LOCALAPPDATA%\RiceClick. The Windows user protects stored keys with DPAPI.

Local actions work without a key. Review the address, material and any costs before optional AI requests. Double-check OCR, redactions and transcription. Protected music formats are skipped. Convert legacy .doc files to .docx first.

On launch, the main window checks public GitHub release metadata in the background. A release for Mac alone is skipped. RiceClick looks for the latest compatible Windows x64 installer and shows its changes if a newer version is available. Choose View download to open its release page or Remind me later to defer to the next launch. Control this under About & updates. The check sends no local files, paths or model keys. Nothing installs automatically.

## Build

On recent macOS or Ubuntu x64 with Python 3.12+, make and CMake, run from the repository root:

    python3 windows/build/native.py
    python3 windows/build/package.py --zip

The first command builds the helper executables from the locked sources, the second downloads verified Windows wheels and embedded CPython. The folder build/windows/RiceClick is portable. Run python windows/tests/check.py on a Windows x64 test machine. The opt-in manual GitHub check uses generated files and no provider accounts.
