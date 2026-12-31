# 第三方组件 · Third-party components

RiceClick 自有代码与界面资源采用 MIT 许可。随应用提供的第三方组件保留各自的许可与署名。完整许可文本随应用放在 Contents/Resources/licenses，部分软件包另附许可证于 Contents/Resources/vendor。请随二进制包同时提供下述音视频源码包。

The [MIT license](LICENSE) covers the RiceClick project. Dependencies retain their own terms and notices. In the app, open About & Updates → Licenses & dependencies. Additional wheel notices remain under Contents/Resources/vendor.

## Media components and corresponding source

This software uses libraries from the [FFmpeg](https://ffmpeg.org/) project under the [LGPL 2.1](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html). RiceClick invokes separate ffmpeg and ffprobe programs. They use dynamically linked libraries, including the [LAME](https://lame.sourceforge.io/) MP3 encoder. RiceClick does not restrict replacement, modification, or debugging of these libraries. See the original notices in LICENSE-FFmpeg.txt, FFmpeg-license-notes.md and LICENSE-LAME.txt in the bundle.

- FFmpeg 8.1.4 uses the [upstream archive](https://ffmpeg.org/releases/ffmpeg-8.1.4.tar.xz). No source edits. The build disables GPL, nonfree, version3, network and auto-detected optional dependencies. It enables external libmp3lame and Apple VideoToolbox and AudioToolbox. See the script for exact flags.
- LAME 3.100 uses the [upstream archive](https://downloads.sourceforge.net/project/lame/lame/3.100/lame-3.100.tar.gz). The build disables the decoder and frontend. RiceClick contributors modified the macOS export list on 2026-12-31 by excluding the missing lame_init_old, hip_ and lame_decode entries. The build script applies this change. The upstream archive is unmodified.
- The matching RiceClick-VERSION-media-sources.zip accompanying the binary includes both upstream archives, their license texts and scripts/media-runtime.sh. The script verifies SHA-256 before extraction. The [FFmpeg project provides redistribution information](https://ffmpeg.org/legal.html).

To rebuild or change the media libraries, extract that ZIP, place its two archives in .work/downloads at the root of the RiceClick source tree, and run scripts/media-runtime.sh on a Mac with Apple Command Line Tools. Make local changes in the script after the corresponding extraction step. Then run ./build.sh to assemble and sign a local app with the rebuilt components. The command-line tools live in Contents/MacOS and the matching dynamic libraries in Contents/Frameworks. Rebuild the app after edits to preserve the integrity of its signature. A public distributor should make the matching source package available alongside each binary and review applicable terms for its own distribution.

## Offline speech

[whisper.cpp 1.9.6](https://github.com/ggml-org/whisper.cpp/tree/v1.9.6) and the [Whisper](https://github.com/openai/whisper) model are distributed under their respective MIT licenses. The bundled CPU helper uses the multilingual [base quantized model](https://huggingface.co/ggerganov/whisper.cpp/blob/main/ggml-base-q5_1.bin). Notices are in whisper.cpp.txt and Whisper.txt. No speech server or runtime model download is required. CMake is used only during compilation.

## Local document and image runtime

- The isolated [CPython 3.14.10 runtime](https://www.python.org/downloads/release/python-31410/) is based on the PSF macOS package. RiceClick uses selected standard-library modules, relocates native dependencies, and embeds a fixed entry point. See Python-3.14.10.txt for license and notices.
- [Pillow](https://python-pillow.org/), [lxml](https://lxml.de/), [openpyxl](https://openpyxl.readthedocs.io/), [python-docx](https://python-docx.readthedocs.io/), [pypdf](https://pypdf.readthedocs.io/), [qrcode](https://pypi.org/project/qrcode/), [defusedxml](https://pypi.org/project/defusedxml/), [et_xmlfile](https://pypi.org/project/et-xmlfile/) and [typing_extensions](https://pypi.org/project/typing-extensions/) are packaged from pinned wheels. See scripts/wheels.lock.json for the exact filenames, sources and checksums. Their original notices accompany the app.
- Frameworks supplied by macOS remain part of the OS. AppKit, SwiftUI, Vision, PDFKit, Core Text, Image I/O, AV frameworks and Security are used on the device.
