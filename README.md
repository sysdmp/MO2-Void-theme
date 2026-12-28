# Void Theme

Two standalone themes for Mod Organizer 2.5.2.

| Dark | Light |
| --- | --- |
| ![Dark theme mockup](docs/previews/void-dark.png) | ![Light theme mockup](docs/previews/void-light.png) |

Qt mockups with sample data.

## Color choices

Graphite and warm ivory keep large surfaces neutral. Violet draws attention
to controls, while teal marks selections.

Contrast ratios use relative luminance calculated from linearized sRGB values.
Across alternating list rows, text contrast ranges from 11.5∶1 to 12.7∶1
in dark mode and from 10.6∶1 to 12.0∶1 in light mode. White text on teal
measures 4.9∶1 in dark mode and 5.9∶1 in light mode.

## Features

- **Void** (dark) and **Void Light** (light)
- Custom SVG toolbar icons, checkboxes and radio buttons
- Distinct hover, focus, checked and disabled states

The optional `Void-theme.py` helper adds

- Matching conflict highlights and Remember Installation Choices colors
- Windows 11 title bar colors
- Options to hide Help and empty notifications on the toolbar
- Windows light or dark mode at startup (off by default)

Download the ZIP and matching `.zip.meta` from the
[latest release](https://github.com/sysdmp/MO2-Void-theme/releases/latest).
Keep the sidecar alongside the ZIP in MO2 downloads for source tracking.
Extract the ZIP into the MO2 instance folder with MO2 closed.

Copy both `.qss` files and the `Void` folder into MO2’s `stylesheets` folder.
Select a style under **Settings → Theme**. Restart MO2 if toolbar icons
keep the previous palette after switching.

For the optional helper, copy [Void-theme.py](plugins/Void-theme.py) into
MO2’s plugins folder and restart MO2.

See [theme sources](theme/README.md) for build instructions and helper settings.
