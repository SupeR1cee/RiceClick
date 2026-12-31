# 隐私与数据 · Privacy

## 处理文件时

- 本机动作读取所选文件或目录。选择目录会递归读取，跳过隐藏项、符号链接、常见程序包及旧的结果文件夹。主动设置图片水印还会读取选定的水印图片。
- 处理时在本地创建临时文件。完成后保存到新目录。正常取消会清理任务临时文件。断电或强制终止后可能留下临时文件。选择 iCloud 等同步目录时，云端同步由对应服务处理。
- 历史记录默认开启，最多 40 条，含时间、步骤、参数、输出路径、计数和用于撤销的校验信息。不记录模型聊天或 API Key。水印、文件夹名称、搜索词等参数可能包含个人信息。关闭历史会清空这些记录，不删除成品或主动保存的动作。
- 语言、固定保存位置、服务地址、模型 ID、菜单选择、参考参数和常用动作在本机保存。Mac 使用系统钥匙串。Windows 使用当前用户的 DPAPI 在本机加密保存密钥。两端均按服务、协议和地址区分。请勿在地址或参数中填写密钥。仅在你调用剪贴板命令时读取其内容。
- Windows 的设置和历史存放在 %LOCALAPPDATA%\RiceClick，密钥在 keys 子目录。启用右键时仅为当前用户注册资源管理器入口并创建「发送到」快捷方式。卸载前请先移除入口，按需移除密钥、设置和历史。
- Mac 旧版 RiceBox 右键应用的相关设置可在首次启动时迁移。未迁移旧版更新仓库或自动检查偏好。钥匙串继续使用 RiceBox AI 服务名。卸载前可在「模型与密钥」按需移除，卸载应用不会自动删除钥匙串或偏好。

## 发生联网的情况

1. 测试连接会在确认后向指定地址发送简短问候。模型可能按使用量计费。不要使用不信任的服务地址。
2. 一句话任务需要模型时，确认后发送你的要求、文件格式与数量统计、工具和参数说明。不会自动附带文件路径或文件内容。你自己粘贴的文字会成为要求的一部分。
3. 文件问答、会议纪要、文档归类等操作先在本机提取文字、语音转写或媒体参数，只在你确认后发送窗口展示的材料和任务。追问会包含上一轮相关文字。核对实际内容后再确认，尤其是合同、发票和私人记录。
4. 两端打开主窗口时默认向 GitHub 查询 SupeR1cee/RiceClick 的最新公开正式版。若最新版不含本机适用的安装包，应用会查询近期公开发行记录。版本接口不可用或需要核对历史版本时，应用也可读取该发行版的 RiceClick-update.json 说明文件。GitHub 会收到一般网络请求信息（如 IP 地址）。请求不附带所选文件、路径、聊天、模型密钥或账户凭证。单独通过右键处理文件不会触发版本检查。可以在「关于与更新」关闭启动检查或手动检查，点击查看下载才会打开浏览器。没有自动安装、使用统计或广告 SDK。

## English

Selected inputs, watermarks, generated previews and results are processed locally. Folder selection includes subfolders. A normal cancellation removes staging files. Sudden termination can leave temporary files. Cloud folders can be synced by their providers. Clipboard contents are read on explicit request.

Preferences include paths you set, menu choices, service URLs, model names, recipes and reference parameters. Local run history is enabled by default for up to 40 entries, including output paths, timestamps, counts, action parameters and an undo check. Parameters can contain sensitive text. Turning history off clears it. Keys use the macOS Keychain or the current Windows user's DPAPI. Windows stores settings, history and encrypted keys under %LOCALAPPDATA%\RiceClick. Enabling the menu adds per-user Explorer commands and a Send To shortcut. Remove them from the app before uninstalling. The former RiceBox Finder app's compatible settings migrate once. Its update repository and auto-check preference do not migrate. Uninstalling leaves preferences and keys in place.

Confirming a connection test sends a short greeting. AI planning sends instructions, format counts and available operations. File questions, grouping or meeting notes can send the displayed extracted material and follow-up context. Check the destination, contents and provider terms before sending. Remote model traffic requires HTTPS. HTTP is allowed only for a local loopback address. No analytics or advertising SDKs are included. By default opening the main window requests public release metadata from SupeR1cee/RiceClick via GitHub. If it lacks a compatible installer, RiceClick may check recent public releases. The latest release’s RiceClick-update.json is a fallback when metadata or release history is unavailable. GitHub receives ordinary connection information such as an IP address. No selected files, paths, chat text, keys or account credentials are attached. Disable launch checks or check manually under About & Updates. Opening the file menu alone does not trigger a release check. Downloads and installation are manual.
