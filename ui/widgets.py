
import os
from PyQt6.QtWidgets import (
    QLabel, QFrame, QVBoxLayout, QHBoxLayout, QSizePolicy, QWidget
)
from PyQt6.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve, QSize
from PyQt6.QtGui import QDragEnterEvent, QDropEvent, QFont, QColor


class DropZone(QFrame):

    file_dropped = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("dropZoneFrame")
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(140)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(8)

        self._icon = QLabel("📄")
        self._icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._icon.setStyleSheet("font-size: 36px; background: transparent;")

        self._main_text = QLabel("Drag & drop your .docx template here")
        self._main_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._main_text.setStyleSheet(
            "font-size: 14px; font-weight: 600; color: #b0b4cc; background: transparent;"
        )

        self._sub_text = QLabel("or click to browse")
        self._sub_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._sub_text.setStyleSheet(
            "font-size: 12px; color: #6b6f8a; background: transparent;"
        )

        layout.addWidget(self._icon)
        layout.addWidget(self._main_text)
        layout.addWidget(self._sub_text)

        self._file_path = None

    def mousePressEvent(self, event):
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Template", "", "Word Documents (*.docx)"
        )
        if path:
            self._set_file(path)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if any(u.toLocalFile().endswith(".docx") for u in urls):
                event.acceptProposedAction()
                self.setProperty("dragActive", "true")
                self._refresh_style()

    def dragLeaveEvent(self, event):
        self.setProperty("dragActive", "false")
        self._refresh_style()

    def dropEvent(self, event: QDropEvent):
        self.setProperty("dragActive", "false")
        urls = event.mimeData().urls()
        for url in urls:
            path = url.toLocalFile()
            if path.endswith(".docx"):
                self._set_file(path)
                break

    def _set_file(self, path: str):
        self._file_path = path
        filename = os.path.basename(path)
        self._icon.setText("✅")
        self._main_text.setText(filename)
        self._sub_text.setText("Template loaded — click to change")
        self.setProperty("fileLoaded", "true")
        self._refresh_style()
        self.file_dropped.emit(path)

    def _refresh_style(self):
        self.style().unpolish(self)
        self.style().polish(self)

    def reset(self):
        self._file_path = None
        self._icon.setText("📄")
        self._main_text.setText("Drag & drop your .docx template here")
        self._sub_text.setText("or click to browse")
        self.setProperty("fileLoaded", "false")
        self.setProperty("dragActive", "false")
        self._refresh_style()

    @property
    def file_path(self):
        return self._file_path


class SectionBadge(QLabel):


    STATES = {
        "pending": ("badgePending", ""),
        "active":  ("badgeActive",  " ⏳"),
        "done":    ("badgeDone",    " ✅"),
    }

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self._title = title
        self.set_state("pending")

    def set_state(self, state: str):
        obj_name, suffix = self.STATES.get(state, self.STATES["pending"])
        self.setObjectName(obj_name)
        self.setText(self._title + suffix)
        self._refresh_style()

    def _refresh_style(self):
        self.style().unpolish(self)
        self.style().polish(self)


class SectionGrid(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sectionGrid")
        self._layout = _FlowLayout(self, spacing=8)
        self._badges: dict[str, SectionBadge] = {}

    def set_sections(self, titles: list[str]):
        # Clear existing
        for badge in self._badges.values():
            self._layout.removeWidget(badge)
            badge.deleteLater()
        self._badges.clear()

        for title in titles:
            badge = SectionBadge(title, self)
            self._badges[title] = badge
            self._layout.addWidget(badge)

    def mark_active(self, title: str):
        if title in self._badges:
            self._badges[title].set_state("active")

    def mark_done(self, title: str):
        if title in self._badges:
            self._badges[title].set_state("done")

    def reset(self):
        for badge in self._badges.values():
            badge.set_state("pending")


from PyQt6.QtWidgets import QLayout, QWidgetItem
from PyQt6.QtCore import QRect, QPoint


class _FlowLayout(QLayout):
    def __init__(self, parent=None, spacing=6):
        super().__init__(parent)
        self._items: list[QWidgetItem] = []
        self._spacing = spacing

    def addItem(self, item):
        self._items.append(item)

    def addWidget(self, widget):
        from PyQt6.QtWidgets import QWidgetItem
        self.addItem(QWidgetItem(widget))

    def removeWidget(self, widget):
        self._items = [i for i in self._items if i.widget() is not widget]

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index):
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QRect(0, 0, width, 0), dry_run=True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, dry_run=False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        return size

    def _do_layout(self, rect, dry_run):
        x, y = rect.x(), rect.y()
        row_height = 0
        for item in self._items:
            widget = item.widget()
            if widget is None:
                continue
            widget.adjustSize()
            w = widget.sizeHint().width() + self._spacing
            h = widget.sizeHint().height() + self._spacing
            if x + w > rect.right() and row_height > 0:
                x = rect.x()
                y += row_height
                row_height = 0
            if not dry_run:
                widget.setGeometry(QRect(QPoint(x, y), widget.sizeHint()))
            x += w
            row_height = max(row_height, h)
        return y + row_height - rect.y()
