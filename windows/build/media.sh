#!/usr/bin/env bash
# Build LGPL shared FFmpeg libraries, OpenH264 and LAME for Windows x64.
set -euo pipefail
: "${CACHE:?}" "${OUT:?}" "${BUILD_DIR:?}"
export LC_ALL=C
cd "$BUILD_DIR"
jobs=${JOBS:-4}
prefix="$BUILD_DIR/out"
if [[ "${OS:-}" == Windows_NT ]];then prefix=$(cygpath -m "$prefix");fi
export PFX="$prefix"
target=x86_64-w64-mingw32
export CC=$target-clang CXX=$target-clang++ AR=$target-ar RANLIB=$target-ranlib STRIP=$target-strip
mkdir -p "$OUT/bin" "$OUT/licenses" "$prefix/bin" "$prefix/lib" "$prefix/include"
if [[ ! -e "$prefix/lib/libz.a" ]];then
 tar xf "$CACHE/zlib.tar.gz"
 cd zlib-1.3.1
 make -f win32/Makefile.gcc PREFIX="$target-" CC="$CC" AR="$AR" -j"$jobs" libz.a
 cp libz.a "$prefix/lib/"
 cp zlib.h zconf.h "$prefix/include/"
 cp LICENSE "$OUT/licenses/zlib.txt"
 cd ..
fi
if [[ ! -e "$prefix/lib/libmp3lame.a" ]];then
 tar xf "$CACHE/lame-3.100.tar.gz"
 cd lame-3.100
 CFLAGS='-O2 -Wno-implicit-function-declaration -Wno-incompatible-function-pointer-types -Wno-incompatible-pointer-types -Wno-error=int-conversion' \
 ./configure --host="$target" --build=x86_64-pc-linux-gnu --prefix="$BUILD_DIR/out" \
   --enable-static --disable-shared --disable-frontend --disable-decoder --disable-gtktest --disable-mp3x \
   --disable-nasm --disable-cpml --disable-mp3rtp
 make -j"$jobs" -C libmp3lame
 mkdir -p "$prefix/include/lame"
 cp include/lame.h "$prefix/include/lame/"
 # libtool emits .lib on macOS and .a on Linux with this target.
 archive=libmp3lame/.libs/libmp3lame.a
 if [[ ! -f "$archive" ]];then archive=libmp3lame/.libs/libmp3lame.lib;fi
 test -s "$archive"
 cp "$archive" "$prefix/lib/libmp3lame.a"
 cp COPYING "$OUT/licenses/libmp3lame.txt"
 cd ..
fi
if [[ ! -e "$prefix/lib/libopenh264.a" ]];then
 tar xf "$CACHE/openh264.tar.gz"
 cd openh264-2.6.0
 make -j"$jobs" OS=mingw_nt ARCH=x86_64 USE_ASM=No CC="$CC" CXX="$CXX" AR="$AR" libopenh264.a
 cp libopenh264.a "$prefix/lib/"
 cp -R codec/api/wels "$prefix/include/"
 cp LICENSE "$OUT/licenses/openh264.txt"
 cd ..
fi
# Confine FFmpeg's detection to the pinned local OpenH264 build. configure still compiles and links its probe.
cat >rice-pkg-config <<'PKG'
#!/usr/bin/env bash
[[ "$*" == "--version" ]] && { echo 1.0;exit; }
[[ "$*" == *openh264* ]] || exit 1
case "$*" in
 *--exists*) test -e "$PFX/lib/libopenh264.a";;
 *--cflags*) echo "-I$PFX/include";;
 *--libs*) echo "-L$PFX/lib -lopenh264 -lc++ -lwinpthread";;
 *--variable=includedir*) echo "$PFX/include";;
 *--modversion*) echo "2.6.0";;
 *) exit 1;;
esac
PKG
chmod +x rice-pkg-config
export PATH="$PWD:$PATH"
if [[ ! -e ffmpeg-8.1.4/configure ]];then tar xf "$CACHE/ffmpeg-8.1.4.tar.xz";fi
cd ffmpeg-8.1.4
./configure --prefix="$BUILD_DIR/out" --enable-cross-compile --target-os=mingw32 --arch=x86_64 \
 --cross-prefix="$target-" --cc="$CC" --cxx="$CXX" --ar="$AR" --ranlib="$RANLIB" --strip="$STRIP" \
 --pkg-config=rice-pkg-config --disable-autodetect --disable-doc --disable-debug --disable-x86asm \
 --enable-shared --disable-static --disable-network --disable-gpl --disable-nonfree --disable-version3 \
 --disable-ffplay --disable-avdevice --disable-devices --disable-protocols --enable-protocol=file,pipe,fd \
 --disable-demuxer=concat,hls,dash,live_flv,image2,tee,sdp,rtsp --disable-iconv --disable-bzlib \
 --enable-libmp3lame --enable-libopenh264 --enable-zlib --extra-cflags="-O2 -I$prefix/include" \
 --extra-ldflags="-L$prefix/lib -static-libgcc" --extra-libs="-lz"
make -j"$jobs"
cp ffmpeg.exe ffprobe.exe lib*/*.dll "$OUT/bin/"
cp COPYING.LGPLv2.1 "$OUT/licenses/ffmpeg.txt"
cp LICENSE.md "$OUT/licenses/ffmpeg-notes.md"
