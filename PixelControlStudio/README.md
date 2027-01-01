# PixelControl Studio

Early Windows desktop prototype for offline LED layout editing and animation preview.

## Current prototype features
- Dark desktop UI
- 49-LED GTA sign sample layout
- Single LED and Ctrl+click multi-selection
- Color picker and palette
- Offline animated preview
- Save/open project JSON
- C++ layout/color scaffold export (not yet a flash-ready WLED effect)

## Windows executable
The GitHub Actions workflow builds a standalone `PixelControlStudio.exe` with PyInstaller. Python is bundled; users do not need to install Python.

Open the Actions tab, select the latest **Build PixelControl Studio (Windows)** run, and download the `PixelControlStudio-Windows` artifact.

## Status
This is a prototype, not the finished animation authoring tool. The timeline is currently a visual mock-up; editable keyframes, true timeline tracks, geometry tools, and a validated native WLED effect compiler are still planned.
