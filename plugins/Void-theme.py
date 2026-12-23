# SPDX-License-Identifier: MIT
"""Optional MO2 2.5.2 toolbar companion for Void.qss."""

from pathlib import Path
import re
import sys

import mobase
from PyQt6.QtCore import QEvent, QObject, QSettings, QTimer, Qt, QUrl, qInfo, qWarning
from PyQt6.QtGui import QColor, QWindow
from PyQt6.QtWidgets import QAbstractItemView, QApplication, QToolBar, QToolButton


# Each QSS role maps to a key in the current instance's Settings group.
COLORS = {
    "loose-overwritten": "overwrittenLooseFilesColor",
    "loose-overwriting": "overwritingLooseFilesColor",
    "archive-overwritten": "overwrittenArchiveFilesColor",
    "archive-overwriting": "overwritingArchiveFilesColor",
    "contains-plugin": "containsPluginColor",
    "contained-plugin": "containedColor",
}
NAME = "Void Theme"
HIDE_HELP = "hide_help_button"
HIDE_EMPTY = "hide_empty_notifications"
OPTION = "apply_highlight_colors"


RIC = "Remember Installation Choices"
RIC_OPTION = "apply_ric_colors"
RIC_KEYS = {
    "previous": "previous_choice_style_sheet",
    "previous-disabled": "previous_choice_disabled_style_sheet",
    "mismatch": "hint_choice_style_sheet",
    "mismatch-disabled": "hint_choice_disabled_style_sheet",
}


FOLLOW = "follow_system_theme"
DARK = "Void.qss"
LIGHT = "Void Light.qss"
THEMES = {DARK.casefold(), LIGHT.casefold()}


def active_sheet():
    url = QUrl(QApplication.instance().styleSheet().replace("\\", "/"))
    if url.isLocalFile() and url.fileName().casefold() in THEMES:
        return Path(url.toLocalFile())
    return None


def windows_style():
    # Follow the Windows app preference, independent of the MO2 palette.
    key = QSettings(
        r"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        QSettings.Format.NativeFormat,
    )
    return {"0": DARK, "1": LIGHT}.get(str(key.value("AppsUseLightTheme")))


def startup_style(organizer):
    # MO2 2.5.2 registers settings before init and reads Settings/style
    # afterwards. Let MO2 perform the initial load and watch the chosen file.
    if not organizer.pluginSetting(NAME, FOLLOW):
        return
    app = QApplication.instance()
    folder = app.property("dataPath")
    if not folder or not Path(folder).is_absolute():
        return
    ini = Path(folder) / "ModOrganizer.ini"
    if not ini.is_file():
        return
    settings = QSettings(str(ini), QSettings.Format.IniFormat)
    current = str(settings.value("Settings/style", "")).casefold()
    if current not in THEMES:
        return
    target = windows_style()
    if not target or current == target.casefold():
        return
    sheet = Path(app.applicationDirPath()) / "stylesheets" / target
    if not sheet.is_file():
        qWarning(f"{NAME}: missing {target}, keeping current theme")
        return
    settings.setValue("Settings/style", target)
    settings.sync()
    if settings.status() != QSettings.Status.NoError:
        qWarning(f"{NAME}: could not persist {target}")


MATCH_CAPTION = "match_title_bar"


def caption_colors(path):
    """Use the sheet's explicit canvas and ink, even during Qt repolishing."""
    roles = dict(re.findall(
        r"(?m)^ +(canvas|ink) +#([0-9A-Fa-f]{6})\b", path.read_text(encoding="utf-8-sig")
    ))
    # Win32 COLORREF packs the red byte first in memory.
    return tuple(int.from_bytes(bytes.fromhex(roles[key]), "little")
                 for key in ("canvas", "ink"))


