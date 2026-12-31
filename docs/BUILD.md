# 构建、验证与发布 · Build and verification

## Windows x64

在 macOS 或 Ubuntu 24.04 x64 构建 Windows 依赖。准备 Python 3.12+、CMake、make 等工具。请使用独立的 Windows 构建目录，避免与同版本的 Mac 产物混放。具体流程见 [Windows 说明](../windows/README.md)。

```sh
python3 windows/build/native.py
python3 windows/build/package.py
```

Copy the helper outputs to .work/native on a clean Windows x64 host or use the manual Windows verification workflow. Run the following steps at the repository root on Windows, after the helpers are in place. The first step assembles a fresh package on the test machine.

```powershell
python windows/build/package.py
python windows/tests/check.py
python windows/build/package.py --archive-only
```

The manual workflow checks out windows-dev, pins the selected source revision across its two jobs and runs the assembled app with generated examples. Its isolated runner also exercises Explorer integration, opens the registered PNG command and removes the test registration. The ZIP is created from the same directory, using its pre-test file manifest. There is no release or write permission. To assemble the matching Windows library sources, use `python3 windows/build/sources.py` on the helper build host. See [Windows component notices](../windows/THIRD_PARTY.md).

## macOS 本机构建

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

Both apps check the stable GitHub release for SupeR1cee/RiceClick. Update the localized bullet lists in the “这次更新” and “What's new” sections of docs/RELEASE.md. Use those notes for the GitHub release body. Run `python3 scripts/release-info.py <output-folder>` to generate the matching RiceClick-update.json fallback. Upload it alongside the two tested installers. Include all files in the final SHA256SUMS. Keep the compact tag format vX.Y.Z and the platform suffixes -Windows-x64.zip and -macOS-universal.dmg. Use the matching repository if publishing a fork.

For a single-platform release, pass `--platform macos` or `--platform windows` and `--previous /path/to/previous/RiceClick-update.json` to scripts/release-info.py. Use the preceding verified official feed. This keeps a single flat entry for the last available installer on the other platform. Each app checks the most recent 30 public releases when the latest version only ships for a different system. Tag individual notes with [Mac] or [Windows] at the start of their bullet to show them on one platform. Untagged notes are shared. Test the feed generator with `python3 tests/release_feed.py`.

For macOS title bar checks, run a debug build and use `build/RiceClick.app/Contents/MacOS/RiceClick --render /path/to/empty-output-directory`. Review the six about-window and task-window captures, including their native frames. Use a standard universal build for packaging.

The optional release prompt uses the official release page. It does not download an installer. GitHub credentials are unnecessary to build or launch either app.

## Optional Developer ID signing and notarization on macOS

1. Use a valid Developer ID Application identity for RICE_SIGN_ID when running both build.sh and scripts/package.sh. The build signs the nested executables and libraries first with the hardened runtime and timestamp. The enclosing app is signed last. The packaging script then signs the image.
2. Test the signed bundle in a separate account or clean Mac. Check both language choices, service registration, an actual image export, an offline transcript and access to a test Keychain entry. Keep API keys out of the repository and logs.
3. When authorized to distribute, use Apple's [notarization guide](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution) to submit the signed disk image with notarytool. Review the result, staple the accepted ticket and validate the final image. A successful local signature verification alone does not prove notarization.
4. Update release notes to reflect the actual signing status. Recreate SHA256SUMS after stapling and verify the files again. Keep the corresponding media sources next to the binaries. Check the intended owner and repository separately before any upload.

The default scripts never submit a file to Apple or publish to GitHub. Developer ID signing uses Apple's timestamp service when explicitly selected.

## Inspect a local image

Run python3 scripts/verify-package.py after packaging the current release. Pass a custom packaging directory as the optional first argument. It checks every source file against the Git index and working tree, compares matching FFmpeg and LAME archives, verifies hashes, mounts the disk image read-only and compares its app with the tested local bundle before running a short self-test. It detaches the image when finished.
