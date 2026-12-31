# 版本记录 · Changelog

## 1.1.2

- Mac 工作台和任务弹窗改用系统标题栏，标题和窗口按钮有固定底色，内容区仍可切换毛玻璃。增加包含窗口边框的浅色、深色和关闭毛玻璃三组检查。
- 两个平台按系统、架构、文件名、版本号及上传状态筛选安装包。若最近一次只发了另一平台的版本，会从近期发行记录中找出本机可用的正式版。
- 更新说明支持按平台展示。单平台发布时，备用说明文件可携带另一平台最近的有效版本。

Native title bars on macOS keep the title readable. Both apps now match finished installers to the current platform and release, with history lookup if another platform shipped more recently.

## 1.1.1

- 自动查询官方 GitHub 正式版。打开主窗口时如有新版本，会显示当前版本、最新版本和对应语言的更新说明，无需配置仓库。可以稍后再看，或打开发布页自行下载。
- 首次提供 Windows x64 便携版。支持文件资源管理器的右键入口、发送到、拖放和多选，支持中英文。设置中可以查看图片、视频和文件夹的快捷操作。
- Mac 新增工作台和六项常用工具入口。两端都支持毛玻璃界面和中英文分段切换，也可关闭毛玻璃。
- Windows 版加入本地文字识别、主体提取、转写和媒体处理。两个系统共用 71 项操作与 10 个内置动作，识别、排版和编码结果可能不同。
- Windows 用当前用户的 DPAPI 保存密钥。Mac 继续使用钥匙串。模型请求前会展示目标和内容。

Windows x64 joins macOS. The main window checks for stable, platform-specific releases and shows localized changes on launch. Both versions offer a bilingual workbench, optional frosted surfaces, local file actions and contextual shortcuts. Windows supports per-user Explorer integration and Send to. See [the v1.1.1 notes](docs/RELEASE.md) for download, testing and signing details.

## 1.0.0

- RiceClick 米粒右键采用 RiceBox 系列的蓝白图标。启动台使用带留白的圆角图标，应用内只显示透明背景的角色。
- Mac 中英文设置窗口支持拖放、选文件、置顶与隐藏动作、设置输出位置及清理历史。
- 71 项本机操作，10 个内置常用动作。新增按顺序和分别处理、导入导出、运行前预览、进度和取消。
- 视频预检可显示缺音轨的文件名。字幕识别、文档提取和媒体处理在本机运行。不能解码的专用音乐文件会提示并跳过。
- 18 个模型服务预设、3 个自定义位和 6 种请求协议。发送前显示内容。密钥保存在系统钥匙串。
- 兼容旧 RiceBox 动作、结果目录和本机设置。更新仓库默认留空。应用提供 Apple Silicon 和 Intel 通用构建。

This version introduces a bilingual settings window, 71 offline actions, 10 editable presets, sequential and independent plans, local speech transcription, media checks, optional AI with preview, a universal macOS build and support for legacy RiceBox recipes.
