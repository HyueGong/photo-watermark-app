# -*- coding: utf-8 -*-
import os
import sys
from typing import List

from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QPixmap, QIcon
from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QFileDialog,
    QAction,
    QStatusBar,
    QVBoxLayout,
    QMessageBox,
)

from ui.preview import PreviewLabel
from ui.watermark_controls import WatermarkControlPanel
from core.watermark import apply_text_watermark

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff"}


def is_image_file(path: str) -> bool:
    _, ext = os.path.splitext(path)
    return ext.lower() in IMAGE_EXTENSIONS


def collect_images_in_folder(root_dir: str) -> List[str]:
    images: List[str] = []
    for dirpath, _, filenames in os.walk(root_dir):
        for name in filenames:
            full = os.path.join(dirpath, name)
            if os.path.isfile(full) and is_image_file(full):
                images.append(full)
    return images


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Photo Watermark App")
        self.resize(1200, 750)
        self.setAcceptDrops(True)

        # Central layout: left list, middle preview, right controls
        central = QWidget(self)
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)

        # Left: image list
        self.list_widget = QListWidget(self)
        self.list_widget.setSelectionMode(QListWidget.ExtendedSelection)
        self.list_widget.setIconSize(QSize(80, 80))
        self.list_widget.currentItemChanged.connect(self.on_item_changed)
        root_layout.addWidget(self.list_widget, 1)

        # Middle: preview
        middle_box = QVBoxLayout()
        self.preview = PreviewLabel(self)
        middle_box.addWidget(self.preview, 1)
        root_layout.addLayout(middle_box, 3)

        # Right: watermark controls
        self.controls = WatermarkControlPanel(self)
        self.controls.settingsChanged.connect(self.preview.setWatermarkSettings)
        self.controls.presetSelected.connect(lambda p: self.preview.setNormalizedPosition(p[0], p[1]))
        self.controls.exportRequested.connect(self._on_export_requested)
        root_layout.addWidget(self.controls, 2)

        self._init_menu()
        self._init_statusbar()

    def _init_menu(self) -> None:
        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")

        import_images_action = QAction("Import &Images", self)
        import_images_action.triggered.connect(self.import_images)
        file_menu.addAction(import_images_action)

        import_folder_action = QAction("Import &Folder", self)
        import_folder_action.triggered.connect(self.import_folder)
        file_menu.addAction(import_folder_action)

        file_menu.addSeparator()
        exit_action = QAction("E&xit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        help_menu = menubar.addMenu("&Help")
        about_action = QAction("&About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    def _init_statusbar(self) -> None:
        status = QStatusBar(self)
        self.setStatusBar(status)
        status.showMessage("Ready")

    # Menu actions
    def import_images(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Images",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp *.tif *.tiff)"
        )
        if files:
            self.add_images(files)

    def import_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Folder", "")
        if not folder:
            return
        paths: List[str] = collect_images_in_folder(folder)
        if paths:
            self.add_images(paths)

    def show_about(self) -> None:
        self.statusBar().showMessage("Photo Watermark App - UI prototype", 3000)

    # Drag & drop
    def dragEnterEvent(self, event) -> None:  # type: ignore[override]
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if is_image_file(url.toLocalFile()) or os.path.isdir(url.toLocalFile()):
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event) -> None:  # type: ignore[override]
        if not event.mimeData().hasUrls():
            event.ignore()
            return
        files: List[str] = []
        for url in event.mimeData().urls():
            local_path = url.toLocalFile()
            if os.path.isdir(local_path):
                files.extend(collect_images_in_folder(local_path))
            elif os.path.isfile(local_path) and is_image_file(local_path):
                files.append(local_path)
        if files:
            self.add_images(files)
            event.acceptProposedAction()
        else:
            event.ignore()

    # UI wiring
    def add_images(self, paths: List[str]) -> None:
        existing = {self.list_widget.item(i).data(Qt.UserRole) for i in range(self.list_widget.count())}
        first_new: str = ""
        for path in paths:
            if path in existing:
                continue
            icon = self._make_icon(path)
            item = QListWidgetItem(icon, os.path.basename(path))
            item.setData(Qt.UserRole, path)
            self.list_widget.addItem(item)
            if not first_new:
                first_new = path
        # Select the first added image if none selected
        if self.list_widget.currentItem() is None and self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(self.list_widget.count() - 1 if not first_new else self._row_for_path(first_new))
        self.statusBar().showMessage(f"Loaded {len(paths)} image(s)", 3000)

    def _row_for_path(self, path: str) -> int:
        for i in range(self.list_widget.count()):
            if self.list_widget.item(i).data(Qt.UserRole) == path:
                return i
        return 0

    def _make_icon(self, path: str) -> QIcon:
        pix = QPixmap(path)
        if not pix.isNull():
            thumb = pix.scaled(80, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            return QIcon(thumb)
        return QIcon()

    def on_item_changed(self, current: QListWidgetItem, previous: QListWidgetItem) -> None:  # type: ignore[override]
        if not current:
            self.preview.setImagePath(None)
            return
        path = current.data(Qt.UserRole)
        if not path:
            self.preview.setImagePath(None)
            return
        self.preview.setImagePath(path)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        # PreviewLabel handles its own rescaling on resize

    # ============== Export Wiring ==============
    def _on_export_requested(self, opts: dict) -> None:
        text_settings = {
            "text": self.controls.text_edit.toPlainText(),
            "opacity": self.controls.opacity_slider.value(),
            "fontFamily": self.controls.font_combo.currentFont().family(),
            "fontSize": self.controls.font_size.value(),
            "bold": self.controls.bold_chk.isChecked(),
            "italic": self.controls.italic_chk.isChecked(),
            "color": (self.controls._color.red(), self.controls._color.green(), self.controls._color.blue()),
            "shadow": self.controls.shadow_chk.isChecked(),
        }
        nx, ny = self.preview.getNormalizedPosition()

        selected = self.list_widget.selectedItems()
        items = selected if selected else [self.list_widget.item(i) for i in range(self.list_widget.count())]
        if not items:
            QMessageBox.warning(self, "导出", "请先导入并选择至少一张图片。")
            return

        out_dir = opts.get("output_folder", "")
        if not out_dir:
            QMessageBox.warning(self, "导出", "请先选择输出文件夹。")
            return
        src_dirs = {os.path.dirname(it.data(Qt.UserRole)) for it in items}
        if out_dir in src_dirs:
            QMessageBox.warning(self, "导出", "禁止导出到原图片所在的文件夹，请选择其他目录。")
            return
        os.makedirs(out_dir, exist_ok=True)

        fmt = opts.get("format", "PNG").upper()
        naming = opts.get("naming", "原名")
        # Trim spaces; treat empty prefix/suffix as no-op
        prefix = (opts.get("prefix", "") or "").strip()
        suffix = (opts.get("suffix", "") or "").strip()
        jpeg_quality = int(opts.get("quality", 90))
        resize_percent = int(opts.get("resize_percent", 100))
        resize_scale = max(1, resize_percent) / 100.0

        success = 0
        for it in items:
            src_path = it.data(Qt.UserRole)
            base, ext = os.path.splitext(os.path.basename(src_path))
            # Apply naming rule; if prefix/suffix is empty, fallback to base
            if naming == "前缀" and prefix:
                out_name = f"{prefix}{base}"
            elif naming == "后缀" and suffix:
                out_name = f"{base}{suffix}"
            else:
                out_name = base
            out_ext = ".png" if fmt == "PNG" else ".jpg"
            dst_path = os.path.join(out_dir, out_name + out_ext)

            ok = apply_text_watermark(
                src_path=src_path,
                dst_path=dst_path,
                text=text_settings["text"],
                nx=nx,
                ny=ny,
                font_family=text_settings["fontFamily"],
                font_size=int(text_settings["fontSize"]),
                bold=bool(text_settings["bold"]),
                italic=bool(text_settings["italic"]),
                color_rgb=text_settings["color"],
                opacity_percent=int(text_settings["opacity"]),
                shadow=bool(text_settings["shadow"]),
                output_format=fmt,
                jpeg_quality=jpeg_quality,
                resize_scale=resize_scale,
            )
            if ok:
                success += 1

        self.statusBar().showMessage(f"导出完成：{success}/{len(items)}", 5000)
        if success == 0:
            QMessageBox.warning(self, "导出", "导出失败，请检查设置或路径是否正确。")


def main() -> None:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()