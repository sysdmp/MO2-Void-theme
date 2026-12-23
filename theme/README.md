# Void theme sources

Edit **Void.qss.in** for shared selectors, layout, MO2 highlights and RIC
colors. Edit **dark.json** or **light.json** for per-theme QSS colors.
The entries in **icons/** are the editable SVG masters. They use the dark theme's
colors so that they can also be viewed and edited directly. The mapping in
`build_void.py` supplies the light theme's fills and strokes. Shared pale selected
marks and the Run triangle retain their color on teal. Most external SVGs
need rendered variants because Qt 6.7.1 does not pass widget color to them.

Run these commands from the repository root with Python 3.12 (standard library only).

    python build_void.py --write
    python build_void.py

The first regenerates both sheets and the asset tree in stylesheets/.
The second verifies bytes, palette bindings, SVG XML and relative paths.
For an isolated build append `--output <directory>` to both commands.
Obsolete SVGs are reported and left in place for review. Edit template
inputs for lasting changes. Direct edits to generated files, including
legacy palette expansion, will be replaced on regeneration.

## Standalone installation

Copy both QSS files and the entire Void directory into MO2's stylesheets
directory. For one palette, take the matching QSS, Void/shared and its
Void/dark or Void/light subtree. Keep directory names intact. No Python
helper is required to select or render either stylesheet.

## Optional helper

Install plugins/Void-theme.py to enable the toolbar and highlight options.
The existing settings apply to both themes. To restore external colors,
switch to a non-Void style or clear both color options before removal.

With follow_system_theme enabled, the helper checks the Windows app
preference during plugin initialization only. MO2 then loads the saved
selection normally. The choice persists in Settings/style. Manual changes
last for the session. Selecting an unrelated style opts out even on the
next start. Missing preference or companion file keeps the existing style.
No continuous OS listener. No changes to update button behavior.

For MO2 updates verify that plugin init still precedes the initial style
read in MOApplication::run, and that the instance dataPath is available.
