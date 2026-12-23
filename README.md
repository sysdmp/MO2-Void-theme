# Void Theme

Two standalone themes for Mod Organizer 2.5.2.

| Dark | Light |
| --- | --- |
| ![Dark theme mockup](docs/previews/void-dark.png) | ![Light theme mockup](docs/previews/void-light.png) |

Qt mockups with sample data.

## Color choices

We compared palettes in Qt and fine-tuned them in MO2. Low-saturation
graphite and warm ivory keep the large surfaces neutral. Violet draws
attention to controls, while teal marks selections. We checked contrast
using relative luminance calculated from linearized sRGB values. Across
alternating list rows, text contrast is 11.5–12.7∶1 in dark mode and
10.6–12.0∶1 in light mode. White text on teal measures 4.9∶1 and 5.9∶1,
respectively.

## Features

- **Void** (dark) and **Void Light** (light)
- Custom SVG toolbar icons, checkboxes and radio buttons
- Distinct hover, focus, checked and disabled states

The optional `Void-theme.py` helper adds

- Matching conflict highlights and Remember Installation Choices colors
- Windows 11 title bar colors
- Options to hide Help and empty notifications on the toolbar
- Windows light or dark mode at startup (off by default)

Copy both `.qss` files and the `Void` folder into MO2’s `stylesheets` folder.
Select a style under **Settings → Theme**. Restart MO2 if toolbar icons
keep the previous palette after switching.

For the optional helper, copy [Void-theme.py](plugins/Void-theme.py) into
MO2’s plugins folder and restart MO2.

See [theme sources](theme/README.md) for build instructions and helper settings.
