"""Exercise tree indicators with the same file URL loading used by MO2."""
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import PyQt6.QtSvg  # Load SVG support before painting the first indicator.
from PyQt6.QtCore import QEvent, QPointF, Qt, QUrl
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import QApplication, QTreeWidget, QTreeWidgetItem

app = QApplication([])
os.chdir("stylesheets")
for sheet in ("Void.qss", "Void Light.qss"):
    app.setStyleSheet(QUrl.fromLocalFile(str(Path(sheet).resolve())).toString())
    view = QTreeWidget()
    view.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
    view.setRootIsDecorated(False)
    view.setHeaderHidden(True)
    view.setMouseTracking(True)
    view.resize(350, 175)
    for state in Qt.CheckState:
        item = QTreeWidgetItem(view, ["Remember Installation Choices"])
        item.setCheckState(0, state)
    view.show()
    view.clearSelection()
    app.processEvents()
    viewport = view.viewport()

    def sample(row):
        image = viewport.grab().toImage()
        y = view.visualItemRect(row).center().y()
        background = image.pixelColor(250, y)
        colors = [image.pixelColor(x, y).name() for x in range(20)]
        colors = {c for c in colors if c != background.name()}
        return background.name(), colors

    for index in range(view.topLevelItemCount()):
        row = view.topLevelItem(index)
        before, normal = sample(row)
        point = QPointF(view.visualItemRect(row).center())
        app.sendEvent(viewport, QMouseEvent(
            QEvent.Type.MouseMove, point, point, Qt.MouseButton.NoButton,
            Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier))
        app.processEvents()
        after, hovered = sample(row)
        outline, fill = (("#a9a2c0", "#b6a1f2") if sheet == "Void.qss"
                         else ("#726c89", "#5a489e"))
        expected = outline if row.checkState(0) == Qt.CheckState.Unchecked else fill
        if before == after or expected not in normal & hovered:
            raise AssertionError((sheet, row.checkState(0), before, after, normal, hovered))
    view.close()
    print(sheet, "tree hover passed")