class _Captions(QObject):
    """Apply a pair of DWM overrides only to native, framed Void windows."""

    DEFAULT = (0xFFFFFFFF, 0xFFFFFFFF)
    TRACKING = "_voidCaptionState"

    def __init__(self, main, organizer):
        import ctypes

        super().__init__(main)
        self.organizer = organizer
        self.write = ctypes.WinDLL("dwmapi").DwmSetWindowAttribute
        self.write.argtypes = (ctypes.c_void_p, ctypes.c_uint32,
                               ctypes.POINTER(ctypes.c_uint32), ctypes.c_uint32)
        self.write.restype = ctypes.c_int32
        self.colors = None
        self.warned = False
        self.reported = False
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.reload)
        organizer.onPluginSettingChanged(self.changed)
        QApplication.instance().installEventFilter(self)
        self.reload()

    def changed(self, plugin, key, old, new):
        if plugin == NAME and key == MATCH_CAPTION:
            self.timer.start(0)

    def eventFilter(self, obj, event):
        kind = event.type()
        if kind == QEvent.Type.StyleChange and obj is self.parent():
            self.timer.start(0)
        elif kind == QEvent.Type.Show and isinstance(obj, QWindow):
            self.paint(obj)
        return False

    def reload(self):
        sheet = active_sheet()
        self.colors = None
        if sheet and self.organizer.pluginSetting(NAME, MATCH_CAPTION):
            try:
                self.colors = caption_colors(sheet)
            except (OSError, ValueError, KeyError) as exc:
                qWarning(f"{NAME}: invalid caption colors: {exc}")
        for window in QApplication.topLevelWindows():
            if window.isVisible():
                self.paint(window)

    def set_pair(self, hwnd, pair):
        import ctypes

        for attribute, rgb in zip((35, 36), pair):  # DWMWA_CAPTION_COLOR, DWMWA_TEXT_COLOR
            color = ctypes.c_uint32(rgb)
            result = self.write(hwnd, attribute, ctypes.byref(color), ctypes.sizeof(color))
            if result < 0:
                if not self.warned:
                    qWarning(f"{NAME}: DWM attribute {attribute} failed ({result:#x})")
                    self.warned = True
                return False
        return True

    def paint(self, window):
        if window.type() not in (Qt.WindowType.Window, Qt.WindowType.Dialog, Qt.WindowType.Tool):
            return
        if window.flags() & Qt.WindowType.FramelessWindowHint:
            return
        previous = window.property(self.TRACKING)
        if not self.colors and not previous:
            return
        hwnd = int(window.winId())
        marker = f"{hwnd}:{self.colors}" if self.colors else None
        if not hwnd or marker == previous:
            return
        if self.set_pair(hwnd, self.colors or self.DEFAULT):
            window.setProperty(self.TRACKING, marker)
            if marker and not self.reported:
                qInfo(f"{NAME}: applied title bar colors to {window.type().name}")
                self.reported = True
        elif self.colors:
            self.set_pair(hwnd, self.DEFAULT)
            window.setProperty(self.TRACKING, None)


def install_captions(window, organizer):
    # Keep the rest of the helper usable on older systems and trimmed installs.
    if sys.platform != "win32":
        return None
    # Embedded Python can report the host executable's compatibility version.
    from PyQt6.QtCore import QOperatingSystemVersion
    build = QOperatingSystemVersion.current().microVersion()
    qInfo(f"{NAME}: title bars, Qt build {build}, Python build {sys.getwindowsversion().build}")
    if build >= 22000:
        try:
            return _Captions(window, organizer)
        except (ImportError, OSError, AttributeError) as exc:
            qWarning(f"{NAME}: title bar integration unavailable: {exc}")
    return None


def ric_installed():
    # MO2 can ask for settings before the other Python plugins initialize.
    plugins = Path(QApplication.applicationDirPath()) / "plugins"
    return (plugins / "remember_installation_choices" / "__init__.py").is_file()


def ric_styles(path):
    colors = palette(path, "ric", RIC_KEYS)
    return {
        role: f"background-color: rgba({c.red()}, {c.green()}, {c.blue()}, {c.alpha()})"
        for role, c in colors.items()
    }


