#!/bin/zsh

set -euo pipefail

script_dir=${0:A:h}
project_dir=${script_dir:h}
derived_data="$project_dir/DerivedData"

cd "$project_dir"
if ! xcodebuild -version >/dev/null 2>&1; then
  exec "$script_dir/build-command-line.sh"
fi

xcodegen generate
xcodebuild \
  -project MonsterDeleter.xcodeproj \
  -scheme MonsterDeleter \
  -configuration Release \
  -derivedDataPath "$derived_data" \
  CODE_SIGNING_ALLOWED=NO ARCHS="arm64 x86_64" ONLY_ACTIVE_ARCH=NO \
  build

app_path="$derived_data/Build/Products/Release/NaiwaDeleter.app"
extension_path="$app_path/Contents/PlugIns/MonsterDeleterFinderSync.appex"

codesign --force --sign - --entitlements "$project_dir/FinderSyncExtension/MonsterDeleterFinderSync.entitlements" "$extension_path"
codesign --force --sign - "$app_path"

print -r -- "$app_path"
