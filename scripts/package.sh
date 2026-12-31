#!/bin/bash
# Assemble local artifacts. No GitHub operations, submission or credentials.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
app="$PWD/build/RiceClick.app"
[[ -x "$app/Contents/MacOS/RiceClick" && -d .git ]] || { echo 'Use a built, standalone RiceClick repository.' >&2; exit 1; }
version="$(plutil -extract CFBundleShortVersionString raw "$app/Contents/Info.plist")"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ && "$version" == "$(plutil -extract CFBundleShortVersionString raw src/Info.plist)" ]] || exit 1
[[ "$(git rev-parse "v$version^{commit}")" == "$(git rev-parse HEAD)" && -z "$(git status --porcelain --untracked-files=normal)" ]] || {
    echo 'Use a clean checkout of the release tag.' >&2
    exit 2
}
test -s "$app/Contents/Resources/Guide.txt"
test -s "$app/Contents/Resources/使用说明.txt"
test -s "$app/Contents/Resources/licenses/README.txt"
codesign --verify --deep --strict "$app"
python3 scripts/verify-runtime.py "$app"
"$app/Contents/MacOS/RiceClick" --self-test
label="RiceClick-$version"
output="${1:-$PWD/dist/$label}"
[[ ! -e "$output" ]] || { echo 'Choose a new output directory.' >&2; exit 2; }
mkdir -p "$(dirname "$output")" .work
root=$(mktemp -d "$PWD/.work/package.XXXXXXXX")
trap 'rm -rf "$root"' EXIT
mkdir -p "$root/image" "$root/out" "$root/media/scripts"
ditto "$app" "$root/image/RiceClick.app"
ln -s /Applications "$root/image/Applications"
cp docs/INSTALL.txt "$root/image/Read Me 请先阅读.txt"
dmg="$root/out/$label-macOS-universal.dmg"
hdiutil create -quiet -fs HFS+ -format UDZO -imagekey zlib-level=8 -volname "RiceClick $version" -srcfolder "$root/image" "$dmg"
if [[ -n "${RICE_SIGN_ID:-}" && "$RICE_SIGN_ID" != '-' ]];then
    codesign --force --sign "$RICE_SIGN_ID" --timestamp "$dmg"
    codesign --verify --strict "$dmg"
fi
hdiutil verify -quiet "$dmg"
git archive --format=zip --prefix="$label/" --output="$root/out/$label-source.zip" "v$version"
cp .work/downloads/{ffmpeg-8.1.4.tar.xz,lame-3.100.tar.gz} "$root/media/"
cp scripts/media-runtime.sh "$root/media/scripts/"
cp THIRD_PARTY.md LICENSE "$root/media/"
cp "$app"/Contents/Resources/licenses/{LICENSE-FFmpeg.txt,FFmpeg-license-notes.md,LICENSE-LAME.txt} "$root/media/"
(
    cd "$root/media"
    echo '8155bdaf6640bfcec206d543a152832d1737a225eb64edf7d9e4f912f0f04bac  ffmpeg-8.1.4.tar.xz' > SHA256SUMS
    echo 'ddfe36cab873794038ae2c1210557ad34857a4b6bdc515785d1da9e175b1da1e  lame-3.100.tar.gz' >> SHA256SUMS
    shasum -a 256 -c SHA256SUMS
    zip -X -q -r "$root/out/$label-media-sources.zip" .
)
cp docs/RELEASE.md "$root/out/RELEASE.md"
(
    cd "$root/out"
    shasum -a 256 ./*.dmg ./*.zip RELEASE.md > SHA256SUMS
    shasum -a 256 -c SHA256SUMS
)
mv "$root/out" "$output"
echo "Created $output. No uploads performed."
