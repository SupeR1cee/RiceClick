# 构建、验证与发布 · Build and verification

## 本机构建

使用 macOS 14 或更高版本及 Apple Command Line Tools。开发验证使用 macOS 15.5、Swift 6.1.2 和 macOS 15.5 SDK，Swift 代码按语言版本 5 编译。准备数 GB 可用空间。首次运行下载由脚本固定校验值的依赖，只展开 Python 安装包，应用使用自己的运行环境。构建过程不安装 Homebrew、系统 Python 或全局软件包。

在项目根目录中运行以下命令。先检查将要运行的脚本，再构建本地副本。

```sh
./build.sh
./scripts/test.sh
```

完成后打开 build/RiceClick.app。需要安装到当前用户的应用程序目录时，先退出正在运行的版本，再运行 ./scripts/replace-local.sh。也可用 ./install.sh 执行构建和安装。安装脚本只迁移标识相符的旧版右键工具，在 build 下备份旧版本。目录里的旧安装备份仅供本机使用。

## Build and test

Use macOS 14+ and Apple Command Line Tools. The initial build downloads dependencies with pinned SHA-256 digests, verifies the PSF package signature and builds the media and speech helpers. The app contains a private runtime. Development tools are unnecessary on the recipient's Mac.

- ./build.sh builds a universal app with local ad-hoc signatures. RICE_DEBUG=1 ./build.sh makes a host-only debug build with a screenshot renderer. Rebuild normally before packaging.
- ./scripts/test.sh exercises the actual bundle, Finder dispatch, recipe validation, local API stand-ins and all 71 tools. Speech fixtures use the macOS Samantha voice. No provider key is needed. On Apple Silicon with Rosetta already installed, RICE_TEST_INTEL=1 ./scripts/test.sh additionally exercises the Intel builds. Translation testing does not replace physical Intel testing.
- python3 scripts/catalog-docs.py refreshes the bilingual action reference and importable recipe examples from the built app. To regenerate the icon from the transparent mascot, run swift scripts/Icon.swift then iconutil -c icns src/assets/RiceBox.iconset -o src/assets/RiceBox.icns.
- Build work stays in .work and build. For a fresh compilation use a fresh checkout. Dependency downloads are cached in .work/downloads. Keep the verified FFmpeg and LAME archives for packaging.
- See [Third-party notices](../THIRD_PARTY.md) and [Privacy](../PRIVACY.md). For an app-only test, run build/RiceClick.app/Contents/MacOS/RiceClick --self-test.

## Local packaging

Use a separate Git repository containing only the intended source files. Review its status and ensure the version in src/Info.plist matches the local vX.Y.Z tag. Run ./scripts/package.sh from a clean checkout after a successful universal build and test. It creates a disk image, a Git source archive, the matching media sources, release notes and SHA-256 manifest in dist/RiceClick-X.Y.Z. An optional first argument selects a new output directory. The packaging script does not upload anything.

RICE_REPOSITORY optionally sets a default public owner/repo in the output bundle. Leaving it unset keeps the repository field blank. Automatic checks remain opt-in. Never place credentials in this field. No remote or GitHub credentials are needed to build or test.

## Before distributing a binary

1. Use a valid Developer ID Application identity for RICE_SIGN_ID when running both build.sh and scripts/package.sh. The build signs the nested executables and libraries first with the hardened runtime and timestamp. The enclosing app is signed last. The packaging script then signs the image.
2. Test the signed bundle in a separate account or clean Mac. Check both language choices, service registration, an actual image export, an offline transcript and access to a test Keychain entry. Keep API keys out of the repository and logs.
3. When authorized to distribute, use Apple's [notarization guide](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) to submit the signed disk image with notarytool. Review the result, staple the accepted ticket and validate the final image. A successful local signature verification alone does not prove notarization.
4. Update release notes to reflect the actual signing status. Recreate SHA256SUMS after stapling and verify the files again. Keep the corresponding media sources next to the binaries. Check the intended owner and repository separately before any upload.

The default scripts never submit a file to Apple or publish to GitHub. Developer ID signing uses Apple's timestamp service when explicitly selected.

## Inspect a local image

Run python3 scripts/verify-package.py after packaging the current release. Pass a custom packaging directory as the optional first argument. It checks every source file against the Git index and working tree, compares matching FFmpeg and LAME archives, verifies hashes, mounts the disk image read-only and compares its app with the tested local bundle before running a short self-test. It detaches the image when finished.
