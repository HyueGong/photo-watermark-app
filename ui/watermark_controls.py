# -*- coding: utf-8 -*-
from typing import Dict, Tuple

from PyQt5.QtCore import pyqtSignal
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QTextEdit,
    QSlider,
    QFontComboBox,
    QSpinBox,
    QCheckBox,
    QPushButton,
    QColorDialog,
    QGridLayout,
    QComboBox,
    QLineEdit,
    QFileDialog,
    QGroupBox,
)


class WatermarkControlPanel(QWidget):
    settingsChanged = pyqtSignal(dict)  # Dict[str, Any]
    presetSelected = pyqtSignal(tuple)  # (nx, ny)
    exportRequested = pyqtSignal(dict)  # Export options

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        self._color = QColor(255, 255, 255)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(8, 8, 8, 8)
        main_layout.setSpacing(8)

        # ========== Text settings ==========
        text_layout = QVBoxLayout()
        text_layout.addWidget(QLabel("文本水印:"))
        self.text_edit = QTextEdit(self)
        self.text_edit.setPlaceholderText("在此输入水印文本，支持多行…")
        self.text_edit.textChanged.connect(self._emit_settings)
        text_layout.addWidget(self.text_edit)
        main_layout.addLayout(text_layout)

        # Opacity
        op_layout = QHBoxLayout()
        op_layout.addWidget(QLabel("透明度:"))
        self.opacity_slider = QSlider(self)
        self.opacity_slider.setOrientation(1)  # Qt.Horizontal
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(70)
        self.opacity_slider.valueChanged.connect(self._emit_settings)
        op_layout.addWidget(self.opacity_slider)
        main_layout.addLayout(op_layout)

        # Font, size, bold, italic
        font_layout = QHBoxLayout()
        self.font_combo = QFontComboBox(self)
        self.font_combo.currentFontChanged.connect(self._emit_settings)
        font_layout.addWidget(self.font_combo)

        self.font_size = QSpinBox(self)
        self.font_size.setRange(6, 200)
        self.font_size.setValue(28)
        self.font_size.valueChanged.connect(self._emit_settings)
        font_layout.addWidget(QLabel("字号"))
        font_layout.addWidget(self.font_size)

        self.bold_chk = QCheckBox("粗体", self)
        self.bold_chk.stateChanged.connect(self._emit_settings)
        font_layout.addWidget(self.bold_chk)

        self.italic_chk = QCheckBox("斜体", self)
        self.italic_chk.stateChanged.connect(self._emit_settings)
        font_layout.addWidget(self.italic_chk)

        main_layout.addLayout(font_layout)

        # Color + Shadow
        style_layout = QHBoxLayout()
        self.color_btn = QPushButton("选择颜色", self)
        self.color_btn.clicked.connect(self._open_color_dialog)
        style_layout.addWidget(self.color_btn)

        self.shadow_chk = QCheckBox("阴影", self)
        self.shadow_chk.stateChanged.connect(self._emit_settings)
        style_layout.addWidget(self.shadow_chk)

        main_layout.addLayout(style_layout)

        # Preset positions: 3x3 grid
        grid_box = QGridLayout()
        grid_box.setHorizontalSpacing(4)
        grid_box.setVerticalSpacing(4)
        labels = ["左上", "上中", "右上", "左中", "居中", "右中", "左下", "下中", "右下"]
        presets = [
            (0.0, 0.0), (0.5, 0.0), (1.0, 0.0),
            (0.0, 0.5), (0.5, 0.5), (1.0, 0.5),
            (0.0, 1.0), (0.5, 1.0), (1.0, 1.0),
        ]
        for i, (label, pos) in enumerate(zip(labels, presets)):
            btn = QPushButton(label, self)
            btn.clicked.connect(lambda _=False, p=pos: self.presetSelected.emit(p))
            grid_box.addWidget(btn, i // 3, i % 3)
        main_layout.addLayout(grid_box)

        # ========== Export options ==========
        export_group = QGroupBox("导出")
        eg_layout = QVBoxLayout(export_group)

        # Output format
        fmt_layout = QHBoxLayout()
        fmt_layout.addWidget(QLabel("格式:"))
        self.format_combo = QComboBox(self)
        self.format_combo.addItems(["PNG", "JPEG"])
        fmt_layout.addWidget(self.format_combo)
        eg_layout.addLayout(fmt_layout)

        # Naming rule
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("命名:"))
        self.naming_combo = QComboBox(self)
        self.naming_combo.addItems(["原名", "前缀", "后缀"])  # keep/orig, prefix, suffix
        name_layout.addWidget(self.naming_combo)
        self.prefix_edit = QLineEdit(self)
        self.prefix_edit.setPlaceholderText("前缀，如 wm_")
        name_layout.addWidget(self.prefix_edit)
        self.suffix_edit = QLineEdit(self)
        self.suffix_edit.setPlaceholderText("后缀，如 _watermarked")
        name_layout.addWidget(self.suffix_edit)
        eg_layout.addLayout(name_layout)

        # JPEG quality
        qual_layout = QHBoxLayout()
        qual_layout.addWidget(QLabel("JPEG质量:"))
        self.jpeg_quality = QSpinBox(self)
        self.jpeg_quality.setRange(0, 100)
        self.jpeg_quality.setValue(90)
        qual_layout.addWidget(self.jpeg_quality)
        eg_layout.addLayout(qual_layout)

        # Resize scale
        resize_layout = QHBoxLayout()
        resize_layout.addWidget(QLabel("缩放(%):"))
        self.resize_percent = QSpinBox(self)
        self.resize_percent.setRange(1, 1000)
        self.resize_percent.setValue(100)
        resize_layout.addWidget(self.resize_percent)
        eg_layout.addLayout(resize_layout)

        # Output folder + export button
        folder_layout = QHBoxLayout()
        self.output_folder = QLineEdit(self)
        self.output_folder.setPlaceholderText("选择输出文件夹…")
        folder_btn = QPushButton("浏览", self)
        folder_btn.clicked.connect(self._choose_folder)
        folder_layout.addWidget(self.output_folder, 1)
        folder_layout.addWidget(folder_btn)
        eg_layout.addLayout(folder_layout)

        export_btn = QPushButton("开始导出", self)
        export_btn.clicked.connect(self._emit_export)
        eg_layout.addWidget(export_btn)

        main_layout.addWidget(export_group)

        main_layout.addStretch(1)
        self._emit_settings()

    def getSettings(self) -> Dict:
        """
        Return current watermark settings as a plain dict.
        """
        return {
            "text": self.text_edit.toPlainText(),
            "opacity": int(self.opacity_slider.value()),
            "fontFamily": self.font_combo.currentFont().family(),
            "fontSize": int(self.font_size.value()),
            "bold": bool(self.bold_chk.isChecked()),
            "italic": bool(self.italic_chk.isChecked()),
            "color": (self._color.red(), self._color.green(), self._color.blue()),
            "shadow": bool(self.shadow_chk.isChecked()),
        }

    def applySettings(self, settings: Dict) -> None:
        """
        Apply given settings dict to widgets and emit settingsChanged once.
        Missing keys are ignored.
        """
        # Block internal emissions during batch apply
        blockers = [
            self.text_edit,
            self.opacity_slider,
            self.font_combo,
            self.font_size,
            self.bold_chk,
            self.italic_chk,
            self.shadow_chk,
        ]
        for w in blockers:
            w.blockSignals(True)

        try:
            if "text" in settings:
                self.text_edit.setPlainText(str(settings.get("text", "")))
            if "opacity" in settings:
                self.opacity_slider.setValue(int(settings.get("opacity", 70)))
            if "fontFamily" in settings:
                # Set by family name
                from PyQt5.QtGui import QFont
                self.font_combo.setCurrentFont(QFont(str(settings.get("fontFamily", ""))))
            if "fontSize" in settings:
                self.font_size.setValue(int(settings.get("fontSize", 28)))
            if "bold" in settings:
                self.bold_chk.setChecked(bool(settings.get("bold", False)))
            if "italic" in settings:
                self.italic_chk.setChecked(bool(settings.get("italic", False)))
            if "color" in settings:
                r, g, b = settings.get("color", (255, 255, 255))
                self._color = QColor(int(r), int(g), int(b))
            if "shadow" in settings:
                self.shadow_chk.setChecked(bool(settings.get("shadow", False)))
        finally:
            for w in blockers:
                w.blockSignals(False)
        # Emit once after apply
        self._emit_settings()

    def getExportOptions(self) -> Dict:
        return {
            "format": self.format_combo.currentText().upper(),
            "naming": self.naming_combo.currentText(),
            "prefix": self.prefix_edit.text(),
            "suffix": self.suffix_edit.text(),
            "quality": int(self.jpeg_quality.value()),
            "resize_percent": int(self.resize_percent.value()),
            "output_folder": self.output_folder.text(),
        }

    def _open_color_dialog(self) -> None:
        # Non-modal dialog with real-time preview
        dlg = QColorDialog(self)
        dlg.setOption(QColorDialog.ShowAlphaChannel, False)
        dlg.setCurrentColor(self._color)
        dlg.currentColorChanged.connect(self._on_color_live)
        dlg.colorSelected.connect(self._on_color_final)
        dlg.rejected.connect(self._on_color_cancel)
        dlg.show()

    def _on_color_live(self, color: QColor) -> None:
        if color.isValid():
            self._color = color
            self._emit_settings()

    def _on_color_final(self, color: QColor) -> None:
        if color.isValid():
            self._color = color
            self._emit_settings()

    def _on_color_cancel(self) -> None:
        # keep current color; nothing to do
        pass

    def _choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "选择输出文件夹", "")
        if folder:
            self.output_folder.setText(folder)

    def _emit_settings(self) -> None:
        settings = {
            "text": self.text_edit.toPlainText(),
            "opacity": self.opacity_slider.value(),        # 0..100
            "fontFamily": self.font_combo.currentFont().family(),
            "fontSize": self.font_size.value(),
            "bold": self.bold_chk.isChecked(),
            "italic": self.italic_chk.isChecked(),
            "color": (self._color.red(), self._color.green(), self._color.blue()),
            "shadow": self.shadow_chk.isChecked(),
        }
        self.settingsChanged.emit(settings)

    def _emit_export(self) -> None:
        opts = {
            "format": self.format_combo.currentText().upper(),  # PNG/JPEG
            "naming": self.naming_combo.currentText(),           # 原名/前缀/后缀
            "prefix": self.prefix_edit.text(),
            "suffix": self.suffix_edit.text(),
            "quality": self.jpeg_quality.value(),               # 0..100
            "resize_percent": self.resize_percent.value(),      # 1..1000
            "output_folder": self.output_folder.text(),
        }
        self.exportRequested.emit(opts)
