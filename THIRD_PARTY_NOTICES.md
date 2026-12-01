# Third-party notices

The optional files downloaded into `Resources/Images` and `Resources/Audio` originate from:

- Project: MonsterDeleter
- Author: GitHub user `531149627`
- Source: https://github.com/531149627/MonsterDeleter
- Upstream commit verified during this port: `f2c43fd3c7efc6bb309d52d4f3884197fcaeaf40`

The upstream README describes the project as intended for entertainment and learning, but the repository does not contain an OSI-approved license or an explicit redistribution grant. The media files are therefore intentionally excluded from this repository and from its MIT License.

`Scripts/import-upstream-assets.sh` downloads those files directly from the upstream public repository for local use. Obtain permission from the relevant copyright holders before redistributing, publishing, or commercially using them. No ownership of those media assets is claimed here.

The Swift implementation in this repository is a clean macOS port and is separate from the upstream Python implementation.

## Windows implementation

The `Windows/` client follows the original project's Python/Qt technical approach
but is independently implemented. It does not bundle the upstream Python code or
monster media. It uses PyQt6 (GPL v3 or a commercial license), Send2Trash (BSD),
and PyInstaller (GPL with a bundling exception). Their respective licenses govern
those dependencies; the repository's MIT license does not relicense them.
The Windows location resolver additionally uses comtypes (MIT) for the operating
system UI Automation interfaces.

## Naiwa desktop sprites

The walk, run, look-around, eating and squat sprites use the original PNG frames from the
[NaiWa-Wallpaper desktop-pet collection](https://github.com/Nailong-Studio/NaiWa-Wallpaper/tree/main/pet),
credited to [lin-alg/NaiLoong](https://github.com/lin-alg/NaiLoong) (linalg).
The collection records these frames as MIT licensed. The app packs the PNGs
onto uniform cells and mirrors the look-around and eating frames horizontally. The upstream
licence is included in `Resources/Naiwa/LICENSE-linalg.txt`.

The look-around pose uses the exact source image
[`奶蛙-桌宠-张望-02.png`](https://github.com/Nailong-Studio/NaiWa-Wallpaper/blob/main/pet/奶蛙-桌宠-张望-02.png)
(Git blob `926a848808d1ca5dc96ea5c02bc7073873bef397`). Its original 99×198 pixels
are centered, bottom aligned on a transparent 160×208 canvas without mirroring.
Both platforms load the resulting `naiwa-look-around.png`.

The [belly-laugh animation](https://github.com/Nailong-Studio/NaiWa-Wallpaper/blob/main/pet/奶蛙-桌宠-捧腹大笑.gif)
is credited to [liaosongjie/Codex-Voice-Input](https://github.com/liaosongjie/Codex-Voice-Input).
Its [pet asset notice](https://github.com/liaosongjie/Codex-Voice-Input/blob/main/assets/pet/ASSET-NOTICE.md)
covers the original animation frames under the MIT license. The app packs the GIF frames into a sprite sheet at the original cadence. The license is included in
`Resources/Naiwa/LICENSE-codex-voice-input.txt`.

The app and menu bar icons are crops of the
[NaiWa-Wallpaper bite-hand image](https://github.com/Nailong-Studio/NaiWa-Wallpaper/blob/main/emotes/奶蛙-咬手沉思.jpg).
The collection’s asset record lists Baidu Images (i2.hdslb.com) as the
source and marks the collected file as MIT.

Windows `Resources/Naiwa.ico` contains the existing PNG icon representations
from `Resources/MonsterDeleter.icns`, repackaged without image changes.
The Windows tray uses the same `Resources/NaiwaStatus.png` as the macOS menu bar.
