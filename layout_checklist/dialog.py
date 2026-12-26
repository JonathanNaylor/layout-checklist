from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QGuiApplication
from qgis.PyQt.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView, QLabel,
    QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
)
from qgis.core import QgsApplication, QgsProject

from .checks import LOOK, MISSING, OK, check_layout

STATES = {
    OK: ("Fine", "/mIconSuccess.svg"),
    LOOK: ("Look again", "/mIconWarning.svg"),
    MISSING: ("Missing", "/mIconCritical.svg"),
}


class ChecklistDialog(QDialog):
    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.results = []
        self.setWindowTitle("Layout Checklist")
        self.resize(720, 430)

        self.layouts = QComboBox()
        self.again = QPushButton("Check again")
        top = QHBoxLayout()
        top.addWidget(QLabel("Print layout:"))
        top.addWidget(self.layouts, 1)
        top.addWidget(self.again)

        self.summary = QLabel()
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Check", "Result", "What was found"])
        self.tree.setRootIsDecorated(False)
        self.tree.setWordWrap(True)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.setToolTip("Double-click a row to select the items in the layout")

        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.copy = self.buttons.addButton("Copy as text", QDialogButtonBox.ButtonRole.ActionRole)

        box = QVBoxLayout(self)
        box.addLayout(top)
        box.addWidget(self.summary)
        box.addWidget(self.tree)
        box.addWidget(QLabel("These are prompts, not rules. Your assignment brief comes first."))
        box.addWidget(self.buttons)

        self.layouts.currentIndexChanged.connect(self.run)
        self.again.clicked.connect(self.refresh)
        self.copy.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.as_text()))
        self.tree.itemDoubleClicked.connect(self.show_items)
        self.buttons.rejected.connect(self.reject)
        self.refresh()

    def refresh(self):
        current = self.layouts.currentText()
        names = sorted((layout.name() for layout in QgsProject.instance().layoutManager().printLayouts()), key=str.lower)
        self.layouts.blockSignals(True)
        self.layouts.clear()
        self.layouts.addItems(names)
        if current in names:
            self.layouts.setCurrentText(current)
        self.layouts.blockSignals(False)
        self.run()

    def layout_now(self):
        name = self.layouts.currentText()
        return QgsProject.instance().layoutManager().layoutByName(name) if name else None

    def run(self, *_):
        self.tree.clear()
        self.results = []
        layout = self.layout_now()
        if layout is None:
            self.summary.setText("This project has no print layout yet. Make one with Project | New Print Layout.")
            return
        self.results = check_layout(layout)
        for number, result in enumerate(self.results):
            label, icon = STATES[result.state]
            row = QTreeWidgetItem([result.name, label, result.detail])
            row.setIcon(1, QgsApplication.getThemeIcon(icon))
            row.setToolTip(2, result.detail)
            row.setData(0, Qt.ItemDataRole.UserRole, number)
            self.tree.addTopLevelItem(row)
        count = {state: sum(r.state == state for r in self.results) for state in STATES}
        self.summary.setText("%d fine, %d to look at again, %d missing" % (count[OK], count[LOOK], count[MISSING]))

    def show_items(self, row, _column=0):
        result = self.results[row.data(0, Qt.ItemDataRole.UserRole)]
        layout = self.layout_now()
        if not result.items or layout is None:
            return
        self.iface.openLayoutDesigner(layout)
        layout.deselectAll()
        for item in result.items:
            item.setSelected(True)

    def as_text(self):
        lines = ["Layout Checklist: %s" % self.layouts.currentText()]
        lines += ["[%s] %s: %s" % (STATES[r.state][0], r.name, r.detail) for r in self.results]
        return "\n".join(lines)
