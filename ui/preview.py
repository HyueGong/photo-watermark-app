# -*- coding: utf-8 -*-
import os
from typing import Optional, Tuple

from PyQt5.QtCore import Qt, QPoint, QRect, QSize
from PyQt5.QtGui import QPixmap, QPainter, QColor, QFont, QPen
from PyQt5.QtWidgets import QLabel


class PreviewLabel(QLabel):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumWidth(400)
        self.setMouseTracking(True)
        self._image: Optional[QPixmap] = None
        self._scaled_image: Optional[QPixmap] = None
        self._watermark_text: str = ""
        self._watermark_color: Tuple[int, int, int] = (255, 255, 255)
        self._watermark_opacity: int = 70  # 0..100
        self._font_family: str = ""
        self._font_size: int = 28
        self._bold: bool = False
        self._italic: bool = False
        self._shadow: bool = False
        # Normalized position within the image rect (0..1). (0,0) top-left, (1,1) bottom-right
        self._norm_pos: Tuple[float, float] = (0.5, 0.5)
        self._dragging = False
        self._drag_offset = QPoint(0, 0)

    def getNormalizedPosition(self) -> Tuple[float, float]:
        return self._norm_pos

    def setImagePath(self, path: Optional[str]) -> None:
        if path and os.path.isfile(path):
            pix = QPixmap(path)
            self._image = pix if not pix.isNull() else None
        else:
            self._image = None
        self._rescale()
        self.update()

    def setWatermarkSettings(self, settings: dict) -> None:
        self._watermark_text = settings.get("text", "")
        self._watermark_opacity = int(settings.get("opacity", 70))
        color = settings.get("color", (255, 255, 255))
        self._watermark_color = (int(color[0]), int(color[1]), int(color[2]))
        self._font_family = str(settings.get("fontFamily", ""))
        self._font_size = int(settings.get("fontSize", 28))
        self._bold = bool(settings.get("bold", False))
        self._italic = bool(settings.get("italic", False))
        self._shadow = bool(settings.get("shadow", False))
        self.update()

    def setNormalizedPosition(self, nx: float, ny: float) -> None:
        self._norm_pos = (max(0.0, min(1.0, nx)), max(0.0, min(1.0, ny)))
        self.update()

    # Painting
    def paintEvent(self, event) -> None:  # type: ignore[override]
        super().paintEvent(event)
        if self._scaled_image is None or self._scaled_image.isNull():
            return
        painter = QPainter(self)
        try:
            # Draw image centered
            img_rect = self._imageRect()
            painter.drawPixmap(img_rect, self._scaled_image)

            if not self._watermark_text:
                return

            # Calculate scale factor between original and displayed image
            if self._image and not self._image.isNull():
                scale_factor = self._scaled_image.width() / max(1, self._image.width())
            else:
                scale_factor = 1.0
            
            # Scale font size according to image scale
            scaled_font_size = max(1, int(self._font_size * scale_factor))
            
            # Build font with scaled size
            font = QFont(self._font_family if self._font_family else painter.font().family(), scaled_font_size)
            if self._bold:
                font.setBold(True)
                font.setWeight(QFont.Bold)  # Ensure bold is applied with weight
            else:
                font.setBold(False)
                font.setWeight(QFont.Normal)
            font.setItalic(self._italic)
            painter.setFont(font)

            # Compute text size by using a temporary metrics
            metrics = painter.fontMetrics()
            text = self._watermark_text
            # allow multiline
            lines = text.splitlines() or [""]
            line_height = metrics.lineSpacing()
            adv = getattr(metrics, "horizontalAdvance", None)
            if adv is None:
                # fallback for older Qt
                width_func = metrics.width
            else:
                width_func = adv
            text_width = max([width_func(line) for line in lines]) if lines else 0
            # precise bounding height using ascent/descent
            ascent = metrics.ascent()
            descent = metrics.descent()
            text_height = ascent + descent + (len(lines) - 1) * line_height

            # Position in widget with edge clamping to avoid clipping
            nx, ny = self._norm_pos
            center_x = img_rect.left() + nx * img_rect.width()
            center_y = img_rect.top() + ny * img_rect.height()
            half_w = text_width / 2
            half_h = text_height / 2
            # Clamp center so full text box remains inside image rect
            min_cx = img_rect.left() + half_w
            max_cx = img_rect.left() + img_rect.width() - half_w
            min_cy = img_rect.top() + half_h
            max_cy = img_rect.top() + img_rect.height() - half_h
            clamped_cx = max(min_cx, min(center_x, max_cx)) if img_rect.width() > 0 else center_x
            clamped_cy = max(min_cy, min(center_y, max_cy)) if img_rect.height() > 0 else center_y
            target_x = int(clamped_cx - half_w)
            target_y = int(clamped_cy - half_h)

            # Shadow
            if self._shadow:
                shadow_pen = QPen(QColor(0, 0, 0, int(0.6 * 255)))
                painter.setPen(shadow_pen)
                base_y = target_y + ascent
                for dy in (1, 2):
                    y = base_y + dy
                    for i, line in enumerate(lines):
                        painter.drawText(target_x + 2, y + i * line_height, line)

            # Main text with color and opacity
            r, g, b = self._watermark_color
            base_y = target_y + ascent
            
            if self._bold:
                # Simulate bold by drawing text multiple times with slight offsets
                # This works for all fonts, including those without true bold variants
                painter.setPen(QColor(r, g, b, int(self._watermark_opacity * 2.55)))
                offsets = [(0, 0), (1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)]
                for offset_x, offset_y in offsets:
                    for i, line in enumerate(lines):
                        painter.drawText(target_x + offset_x, base_y + i * line_height + offset_y, line)
            else:
                # Normal text - draw once
                painter.setPen(QColor(r, g, b, int(self._watermark_opacity * 2.55)))
                for i, line in enumerate(lines):
                    painter.drawText(target_x, base_y + i * line_height, line)
        finally:
            painter.end()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self._rescale()

    def _rescale(self) -> None:
        if self._image is None or self._image.isNull():
            self._scaled_image = None
            return
        # scale to fit maintaining aspect ratio within the available rect
        target_size = self._availableImageRect().size()
        if target_size.width() <= 0 or target_size.height() <= 0:
            self._scaled_image = None
            return
        self._scaled_image = self._image.scaled(
            QSize(target_size.width(), target_size.height()),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )

    def _availableImageRect(self) -> QRect:
        # Use full label rect for image area
        return self.rect()

    def _imageRect(self) -> QRect:
        # Center the scaled image inside the label
        if self._scaled_image is None:
            return QRect(0, 0, 0, 0)
        w, h = self._scaled_image.width(), self._scaled_image.height()
        x = (self.width() - w) // 2
        y = (self.height() - h) // 2
        return QRect(x, y, w, h)

    # Dragging watermark
    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() != 1:  # Left button
            return
        img_rect = self._imageRect()
        if img_rect.isEmpty():
            return
        
        # Calculate scale factor
        if self._image and not self._image.isNull() and self._scaled_image and not self._scaled_image.isNull():
            scale_factor = self._scaled_image.width() / max(1, self._image.width())
        else:
            scale_factor = 1.0
        
        scaled_font_size = max(1, int(self._font_size * scale_factor))
        
        # compute current text top-left for reference
        painter = QPainter(self)
        font = QFont(self._font_family if self._font_family else painter.font().family(), scaled_font_size)
        if self._bold:
            font.setBold(True)
            font.setWeight(QFont.Bold)
        else:
            font.setBold(False)
            font.setWeight(QFont.Normal)
        font.setItalic(self._italic)
        painter.setFont(font)
        metrics = painter.fontMetrics()
        lines = (self._watermark_text or "").splitlines() or [""]
        line_height = metrics.lineSpacing()
        text_width = max([metrics.width(line) for line in lines]) if lines else 0
        text_height = line_height * len(lines)
        nx, ny = self._norm_pos
        target_x = int(img_rect.left() + nx * img_rect.width() - text_width / 2)
        target_y = int(img_rect.top() + ny * img_rect.height() - text_height / 2)
        painter.end()

        # Start drag when clicking inside image; prefer text box offset if inside text
        text_rect = QRect(target_x, target_y, text_width, text_height)
        if img_rect.contains(event.pos()):
            self._dragging = True
            self.setCursor(Qt.ClosedHandCursor)
            if text_rect.contains(event.pos()):
                self._drag_offset = event.pos() - text_rect.topLeft()
            else:
                # If clicked elsewhere in image, center text under cursor
                self._drag_offset = QPoint(text_width // 2, text_height // 2)

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if not self._dragging or not (event.buttons() & 1):  # Qt.LeftButton
            return
        img_rect = self._imageRect()
        if img_rect.isEmpty():
            return
        
        # Calculate scale factor
        if self._image and not self._image.isNull() and self._scaled_image and not self._scaled_image.isNull():
            scale_factor = self._scaled_image.width() / max(1, self._image.width())
        else:
            scale_factor = 1.0
        
        scaled_font_size = max(1, int(self._font_size * scale_factor))
        
        # compute text dimensions for current settings
        painter = QPainter(self)
        font = QFont(self._font_family if self._font_family else painter.font().family(), scaled_font_size)
        if self._bold:
            font.setBold(True)
            font.setWeight(QFont.Bold)
        else:
            font.setBold(False)
            font.setWeight(QFont.Normal)
        font.setItalic(self._italic)
        painter.setFont(font)
        metrics = painter.fontMetrics()
        lines = (self._watermark_text or "").splitlines() or [""]
        line_height = metrics.lineSpacing()
        adv = getattr(metrics, "horizontalAdvance", None)
        if adv is None:
            width_func = metrics.width
        else:
            width_func = adv
        text_width = max([width_func(line) for line in lines]) if lines else 0
        text_height = line_height * len(lines)
        painter.end()

        # compute new top-left for text based on mouse position minus offset
        new_top_left = event.pos() - self._drag_offset
        # clamp within image rect keeping entire text visible
        max_left = img_rect.left() + img_rect.width() - text_width
        max_top = img_rect.top() + img_rect.height() - text_height
        new_top_left.setX(max(img_rect.left(), min(new_top_left.x(), max_left)))
        new_top_left.setY(max(img_rect.top(), min(new_top_left.y(), max_top)))

        center_x = new_top_left.x() + text_width / 2
        center_y = new_top_left.y() + text_height / 2
        nx = (center_x - img_rect.left()) / max(1, img_rect.width())
        ny = (center_y - img_rect.top()) / max(1, img_rect.height())
        self._norm_pos = (max(0.0, min(1.0, nx)), max(0.0, min(1.0, ny)))
        self.update()

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == 1:
            self._dragging = False
            self.setCursor(Qt.ArrowCursor)
