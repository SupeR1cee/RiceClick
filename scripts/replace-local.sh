#!/bin/bash
# Install an already built copy for the current macOS user. Never quit a running app.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
new="${1:-$PWD/build/RiceClick.app}"
app="$HOME/Applications/RiceClick.app"
legacy="$HOME/Applications/RiceBox.app"
mkdir -p "$HOME/Applications" build
field() { plutil -extract "$2" raw "$1/Contents/Info.plist" 2>/dev/null || :; }
isClick() { [[ "$(field "$1" CFBundleIdentifier)" == cn.ricelab.riceclick && "$(field "$1" CFBundleExecutable)" == RiceClick ]]; }
isLegacy() {
    [[ "$(field "$1" CFBundleIdentifier)" == cn.ricelab.ricebox &&
       "$(field "$1" CFBundleExecutable)" == RiceBox &&
       "$(field "$1" NSServices.0.NSMenuItem.default)" == 'RiceBox 万能右键' ]]
}
[[ -d "$new" && ! -L "$new" ]] && isClick "$new" || { echo '无效的 RiceClick 安装包 / Invalid bundle.' >&2; exit 1; }
codesign --verify --strict --deep "$new"
previous=''
if [[ -e "$app" || -L "$app" ]]; then
    [[ ! -L "$app" ]] && isClick "$app" || { echo '安装位置已被其他应用占用 / Name conflict.' >&2; exit 2; }
    previous="$app"
elif [[ -d "$legacy" && ! -L "$legacy" ]] && isLegacy "$legacy"; then
    previous="$legacy"
fi
if [[ -n "$previous" ]]; then
    [[ ! "$new" -ef "$previous" ]] || { echo 'Already installed here.'; exit 0; }
    name="$(field "$previous" CFBundleExecutable)"
    for pid in $(pgrep -u "$(id -u)" -x "$name" || :); do
        if [[ "$(ps -p "$pid" -o comm= || :)" = "$previous/Contents/MacOS/$name" ]]; then
            echo "请先退出 $name，再更新。 / Quit $name before installing." >&2
            exit 3
        fi
    done
fi
stage=$(mktemp -d "$HOME/Applications/.riceclick-install.XXXXXXXX")
trap 'rm -rf "$stage"' EXIT
ditto "$new" "$stage/RiceClick.app"
codesign --verify --deep --strict "$stage/RiceClick.app"
reg=/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister
refresh() {
    "$reg" -f "$1"
    /System/Library/CoreServices/pbs -update
}
old=''
rollback() {
    trap - ERR
    if [[ -d "$app" && ! -e "$stage/RiceClick.app" ]]; then
        "$reg" -u "$app" || :
        mv "$app" "$stage/RiceClick.app" || :
    fi
    if [[ -n "$old" && -d "$old" && ! -e "$previous" ]]; then
        mv "$old" "$previous" && refresh "$previous" || echo "备份 / Backup: $old" >&2
    fi
    exit 4
}
trap rollback ERR
if [[ -n "$previous" ]]; then
    old="$(mktemp -d "$PWD/build/$name.XXXXXXXX")/previous.backup"
    "$reg" -u "$previous" || :
    mv "$previous" "$old"
fi
mv "$stage/RiceClick.app" "$app"
codesign --verify --deep --strict "$app"
refresh "$app"
trap - ERR
echo "RiceClick 米粒右键 $(field "$app" CFBundleShortVersionString) 已安装 / Installed at $app"
if [[ -n "$old" ]]; then echo "备份 / Previous version: $old";fi
