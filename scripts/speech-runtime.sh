#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
D="$PWD/.work/downloads"
OUT="$PWD/.work/speech"
mkdir -p "$D" "$OUT"
download() {
  if ! test -f "$D/$1"; then curl --fail --location --proto '=https' --proto-redir '=https' --retry 3 -o "$D/$1.new" "$2"; mv "$D/$1.new" "$D/$1"; fi
  (cd "$D";echo "$3  $1"|shasum -a 256 -c -)
}
download whisper.cpp-1.9.6.tar.gz 'https://codeload.github.com/ggml-org/whisper.cpp/tar.gz/refs/tags/v1.9.6' 7ab15dc88022d2425ad94dcffd8abbf1b6d7018089b4e48d6b40780738e0b445
download cmake.whl 'https://files.pythonhosted.org/packages/7f/09/516b0d709672bc430eb13278f0316acd34869269447744f5d136daeef689/cmake-3.31.6-py3-none-macosx_10_10_universal2.whl' da9d4fd9abd571fd016ddb27da0428b10277010b23bb21e3678f8b9e96e1686e
download ggml-base-q5_1.bin 'https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base-q5_1.bin' 422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898
download Whisper.LICENSE 'https://raw.githubusercontent.com/openai/whisper/main/LICENSE' b5d65a59060e68c4ff940e1eddfa6f94b2d68fdf58ed7f4dd57721c997e35e9d
T=$(mktemp -d /tmp/ricebox-speech-XXXXXXXX)
trap 'rm -rf "$T"' EXIT
cd "$T"
unzip -qq "$D/cmake.whl"
cmake="$T/cmake/data/bin/cmake"
tar xf "$D/whisper.cpp-1.9.6.tar.gz"
cd whisper.cpp-1.9.6
export MACOSX_DEPLOYMENT_TARGET=14.0
for arch in arm64 x86_64;do
  "$cmake" -S . -B "$arch" -DCMAKE_BUILD_TYPE=Release -DCMAKE_OSX_ARCHITECTURES=$arch -DCMAKE_SYSTEM_NAME=Darwin -DCMAKE_SYSTEM_PROCESSOR=$arch \
    -DBUILD_SHARED_LIBS=OFF -DWHISPER_BUILD_TESTS=OFF -DWHISPER_BUILD_SERVER=OFF -DWHISPER_CURL=OFF \
    -DGGML_NATIVE=OFF -DGGML_METAL=OFF -DGGML_OPENMP=OFF -DGGML_BLAS=OFF -DGGML_ACCELERATE=ON -DGGML_CPU_ARM_ARCH=armv8-a \
    -DGGML_FMA=OFF -DGGML_AVX=OFF -DGGML_AVX2=OFF -DGGML_F16C=OFF -DGGML_CCACHE=OFF -DWHISPER_BUILD_IS_DEV=OFF
  "$cmake" --build "$arch" -j2 --target whisper-cli
done
lipo -create arm64/bin/whisper-cli x86_64/bin/whisper-cli -output "$OUT/RiceSpeech"
cp LICENSE "$OUT/whisper.cpp.txt"
cp "$D/Whisper.LICENSE" "$OUT/Whisper.txt"
cp "$D/ggml-base-q5_1.bin" "$OUT/"
codesign --force -s - "$OUT/RiceSpeech"
"$OUT/RiceSpeech" -m "$OUT/ggml-base-q5_1.bin" -f samples/jfk.wav -l en -t 2 -nt -np | grep -i 'country'
