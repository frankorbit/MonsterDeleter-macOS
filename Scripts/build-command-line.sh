#!/bin/bash

# Assemble the Release bundle on a Mac with the Xcode Command Line Tools.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
OUTPUT="$ROOT/DerivedData/Build/Products/Release"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

SDK="${NAIWA_MACOS_SDK:-$(xcrun --sdk macosx26.5 --show-sdk-path 2>/dev/null || xcrun --sdk macosx --show-sdk-path)}"
APP="$STAGE/NaiwaDeleter.app"
EXTENSION="$APP/Contents/PlugIns/MonsterDeleterFinderSync.appex"
mkdir -p "$APP/Contents/MacOS" "$EXTENSION/Contents/MacOS" "$APP/Contents/Resources" "$OUTPUT"

ruby -ryaml -rjson -e '
  config = YAML.load_file(ARGV[0])
  config["targets"].each do |name, target|
    next unless target["info"]
    extension = target["type"] == "app-extension"
    settings = target["settings"]["base"]
    properties = target["info"]["properties"]
    properties.merge!(
      "CFBundleExecutable" => settings["PRODUCT_NAME"],
      "CFBundleIdentifier" => settings["PRODUCT_BUNDLE_IDENTIFIER"],
      "CFBundlePackageType" => extension ? "XPC!" : "APPL",
      "LSMinimumSystemVersion" => config["options"]["deploymentTarget"]["macOS"]
    )
    if extension
      properties["NSExtension"]["NSExtensionPrincipalClass"] = "#{name}.FinderSync"
    end
    File.write(File.join(ARGV[1], name + ".json"), JSON.generate(properties))
  end
' "$ROOT/project.yml" "$STAGE"

plutil -convert xml1 -o "$APP/Contents/Info.plist" "$STAGE/MonsterDeleter.json"
plutil -convert xml1 -o "$EXTENSION/Contents/Info.plist" "$STAGE/MonsterDeleterFinderSync.json"
ditto "$ROOT/Resources/Naiwa" "$APP/Contents/Resources/Naiwa"
cp "$ROOT/Resources/MonsterDeleter.icns" "$ROOT/Resources/NaiwaStatus.png" "$ROOT/THIRD_PARTY_NOTICES.md" "$APP/Contents/Resources/"

SOURCES=()
while IFS= read -r -d '' source; do
  SOURCES+=("$source")
done < <(find "$ROOT/Sources" -type f -name '*.swift' -print0)

for arch in arm64 x86_64; do
  flags=(-sdk "$SDK" -target "$arch-apple-macosx14.0" -swift-version 6 -strict-concurrency=complete -O)
  xcrun swiftc "${flags[@]}" -whole-module-optimization -module-name MonsterDeleter \
    -o "$STAGE/app-$arch" "${SOURCES[@]}"
  xcrun swiftc "${flags[@]}" -application-extension -parse-as-library -emit-executable \
    -module-name MonsterDeleterFinderSync -Xlinker -e -Xlinker _NSExtensionMain -framework Foundation \
    -o "$STAGE/extension-$arch" "$ROOT/FinderSyncExtension/FinderSync.swift"
done

xcrun lipo -create "$STAGE/app-arm64" "$STAGE/app-x86_64" -output "$APP/Contents/MacOS/NaiwaDeleter"
xcrun lipo -create "$STAGE/extension-arm64" "$STAGE/extension-x86_64" \
  -output "$EXTENSION/Contents/MacOS/MonsterDeleterFinderSync"
codesign --force --sign - --entitlements "$ROOT/FinderSyncExtension/MonsterDeleterFinderSync.entitlements" "$EXTENSION"
codesign --force --sign - "$APP"
codesign --verify --deep --strict "$APP"

ditto "$APP" "$OUTPUT/NaiwaDeleter.app"
printf '%s\n' "$OUTPUT/NaiwaDeleter.app"
