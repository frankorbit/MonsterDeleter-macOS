#!/bin/bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd -P)"
OUTPUT="$ROOT/Output"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

"$ROOT/Scripts/build-local.sh"
APP="$ROOT/DerivedData/Build/Products/Release/NaiwaDeleter.app"
VERSION="$(plutil -extract CFBundleShortVersionString raw "$APP/Contents/Info.plist")"
RELEASE_VERSION="${VERSION%.0}"
DMG="NaiwaDeleter-v$RELEASE_VERSION.dmg"
mkdir -p "$OUTPUT" "$STAGE/volume"

ditto "$APP" "$STAGE/volume/NaiwaDeleter.app"
ln -s /Applications "$STAGE/volume/Applications"
hdiutil create -volname "NaiwaDeleter $RELEASE_VERSION" -srcfolder "$STAGE/volume" -fs HFS+ \
  -format UDZO "$STAGE/$DMG"
hdiutil verify "$STAGE/$DMG"
mv "$STAGE/$DMG" "$OUTPUT/$DMG"
printf '%s\n' "$OUTPUT/$DMG"
