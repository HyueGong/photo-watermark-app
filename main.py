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
from core import templates as tmpl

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

        # Try load last session at startup
        self._load_last_session()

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

        # Templates menu
        templates_menu = menubar.addMenu("&Templates")
        save_tpl = QAction("保存当前为模板…", self)
        save_tpl.triggered.connect(self._save_template)
        templates_menu.addAction(save_tpl)

        load_tpl = QAction("加载模板…", self)
        load_tpl.triggered.connect(self._load_template)
        templates_menu.addAction(load_tpl)

        del_tpl = QAction("删除模板…", self)
        del_tpl.triggered.connect(self._delete_template)
        templates_menu.addAction(del_tpl)

        rename_tpl = QAction("重命名模板…", self)
        rename_tpl.triggered.connect(self._rename_template)
        templates_menu.addAction(rename_tpl)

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

    # ------- Templates helpers -------
    def _current_settings_bundle(self) -> dict:
        nx, ny = self.preview.getNormalizedPosition()
        return {
            "watermark": self.controls.getSettings(),
            "position": {"nx": nx, "ny": ny},
            "export": self.controls.getExportOptions(),
        }

    def _apply_settings_bundle(self, data: dict) -> None:
        if not data:
            return
        wm = data.get("watermark", {})
        pos = data.get("position", {})
        exp = data.get("export", {})
        if wm:
            self.controls.applySettings(wm)
        if pos:
            nx = float(pos.get("nx", 0.5))
            ny = float(pos.get("ny", 0.5))
            self.preview.setNormalizedPosition(nx, ny)
        # apply export parts that exist
        if exp:
            # Set widgets without emitting settingsChanged
            from PyQt5.QtCore import QSignalBlocker
            blockers = [
                QSignalBlocker(self.controls.format_combo),
                QSignalBlocker(self.controls.naming_combo),
                QSignalBlocker(self.controls.prefix_edit),
                QSignalBlocker(self.controls.suffix_edit),
                QSignalBlocker(self.controls.jpeg_quality),
                QSignalBlocker(self.controls.resize_percent),
                QSignalBlocker(self.controls.output_folder),
            ]
            try:
                if "format" in exp:
                    idx = self.controls.format_combo.findText(str(exp.get("format", "PNG")).upper())
                    if idx >= 0:
                        self.controls.format_combo.setCurrentIndex(idx)
                if "naming" in exp:
                    idx = self.controls.naming_combo.findText(str(exp.get("naming", "原名")))
                    if idx >= 0:
                        self.controls.naming_combo.setCurrentIndex(idx)
                if "prefix" in exp:
                    self.controls.prefix_edit.setText(str(exp.get("prefix", "")))
                if "suffix" in exp:
                    self.controls.suffix_edit.setText(str(exp.get("suffix", "")))
                if "quality" in exp:
                    self.controls.jpeg_quality.setValue(int(exp.get("quality", 90)))
                if "resize_percent" in exp:
                    self.controls.resize_percent.setValue(int(exp.get("resize_percent", 100)))
                if "output_folder" in exp:
                    self.controls.output_folder.setText(str(exp.get("output_folder", "")))
            finally:
                del blockers

    def _save_template(self) -> None:
        from PyQt5.QtWidgets import QInputDialog, QMessageBox
        name, ok = QInputDialog.getText(self, "保存模板", "模板名称：")
        if not ok or not name.strip():
            return
        data = self._current_settings_bundle()
        try:
            path = tmpl.save_template(name.strip(), data)
            self.statusBar().showMessage(f"模板已保存: {os.path.basename(path)}", 3000)
        except Exception as e:
            QMessageBox.critical(self, "保存失败", str(e))

    def _load_template(self) -> None:
        from PyQt5.QtWidgets import QInputDialog, QMessageBox
        names = tmpl.list_templates()
        if not names:
            QMessageBox.information(self, "加载模板", "暂无可用模板。")
            return
        name, ok = QInputDialog.getItem(self, "加载模板", "选择模板：", names, 0, False)
        if not ok:
            return
        data = tmpl.load_template(str(name))
        if not data:
            QMessageBox.warning(self, "加载失败", "模板文件不可用或已损坏。")
            return
        self._apply_settings_bundle(data)
        self.statusBar().showMessage(f"已加载模板：{name}", 3000)

    def _delete_template(self) -> None:
        from PyQt5.QtWidgets import QInputDialog, QMessageBox
        names = tmpl.list_templates()
        if not names:
            QMessageBox.information(self, "删除模板", "暂无可删除的模板。")
            return
        name, ok = QInputDialog.getItem(self, "删除模板", "选择要删除的模板：", names, 0, False)
        if not ok:
            return
        if tmpl.delete_template(str(name)):
            self.statusBar().showMessage(f"已删除模板：{name}", 3000)
        else:
            QMessageBox.warning(self, "删除失败", "无法删除模板文件。")

    def _rename_template(self) -> None:
        from PyQt5.QtWidgets import QInputDialog, QMessageBox
        names = tmpl.list_templates()
        if not names:
            QMessageBox.information(self, "重命名模板", "暂无可重命名的模板。")
            return
        old_name, ok = QInputDialog.getItem(self, "重命名模板", "选择要重命名的模板：", names, 0, False)
        if not ok:
            return
        new_name, ok2 = QInputDialog.getText(self, "重命名模板", "新的模板名称：")
        if not ok2 or not str(new_name).strip():
            return
        if str(new_name).strip() in names:
            QMessageBox.warning(self, "重命名失败", "同名模板已存在。")
            return
        if tmpl.rename_template(str(old_name), str(new_name).strip()):
            self.statusBar().showMessage(f"模板已重命名：{old_name} → {new_name}", 3000)
        else:
            QMessageBox.warning(self, "重命名失败", "无法重命名模板文件。")

    def _load_last_session(self) -> None:
        data = tmpl.load_last_session()
        if data:
            self._apply_settings_bundle(data)
            return
        # Fallback: load default template if exists
        for candidate in ("默认", "default"):
            t = tmpl.load_template(candidate)
            if t:
                self._apply_settings_bundle(t)
                self.statusBar().showMessage(f"已加载默认模板：{candidate}", 3000)
                break

    def closeEvent(self, event) -> None:  # type: ignore[override]
        # Save last session settings silently
        try:
            tmpl.save_last_session(self._current_settings_bundle())
        finally:
            super().closeEvent(event)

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