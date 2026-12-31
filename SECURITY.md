# 安全说明 · Security

本机服务忽略模型返回的脚本和未列出的动作。普通用户、动作文件和模型建议使用同一套参数校验。在预览后，如果输入列表或检查到的文件元数据有变化，应用会要求重新预览。输出写入新目录。撤销需要确认，并根据保存的文件信息检查变化。请始终保留重要文件的独立备份。

AI 服务地址仅接受 HTTPS 或本机回环地址。不会跟随 HTTP 重定向。测试接口使用本机模拟服务器。日志、报告和截图不应包含密钥、真实合同或其他个人数据。

如要报告问题，请提供 Windows 或 macOS 版本、应用版本、最少复现步骤和可公开的样例。不要在公开 issue 中发布密钥、个人文件或未修复的敏感细节。如果所在仓库启用了 GitHub 私密漏洞报告，可通过该入口提交。

RiceClick checks recipes against an allowlist of operations and validates parameters locally. It does not execute model-supplied code. Run results are staged in a fresh directory. Changes to the input metadata invalidate the preview. Undo asks for confirmation and checks recorded output metadata before moving a folder to Trash. Keep independent backups of important files.

Use trusted endpoints only. Remote models require HTTPS. User-supplied API keys are scoped by provider, protocol and base address in the macOS Keychain or via Windows DPAPI. HTTP redirects are denied. Review exported recipes, output reports and screenshots before sharing. For sensitive findings, use the repository's private vulnerability report option where available. Do not post secrets, private documents or sensitive reproduction details in public.
