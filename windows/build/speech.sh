#!/usr/bin/env bash
# RiceClick offline speech helper. The build expects CMake, a Windows x64 target compiler and make.
set -euo pipefail
: "${CACHE:?}" "${OUT:?}" "${BUILD_DIR:?}"
export LC_ALL=C
cd "$BUILD_DIR"
tar -xf "$CACHE/whisper.cpp-1.9.6.tar.gz"
cd whisper.cpp-1.9.6
export CC=x86_64-w64-mingw32-clang CXX=x86_64-w64-mingw32-clang++ RC=x86_64-w64-mingw32-windres
GEN="Unix Makefiles"
if [[ "${OS:-}" == Windows_NT ]]; then GEN="MinGW Makefiles";fi
cmake -S . -B build-x64 -G "$GEN" -DCMAKE_BUILD_TYPE=Release -DCMAKE_SYSTEM_NAME=Windows \
 -DCMAKE_SYSTEM_PROCESSOR=x86_64 -DCMAKE_RC_COMPILER="$RC" -DCMAKE_C_COMPILER="$CC" -DCMAKE_CXX_COMPILER="$CXX" \
 -DCMAKE_EXE_LINKER_FLAGS="-static" -DWHISPER_BUILD_TESTS=OFF -DWHISPER_BUILD_SERVER=OFF -DWHISPER_CURL=OFF \
 -DBUILD_SHARED_LIBS=OFF -DGGML_NATIVE=OFF -DGGML_METAL=OFF -DGGML_OPENMP=OFF -DGGML_BLAS=OFF \
 -DGGML_AVX=OFF -DGGML_AVX2=OFF -DGGML_FMA=OFF -DGGML_F16C=OFF -DGGML_CCACHE=OFF -DGGML_BACKEND_DL=OFF \
 -DWHISPER_BUILD_EXAMPLES=ON -DWHISPER_BUILD_IS_DEV=OFF
cmake --build build-x64 --target whisper-cli -j "${JOBS:-3}"
mkdir -p "$OUT/bin" "$OUT/licenses"
cp build-x64/bin/whisper-cli.exe "$OUT/bin/RiceSpeech.exe"
x86_64-w64-mingw32-strip "$OUT/bin/RiceSpeech.exe"
cp LICENSE "$OUT/licenses/whisper.cpp.txt"
cp "$CACHE/Whisper.LICENSE" "$OUT/licenses/Whisper.txt"
