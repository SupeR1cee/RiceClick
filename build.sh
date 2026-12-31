#!/bin/bash
# The machine that builds RiceClick needs macOS and Apple Command Line Tools.
# The packaged app does not require development tools.
set -euo pipefail
cd "$(dirname "$0")"
export MACOSX_DEPLOYMENT_TARGET=14.0
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
mkdir -p build .work
id="${RICE_SIGN_ID:--}"
app="$PWD/build/RiceClick.app"
if [[ -L "$app" || ( -e "$app" && ! -e "$app/Contents/Info.plist" ) ]]; then echo 'Invalid build output directory.' >&2;exit 1;fi
# Rebuild only the components whose source inputs have changed.
fingerprint() { shasum -a 256 "$@" | shasum -a 256 | cut -d ' ' -f1; }
py_id="$(fingerprint scripts/python-runtime.py scripts/wheels.lock.json src/runner.c)"
media_id="$(fingerprint scripts/media-runtime.sh)"
speech_id="$(fingerprint scripts/speech-runtime.sh)"
if [[ ! -x .work/python/MacOS/RiceEngine || "$(cat .work/python.id 2>/dev/null || :)" != "$py_id" ]];then
    python3 scripts/python-runtime.py
    echo "$py_id" >.work/python.id
fi
if [[ ! -x .work/media/bin/ffmpeg || ! -x .work/media/bin/ffprobe || ! -f .work/media/lib/libavformat.62.dylib || "$(cat .work/media.id 2>/dev/null || :)" != "$media_id" ]];then
    scripts/media-runtime.sh
    echo "$media_id" >.work/media.id
fi
if [[ ! -x .work/speech/RiceSpeech || ! -f .work/speech/ggml-base-q5_1.bin || "$(cat .work/speech.id 2>/dev/null || :)" != "$speech_id" ]];then
    scripts/speech-runtime.sh
    echo "$speech_id" >.work/speech.id
fi
python3 src/catalog.py
tmp=$(mktemp -d "$PWD/.work/assembly.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
pack="$tmp/RiceClick.app"
dst="$pack/Contents"
r="$dst/Resources"
bin="$dst/MacOS"
mkdir -p "$r" "$bin" "$dst/Frameworks"
ditto .work/python "$dst"
ditto .work/media/bin "$bin"
ditto .work/media/lib "$dst/Frameworks"
ditto .work/media/licenses "$r/licenses"
cp .work/speech/{Whisper.txt,whisper.cpp.txt} "$r/licenses/"
cp .work/speech/RiceSpeech "$bin/"
cp .work/speech/ggml-base-q5_1.bin "$r/"
cp src/Info.plist "$dst/"
cp src/{catalog,common,documents,engine,files,media,photos,plan}.py src/{catalog,music}.json "$r/"
cp src/assets/RiceBox.icns "$r/RiceClickApp.icns"
cp src/assets/Mascot.png "$r/"
cp LICENSE "$r/licenses/RiceClick-MIT.txt"
cp 使用说明.md "$r/使用说明.txt"
cp docs/guide-en.md "$r/Guide.txt"
cp THIRD_PARTY.md "$r/licenses/README.txt"
if [ -d src/en.lproj ];then cp -R src/*.lproj "$r/";fi
flags=(-swift-version 5 -module-cache-path "$PWD/.work/SwiftCache")
targets=(arm64 x86_64)
if [ "${RICE_DEBUG:-0}" = 1 ];then
 flags+=(-D DEBUG -whole-module-optimization);targets=("$(uname -m)")
else flags+=(-O -whole-module-optimization);fi
for arch in "${targets[@]}";do
 echo "Compiling $arch"
 swiftc "${flags[@]}" -target "$arch-apple-macos14.0" src/App/*.swift src/main.swift -o "$tmp/RiceClick.$arch"
 swiftc "${flags[@]}" -target "$arch-apple-macos14.0" src/vision.swift -o "$tmp/RiceVision.$arch"
done
for t in RiceClick RiceVision;do
 if [ "${#targets[@]}" -gt 1 ];then
  lipo -create "$tmp/$t.arm64" "$tmp/$t.x86_64" -output "$bin/$t"
 else cp "$tmp/$t.${targets[0]}" "$bin/$t";fi
done
find "$dst" -name '.DS_Store' -delete
find "$dst" -name '__pycache__' -type d -prune -exec rm -rf {} +
find "$dst" -type f -exec chmod go-w {} +
plutil -lint "$dst/Info.plist"
if [[ -n "${RICE_REPOSITORY:-}" ]];then
 [[ "$RICE_REPOSITORY" =~ ^[a-zA-Z0-9][a-zA-Z0-9-]{0,38}/[a-zA-Z0-9][.a-zA-Z0-9_-]{0,99}$ && "$RICE_REPOSITORY" != *..* ]] || exit 4
 plutil -replace RiceRepository -string "$RICE_REPOSITORY" "$dst/Info.plist"
fi
args=(--force --sign "$id")
if [[ "$id" != "-" ]];then args+=(--timestamp --options runtime);fi
if [[ "$id" != "-" ]];then
 while IFS= read -r -d '' f;do codesign "${args[@]}" "$f";done < <(find "$dst/Frameworks" -type f -print0)
fi
# The main executable is signed together with the enclosing app, after all nested code.
for f in "$bin/"*;do
 [[ "$f" == "$bin/RiceClick" ]] && continue
 codesign "${args[@]}" "$f"
done
codesign "${args[@]}" "$pack"
codesign --verify --deep --strict "$pack"
if [[ "${RICE_DEBUG:-0}" != 1 ]];then python3 scripts/verify-runtime.py "$pack";fi
if [ -e "$app" ];then
 [[ "$(plutil -extract CFBundleIdentifier raw "$app/Contents/Info.plist")" = cn.ricelab.riceclick ]] || exit 3
 mv "$app" "$tmp/previous.app"
fi
if ! mv "$pack" "$app";then
 if [[ -d "$tmp/previous.app" && ! -e "$app" ]];then mv "$tmp/previous.app" "$app";fi
 exit 1
fi
echo "Build: $app"
