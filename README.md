<p align="center">
  <img src="docs/images/app-icon.png" width="116" alt="RiceClick">
</p>

# RiceClick 米粒右键

**[下载 Mac 正式版 v1.0.0 · DMG](https://github.com/SupeR1cee/RiceClick/releases/download/v1.0.0/RiceClick-1.0.0-macOS-universal.dmg)**　·　[中文安装图解 · PDF](https://github.com/SupeR1cee/RiceClick/releases/download/v1.0.0/RiceClick-1.0.0-Install-zh.pdf)　·　[发布说明与校验文件](https://github.com/SupeR1cee/RiceClick/releases/tag/v1.0.0)

支持 macOS 14 及以上，Apple 芯片和 Intel 共用一个安装包。**本版使用临时签名，未经过 Apple 公证**，首次打开可能被 macOS 拦截。请先核对下载来源和[文件校验值](https://github.com/SupeR1cee/RiceClick/releases/download/v1.0.0/SHA256SUMS)。若系统提示文件已损坏或含恶意软件，请停止安装。

**在访达选中文件，右键就能处理。** 米粒右键是 RiceBox 系列的 Mac 文件工具。有人交来 20 张大小不一的照片？你可以一次限宽、压缩、编号，再拿到一份和成品对应的 Excel 清单。原文件留在原处。

[English](docs/README.en.md) · [使用说明](使用说明.md) · [全部 71 项本机工具](docs/actions.md) · [隐私](PRIVACY.md) · [构建与测试](docs/BUILD.md)

<img src="docs/images/general-zh.png" width="820" alt="米粒右键主窗口，左侧选择设置，右侧设置保存位置、对比和推荐">

## 用它做什么

| 选中 | 右键可以做的事 |
| --- | --- |
| 图片、截图 | 压到 500 KB、去背景、拼图、打水印、OCR、提取表格、遮挡敏感信息 |
| 视频、录音 | 检查音轨和分辨率、生成联系表、控制体积、提取 MP3、离线转字幕 |
| PDF、Word、表格 | 合并和拆分、扫描件识字、对比正文、汇总 Excel |
| 文件夹 | 照示例编号、按类型或月份分类、生成清单、查重、打包 |
| 一段文字 | 选用自己的模型翻译、校对、整理待办，或结合文件内容继续追问 |

## 两种快捷方式

**说一句话。** 例如「把封面转成 JPG，宽度 900，再压到 500 KB」。常见要求能在本机直接识别。按 ⌘ 回车后先检查步骤，再点执行。

**存为常用动作。** 从 10 个内置组合开始，按需调整最多 12 步。可以从左到右处理上一份结果，也可以让每项操作分别使用原件。[动作示例](examples/)可导入，分享前请核对其中的自定义文字。

<p>
  <img src="docs/images/command-zh.png" width="34%" alt="多行要求输入框">
  <img src="docs/images/recipe-zh.png" width="63%" alt="常用动作编辑界面">
</p>

## 安装与使用

- 适用于 macOS 14 或更新版本。通用构建包含 Apple 芯片与 Intel 两种架构。
- 可以从[源码构建](docs/BUILD.md)。如果已取得可信的安装镜像，将 RiceClick 拖入应用程序。只留一个活动副本。对外分发前请核对签名和公证状态。
- 打开主窗口，点「选文件试试」或直接拖入文件。在访达选中文件后，右键找到「RiceClick 米粒右键」或「服务」。左下角切换中英文。
- 本机动作与离线字幕不需要安装 Python、FFmpeg 或配置密钥。AI 可选，支持 18 个服务预设、3 个自定义配置位和 6 种接口协议。接口模板需要填入实际可用的地址与模型。每次发送 AI 请求前可核对内容和地址。

## 使用前请留意

应用按任务新建结果目录。自动遮挡、OCR、字幕和 AI 回答请再检查。音乐平台专用下载格式会提示并跳过。只有主动设置仓库并选择检查时才会访问 GitHub，默认不检查更新。

[发布说明](docs/RELEASE.md) · [版本记录](CHANGELOG.md) · [品牌和旧版数据](docs/品牌与兼容性.md) · [安全说明](SECURITY.md)

RiceClick © 2026 SupeR1cee · [MIT](LICENSE)。依赖保留各自许可，二进制分发请同时提供[第三方组件说明和对应音视频源码](THIRD_PARTY.md)。
