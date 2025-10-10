# -*- coding: utf-8 -*-
import os
from typing import Tuple, Optional

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap, QPainter, QColor, QFont, QImage

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp", ".tif", ".tiff"}


def is_image_file(path: str) -> bool:
    _, ext = os.path.splitext(path)
    return ext.lower() in IMAGE_EXTENSIONS


def apply_text_watermark(
    src_path: str,
    dst_path: str,
    text: str,
    nx: float,
    ny: float,
    font_family: str,
    font_size: int,
    bold: bool,
    italic: bool,
    color_rgb: Tuple[int, int, int],
    opacity_percent: int,
    shadow: bool,
    output_format: str,
    jpeg_quality: Optional[int] = None,
    resize_scale: Optional[float] = None,
) -> bool:
    # Load image as QImage first for better compatibility
    image = QImage(src_path)
    if image.isNull():
        return False
    
    # Convert to ARGB32 format to ensure we can draw on it
    if image.format() != QImage.Format_ARGB32:
        image = image.convertToFormat(QImage.Format_ARGB32)

    if resize_scale and resize_scale > 0 and resize_scale != 1.0:
        target_w = max(1, int(image.width() * resize_scale))
        target_h = max(1, int(image.height() * resize_scale))
        image = image.scaled(target_w, target_h, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    # Create painter on QImage
    painter = QPainter(image)
    if not painter.isActive():
        return False
    
    try:
        font = QFont(font_family if font_family else painter.font().family(), font_size)
        if bold:
            font.setBold(True)
            font.setWeight(QFont.Bold)  # Ensure bold is applied with weight
        else:
            font.setBold(False)
            font.setWeight(QFont.Normal)
        font.setItalic(italic)
        painter.setFont(font)

        metrics = painter.fontMetrics()
        lines = (text or "").splitlines() or [""]
        line_height = metrics.lineSpacing()
        adv = getattr(metrics, "horizontalAdvance", None)
        if adv is None:
            width_func = metrics.width
        else:
            width_func = adv
        text_width = max([width_func(line) for line in lines]) if lines else 0
        ascent = metrics.ascent()
        descent = metrics.descent()
        text_height = ascent + descent + (len(lines) - 1) * line_height

        # Compute center from normalized position and clamp to keep full text inside image
        cx = nx * image.width()
        cy = ny * image.height()
        half_w = text_width / 2
        half_h = text_height / 2
        min_cx = half_w
        max_cx = max(half_w, image.width() - half_w)
        min_cy = half_h
        max_cy = max(half_h, image.height() - half_h)
        cx = max(min_cx, min(cx, max_cx))
        cy = max(min_cy, min(cy, max_cy))
        target_x = int(cx - half_w)
        target_y = int(cy - half_h)

        # Draw shadow
        if shadow:
            painter.setPen(QColor(0, 0, 0, int(0.6 * 255)))
            base_y = target_y + ascent
            for dy in (1, 2):
                y = base_y + dy
                for i, line in enumerate(lines):
                    painter.drawText(target_x + 2, y + i * line_height, line)

        # Draw main text
        r, g, b = color_rgb
        base_y = target_y + ascent
        
        if bold:
            # Simulate bold by drawing text multiple times with slight offsets
            # This works for all fonts, including those without true bold variants
            painter.setPen(QColor(r, g, b, int(opacity_percent * 2.55)))
            offsets = [(0, 0), (1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)]
            for offset_x, offset_y in offsets:
                for i, line in enumerate(lines):
                    painter.drawText(target_x + offset_x, base_y + i * line_height + offset_y, line)
        else:
            # Normal text - draw once
            painter.setPen(QColor(r, g, b, int(opacity_percent * 2.55)))
            for i, line in enumerate(lines):
                painter.drawText(target_x, base_y + i * line_height, line)
    finally:
        painter.end()

    fmt = output_format.upper()
    if fmt not in {"PNG", "JPG", "JPEG"}:
        fmt = "PNG"

    if fmt in {"JPG", "JPEG"}:
        quality = 90 if jpeg_quality is None else max(0, min(100, int(jpeg_quality)))
        return image.save(dst_path, "JPEG", quality)
    else:
        return image.save(dst_path, "PNG")