def sync_ric(organizer, ini, path):
    if not ric_installed():
        return
    # RIC reads MO2's in-memory plugin settings, including during a reinstall.
    values = {key: organizer.pluginSetting(RIC, key) for key in RIC_KEYS.values()}
    if not all(isinstance(value, str) for value in values.values()):
        return
    styles = None
    if path and organizer.pluginSetting(NAME, RIC_OPTION):
        enabled = getattr(organizer, "isPluginEnabled", None)
        if enabled is None or enabled(RIC):
            styles = ric_styles(path)

    store = QSettings(str(ini), QSettings.Format.IniFormat)
    for role, key in RIC_KEYS.items():
        group = "VoidTheme/RIC/" + key
        applied = store.value(group + "/applied")
        original = store.value(group + "/original")
        current = values[key]
        if applied is not None and not isinstance(original, str):
            continue
        if styles is None:
            if applied is None:
                continue
            if current == applied:
                organizer.setPluginSetting(RIC, key, original)
            store.remove(group)
        else:
            if applied is None:
                store.setValue(group + "/original", current)
            elif current != applied or current == styles[role]:
                continue
            store.setValue(group + "/applied", styles[role])
            organizer.setPluginSetting(RIC, key, styles[role])
    store.sync()
    if store.status() != QSettings.Status.NoError:
        raise OSError(f"cannot save RIC colors to {ini}")


def palette(path, tag="highlight", roles=COLORS):
    entries = {}
    for role, rgb, alpha in re.findall(
        rf"(?m)^ +@{tag} +([\w-]+) +(#[\da-fA-F]{{6}}) +(\d+) *$",
        path.read_text(encoding="utf-8-sig"),
    ):
        if role in entries or int(alpha) > 255:
            raise ValueError(f"invalid highlight {role}")
        color = QColor(rgb)
        color.setAlpha(int(alpha))
        entries[role] = color
    if entries.keys() != roles.keys():
        raise ValueError(f"incomplete Void {tag} palette")
    return entries


def apply_colors(ini, colors):
    """None restores original overrides. Keep user edits made while active."""
    settings = QSettings(str(ini), QSettings.Format.IniFormat)
    changed = False
    for role, key in COLORS.items():
        target = "Settings/" + key
        backup = "VoidTheme/" + key + "/"
        previous = settings.value(backup + "applied")
        current = settings.value(target)
        if previous is not None and not isinstance(previous, QColor):
            continue
        if colors is None:
            if previous is None:
                continue
            if current == previous:
                original = settings.value(backup + "original")
                if isinstance(original, QColor):
                    settings.setValue(target, original)
                elif original == "absent":
                    settings.remove(target)
            settings.remove(backup.rstrip("/"))
            changed = True
        elif previous is None or current == previous:
            if current is not None and not isinstance(current, QColor):
                continue
            if previous is None:
                settings.setValue(backup + "original", current if current is not None else "absent")
            elif current == colors[role]:
                continue
            settings.setValue(backup + "applied", colors[role])
            settings.setValue(target, colors[role])
            changed = True
    if changed:
        settings.sync()
        if settings.status() != QSettings.Status.NoError:
            raise OSError(f"cannot save Void colors to {ini}")
    return changed


class _Highlights(QObject):
    def __init__(self, window, organizer):
        super().__init__(window)
        self.organizer = organizer
        self.refresh = QTimer(self)
        self.refresh.setSingleShot(True)
        self.refresh.timeout.connect(self.sync)
        window.installEventFilter(self)
        organizer.onPluginSettingChanged(self.changed)
        self.sync()

    def changed(self, plugin, key, old, new):
        if plugin == NAME and key in (OPTION, RIC_OPTION):
            self.refresh.start(0)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.StyleChange:
            # The settings dialog commits its color table after changing styles.
            self.refresh.start(0)
        return False

    def sync(self):
        app = QApplication.instance()
        folder = app.property("dataPath")
        if not folder or not Path(folder).is_absolute():
            return
        ini = Path(folder) / "ModOrganizer.ini"
        if not ini.is_file():
            return
        path = active_sheet()
        try:
            sync_ric(self.organizer, ini, path)
        except (OSError, ValueError, RuntimeError, TypeError) as exc:
            qWarning(f"{NAME} RIC: {exc}")
        try:
            colors = palette(path) if path and self.organizer.pluginSetting(NAME, OPTION) else None
            if apply_colors(ini, colors):
                for view in self.parent().findChildren(QAbstractItemView):
                    view.viewport().update()
        except (OSError, ValueError) as exc:
            qWarning(f"{NAME}: {exc}")


