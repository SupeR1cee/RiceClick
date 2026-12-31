# RiceClick 米粒右键 1.0.0

选几张图片试试「投稿配图」，或选一段视频做「视频交付检查」。在访达打开右键菜单，点「RiceClick 米粒右键」。如果服务尚未出现，打开应用，把文件拖进窗口也可以。

- macOS 14 及以上。通用版包含 Apple 芯片和 Intel 两种架构。左下角切换简体中文和 English。
- 71 个本机工具，10 个内置动作，单个组合最多 12 步。无需配置模型即可压缩图片、转音频、生成字幕和整理文档。
- 可选 AI 服务使用个人密钥或本地模型。每次发送前核对地址与内容。数据和费用政策由所选服务商决定。
- 自动遮挡和 OCR 请人工检查，专用加密音乐下载格式不支持转换。系统右键服务名称跟随 macOS 的语言设置。
- 本次本地构建采用临时签名，尚未使用 Developer ID 签名或提交 Apple 公证。适合本机验证。若向其他人提供下载，请改用经过签名和公证的安装包，或分享可自行构建的源码。请保留完整许可和对应音视频源码。

## Files

| 文件 | 用途 |
| --- | --- |
| RiceClick-1.0.0-macOS-universal.dmg | 本地验证用的安装镜像。将应用拖入 Applications |
| RiceClick-1.0.0-source.zip | RiceClick 源码、测试、中英文说明和可导入的示例 |
| RiceClick-1.0.0-media-sources.zip | 对应 FFmpeg 和 LAME 源码、构建脚本及许可 |
| SHA256SUMS | 在同一目录运行 shasum -a 256 -c SHA256SUMS 可核对文件完整性 |

## English

RiceClick 1.0.0 targets macOS 14 and later on Apple Silicon and Intel. Use Finder → Services → RiceClick Actions or drop files into the settings window. Local actions work without API keys. AI requests require review. Check OCR and automatic redaction manually. Proprietary protected audio downloads are unsupported.

This local image is ad-hoc signed and has not been notarized. Use reviewed source for local builds. Before broad distribution, sign and notarize the app and image, update these notes and checksums, and provide the matching media source archive alongside binaries. No repository is preconfigured.
