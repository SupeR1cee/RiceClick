#!/bin/bash
# Build external command-line tools, LGPL build, with macOS-specific export list correction.
set -euo pipefail
cd "$(dirname "$0")/.."
D="$PWD/.work/downloads"
OUT="$PWD/.work/media"
mkdir -p "$D" "$OUT"/{bin,lib,licenses}
download() {
    if ! test -f "$D/$1"; then curl --fail --location --proto '=https' --proto-redir '=https' --retry 3 -o "$D/$1.new" "$2"; mv "$D/$1.new" "$D/$1"; fi
    (cd "$D"; echo "$3  $1" | shasum -a 256 -c -)
}
download lame-3.100.tar.gz https://downloads.sourceforge.net/project/lame/lame/3.100/lame-3.100.tar.gz ddfe36cab873794038ae2c1210557ad34857a4b6bdc515785d1da9e175b1da1e
download ffmpeg-8.1.4.tar.xz https://ffmpeg.org/releases/ffmpeg-8.1.4.tar.xz 8155bdaf6640bfcec206d543a152832d1737a225eb64edf7d9e4f912f0f04bac
T=$(mktemp -d /tmp/ricebox-media-XXXXXXXX)
trap 'rm -rf "$T"' EXIT
export MACOSX_DEPLOYMENT_TARGET=14.0
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
for arch in arm64 x86_64; do
    cd "$T"; dir="$T/$arch"; mkdir -p "$dir"; cd "$dir"
    tar -xzf "$D/lame-3.100.tar.gz"
    prefix="$dir/out"
    cd lame-3.100
    # macOS ld rejects the removed lame_init_old entry; adjust only the export list.
    sed -E -i '' '/^lame_init_old$|^hip_|^lame_decode/d' include/libmp3lame.sym
    cpu=$arch; [ "$cpu" != arm64 ] || cpu=aarch64
    flags="-arch $arch -mmacosx-version-min=14.0 -O2"
    # Use an explicit non-host build triple to avoid running target programs.
    CFLAGS="$flags" LDFLAGS="-arch $arch -Wl,-headerpad_max_install_names" CC=clang ./configure --build=x86_64-pc-linux-gnu --host="$cpu-apple-darwin" --prefix="$prefix" --disable-static --enable-shared --disable-frontend --disable-decoder --disable-gtktest --disable-mp3x --disable-nasm --disable-cpml --disable-mp3rtp
    make -j4
    make install
    cp COPYING "$OUT/licenses/LICENSE-LAME.txt"
    cd "$dir"
    tar -xf "$D/ffmpeg-8.1.4.tar.xz"
    cd ffmpeg-8.1.4
    ./configure --prefix="$prefix" --enable-cross-compile --target-os=darwin --arch="$cpu" --cc=clang --cxx=clang++ --objcc=clang \
      --disable-autodetect --enable-shared --disable-static --disable-network --disable-gpl --disable-nonfree --disable-version3 \
      --disable-x86asm --disable-doc --disable-debug --disable-ffplay --disable-avdevice --disable-devices --disable-debug \
      --disable-protocols --enable-protocol=file,pipe,fd --disable-demuxer=concat,hls,dash,live_flv,image2,tee,sdp,rtsp \
      --enable-libmp3lame --enable-videotoolbox --enable-audiotoolbox --enable-zlib --enable-bzlib --disable-iconv --extra-libs="-lz -lbz2" \
      --extra-cflags="$flags -I$prefix/include" --extra-ldflags="-arch $arch -Wl,-headerpad_max_install_names -L$prefix/lib" \
      --install-name-dir='@rpath'
    make -j"${RICE_JOBS:-5}"
    make install
    cp COPYING.LGPLv2.1 "$OUT/licenses/LICENSE-FFmpeg.txt"
    cp LICENSE.md "$OUT/licenses/FFmpeg-license-notes.md"
    mkdir -p "$OUT/$arch"/{lib,bin}
    for exe in ffmpeg ffprobe; do cp "$prefix/bin/$exe" "$OUT/$arch/bin/$exe"; done
    # Keep only major-version dylibs, normalize all load commands.
    for d in "$prefix"/lib/lib*.[0-9]*.dylib; do
        f=$(basename "$d")
        if [[ "$f" =~ ^lib[a-zA-Z0-9]+\.[0-9]+\.dylib$ ]]; then cp -L "$d" "$OUT/$arch/lib/$f";fi
    done
    for f in "$OUT/$arch/bin/"* "$OUT/$arch/lib/"*;do
        if [[ "$f" == *.dylib ]];then install_name_tool -id "@rpath/$(basename "$f")" "$f";else install_name_tool -add_rpath @executable_path/../Frameworks "$f";fi
        otool -L "$f" | awk '/^\t/{print $1}' | grep -F "$prefix" | while read -r d;do
            install_name_tool -change "$d" "@rpath/$(basename "$d")" "$f"
        done || :
    done
done
cd "$OUT"
for f in arm64/bin/* arm64/lib/*;do
    target=${f#arm64/}
    lipo -create "$f" "x86_64/$target" -output "$target"
    codesign -f -s - "$target"
    lipo "$target" -verify_arch x86_64 arm64
done
ln -sfn lib Frameworks
./bin/ffmpeg -version
./bin/ffprobe -version