class _Toolbar(QObject):
    def __init__(self, window, organizer, bar, help_action, notifications):
        super().__init__(window)
        self.organizer = organizer
        self.bar = bar
        self.help = help_action
        self.notifications = notifications
        self.removed = {}

        # Wait for MO2 to finish styling and painting notification badges.
        self.refresh = QTimer(self)
        self.refresh.setSingleShot(True)
        self.refresh.timeout.connect(self.sync)
        notifications.enabledChanged.connect(self.schedule)
        organizer.onPluginSettingChanged(self.changed)
        window.installEventFilter(self)
        self.sync()

    def changed(self, plugin, key, old, new):
        if plugin == NAME and key in (HIDE_HELP, HIDE_EMPTY):
            self.schedule()

    def schedule(self, *_):
        self.refresh.start(0)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.StyleChange:
            self.schedule()
        return False

    def sync(self):
        active = active_sheet() is not None
        # Restore Help first so it can also serve as the notification anchor.
        self.toggle(self.help, active and self.organizer.pluginSetting(NAME, HIDE_HELP))
        self.toggle(
            self.notifications,
            active and not self.notifications.isEnabled()
            and self.organizer.pluginSetting(NAME, HIDE_EMPTY),
        )

    def toggle(self, action, hide):
        actions = self.bar.actions()
        if hide and action in actions:
            self.removed[action] = actions[actions.index(action) + 1:]
            # Leave the shared QAction alone so the main menu still works.
            self.bar.removeAction(action)
        elif not hide and action in self.removed:
            following = self.removed.pop(action)
            if action in actions:
                return
            before = next((item for item in following if item in actions), None)
            self.bar.insertAction(before, action)
            if action is self.help:
                button = self.bar.widgetForAction(action)
                if isinstance(button, QToolButton):
                    button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)


class Void(mobase.IPlugin):
    def init(self, organizer):
        self._organizer = organizer
        try:
            startup_style(organizer)
        except (OSError, RuntimeError, TypeError, ValueError) as exc:
            qWarning(f"{NAME}: could not choose startup theme: {exc}")
        organizer.onUserInterfaceInitialized(self.attach)
        return True

    def attach(self, window):
        self._captions = install_captions(window, self._organizer)
        self._highlights = _Highlights(window, self._organizer)
        bar = window.findChild(QToolBar, "toolBar")
        if bar is None:
            return
        actions = {a.objectName(): a for a in bar.actions()}
        if "actionHelp" in actions and "actionNotifications" in actions:
            self._toolbar = _Toolbar(
                window, self._organizer, bar, actions["actionHelp"], actions["actionNotifications"]
            )

    def name(self):
        return NAME

    def author(self):
        return "sysdmp"

    def description(self):
        return "Customize toolbar visibility and list and installer highlights for Void and Void Light."

    def version(self):
        return mobase.VersionInfo(0, 7, 0)

    def settings(self):
        options = [mobase.PluginSetting(
            OPTION, "Match MO2 conflict and mod/plugin highlights to Void. Turn off before removing the helper.", True
        )]
        if ric_installed():
            options.append(mobase.PluginSetting(
                RIC_OPTION, "Match Remember Installation Choices highlights to Void. Turn off before removing the helper.", True
            ))
        options.extend([
            mobase.PluginSetting(
                MATCH_CAPTION, "Match Windows 11 title bars to the active Void palette. Turn off when using a separate title bar plugin.", True
            ),
            mobase.PluginSetting(
                FOLLOW, "Choose Void or Void Light at startup using the Windows app theme. Only affects Void themes. Restart MO2 to apply.", False
            ),
            mobase.PluginSetting(
                HIDE_HELP, "Hide the Void toolbar Help button. The Help menu stays available.", True
            ),
            mobase.PluginSetting(
                HIDE_EMPTY, "Hide the Void notification button only when there are no notifications.", True
            ),
        ])
        return options

    def enabledByDefault(self):
        return True


def createPlugin():
    return Void()
