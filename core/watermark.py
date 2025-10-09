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
    pix = QPixmap(src_path)
    if pix.isNull():
        return False

    if resize_scale and resize_scale > 0:
        target_w = max(1, int(pix.width() * resize_scale))
        target_h = max(1, int(pix.height() * resize_scale))
        pix = pix.scaled(target_w, target_h, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    painter = QPainter(pix)
    try:
        font = QFont(font_family if font_family else painter.font().family(), font_size)
        font.setBold(bold)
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
        cx = nx * pix.width()
        cy = ny * pix.height()
        half_w = text_width / 2
        half_h = text_height / 2
        min_cx = half_w
        max_cx = max(half_w, pix.width() - half_w)
        min_cy = half_h
        max_cy = max(half_h, pix.height() - half_h)
        cx = max(min_cx, min(cx, max_cx))
        cy = max(min_cy, min(cy, max_cy))
        target_x = int(cx - half_w)
        target_y = int(cy - half_h)

        if shadow:
            painter.setPen(QColor(0, 0, 0, int(0.6 * 255)))
            base_y = target_y + ascent
            for dy in (1, 2):
                y = base_y + dy
                for i, line in enumerate(lines):
                    painter.drawText(target_x + 2, y + i * line_height, line)

        r, g, b = color_rgb
        painter.setPen(QColor(r, g, b, int(opacity_percent * 2.55)))
        base_y = target_y + ascent
        for i, line in enumerate(lines):
            painter.drawText(target_x, base_y + i * line_height, line)
    finally:
        painter.end()

    fmt = output_format.upper()
    if fmt not in {"PNG", "JPG", "JPEG"}:
        fmt = "PNG"

    image: QImage = pix.toImage()
    if fmt in {"JPG", "JPEG"}:
        quality = 90 if jpeg_quality is None else max(0, min(100, int(jpeg_quality)))
        return image.save(dst_path, "JPEG", quality)
    else:
        return image.save(dst_path, "PNG")
