"""Qt user interface for Pixel Palette."""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QMouseEvent, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QColorDialog, QFileDialog, QFrame, QHBoxLayout,
    QLabel, QMainWindow, QMessageBox, QPushButton, QRadioButton, QSlider,
    QStatusBar, QVBoxLayout, QWidget,
)

from .core import ReplaceMode, replace_color


class ImageView(QLabel):
    def __init__(self, picked_callback):
        super().__init__("Open an image to begin")
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(500, 400)
        self.setStyleSheet("background:#20242a;color:#aeb5bf;border-radius:8px")
        self.setCursor(Qt.CrossCursor)
        self.image: Image.Image | None = None
        self.display_rect = QRect()
        self.picked_callback = picked_callback

    def set_image(self, image: Image.Image | None) -> None:
        self.image = image
        self._render()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._render()

    def _render(self) -> None:
        if self.image is None:
            return
        rgba = self.image.convert("RGBA")
        raw = rgba.tobytes("raw", "RGBA")
        qimage = QImage(raw, rgba.width, rgba.height, QImage.Format_RGBA8888).copy()
        pixmap = QPixmap.fromImage(qimage).scaled(self.size() - QSize(24, 24), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.setPixmap(pixmap)
        self.display_rect = QRect(QPoint((self.width() - pixmap.width()) // 2, (self.height() - pixmap.height()) // 2), pixmap.size())

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self.image and self.display_rect.contains(event.position().toPoint()):
            x = int((event.position().x() - self.display_rect.left()) * self.image.width / self.display_rect.width())
            y = int((event.position().y() - self.display_rect.top()) * self.image.height / self.display_rect.height())
            self.picked_callback(min(x, self.image.width - 1), min(y, self.image.height - 1))


class ColorSwapWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Pixel Palette — Color Replacer")
        self.resize(1120, 760)
        self.setMinimumSize(850, 600)
        self.original: Image.Image | None = None
        self.result: Image.Image | None = None
        self.source_path: Path | None = None
        self.source_color = (0, 180, 70)
        self.target_color = (30, 120, 255)
        self.timer = QTimer(self, interval=80, singleShot=True)
        self.timer.timeout.connect(self.apply)
        self._build_ui()
        self._update_swatches()

    def _build_ui(self) -> None:
        root = QWidget()
        outer = QVBoxLayout(root)
        toolbar = QHBoxLayout()
        for text, callback in (("Open Image", self.open_image), ("Save Result", self.save_image), ("Reset", self.reset)):
            button = QPushButton(text); button.clicked.connect(callback); toolbar.addWidget(button)
        toolbar.addStretch()
        self.show_result = QCheckBox("Show result"); self.show_result.setChecked(True); self.show_result.toggled.connect(self.render)
        toolbar.addWidget(self.show_result); outer.addLayout(toolbar)
        body = QHBoxLayout(); outer.addLayout(body, 1)
        panel = QFrame(); panel.setFixedWidth(285); controls = QVBoxLayout(panel)
        self.source_button = self._section(controls, "1. Pick the source color", "Click a pixel in the image, or choose manually.", self.choose_source)
        self.target_button = self._section(controls, "2. Choose the target color", "Choose the color that should replace it.", self.choose_target)
        controls.addWidget(self._heading("3. Tune the selection"))
        self.threshold_label, self.threshold_slider = self._slider(controls, "Threshold", 0, 442, 60)
        self.feather_label, self.feather_slider = self._slider(controls, "Edge feather", 0, 100, 10)
        controls.addWidget(self._heading("Replacement mode"))
        self.shading_radio = QRadioButton("Preserve shading"); self.shading_radio.setChecked(True)
        self.solid_radio = QRadioButton("Solid color")
        for radio in (self.shading_radio, self.solid_radio): radio.toggled.connect(self.apply); controls.addWidget(radio)
        note = QLabel("Preserve shading converts the whole color family while retaining highlights and shadows.")
        note.setWordWrap(True); note.setStyleSheet("color:#666"); controls.addWidget(note); controls.addStretch()
        body.addWidget(panel)
        self.viewer = ImageView(self.pick_pixel); body.addWidget(self.viewer, 1)
        self.setCentralWidget(root); self.setStatusBar(QStatusBar())
        self.setStyleSheet("QMainWindow,QWidget{font:10pt 'Segoe UI'} QPushButton{padding:7px 12px} QSlider{min-height:24px}")

    @staticmethod
    def _heading(text: str) -> QLabel:
        label = QLabel(text); label.setStyleSheet("font-weight:600;font-size:11pt;margin-top:10px"); return label

    def _section(self, layout, heading, description, callback):
        layout.addWidget(self._heading(heading)); text = QLabel(description); text.setWordWrap(True); layout.addWidget(text)
        button = QPushButton(); button.clicked.connect(callback); layout.addWidget(button); return button

    def _slider(self, layout, name, minimum, maximum, value):
        label = QLabel(f"{name}: {value}"); slider = QSlider(Qt.Horizontal); slider.setRange(minimum, maximum); slider.setValue(value)
        slider.valueChanged.connect(lambda number, l=label, n=name: (l.setText(f"{n}: {number}"), self.timer.start()))
        layout.addWidget(label); layout.addWidget(slider); return label, slider

    def open_image(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(self, "Open image", "", "Images (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp);;All files (*)")
        if not filename: return
        try:
            with Image.open(filename) as opened:
                opened.load(); self.original = opened.copy(); self.original.info = opened.info.copy()
            self.source_path = Path(filename); self.show_result.setChecked(True); self.apply()
            self.statusBar().showMessage(f"Loaded {self.source_path.name} — {self.original.width} × {self.original.height}px")
        except Exception as exc: QMessageBox.critical(self, "Could not open image", str(exc))

    def _choose(self, current, title):
        chosen = QColorDialog.getColor(QColor(*current), self, title)
        return (chosen.red(), chosen.green(), chosen.blue()) if chosen.isValid() else None

    def choose_source(self) -> None:
        chosen = self._choose(self.source_color, "Choose source color")
        if chosen: self.source_color = chosen; self._update_swatches(); self.apply()

    def choose_target(self) -> None:
        chosen = self._choose(self.target_color, "Choose target color")
        if chosen: self.target_color = chosen; self._update_swatches(); self.apply()

    def pick_pixel(self, x: int, y: int) -> None:
        if self.original:
            self.source_color = self.original.convert("RGB").getpixel((x, y)); self._update_swatches(); self.apply()
            self.statusBar().showMessage(f"Picked pixel ({x}, {y}): {self._hex(self.source_color)}")

    def apply(self) -> None:
        if self.original is None: return
        mode = ReplaceMode.HUE_SHIFT if self.shading_radio.isChecked() else ReplaceMode.SOLID
        self.result = replace_color(self.original, self.source_color, self.target_color, self.threshold_slider.value(), mode, self.feather_slider.value())
        self.render()

    def render(self) -> None:
        self.viewer.set_image(self.result if self.show_result.isChecked() and self.result else self.original)

    def reset(self) -> None:
        if self.original: self.result = self.original.copy(); self.show_result.setChecked(False); self.render(); self.statusBar().showMessage("Reset preview to the original image.")

    def save_image(self) -> None:
        if self.result is None: QMessageBox.information(self, "Nothing to save", "Open and edit an image first."); return
        stem = f"{self.source_path.stem}_recolored.png" if self.source_path else "recolored.png"
        filename, _ = QFileDialog.getSaveFileName(self, "Save result", stem, "PNG (lossless) (*.png);;TIFF (lossless) (*.tiff);;JPEG (maximum quality) (*.jpg)")
        if not filename: return
        try:
            kwargs = {key: self.original.info[key] for key in ("icc_profile", "dpi") if key in self.original.info}
            suffix = Path(filename).suffix.lower(); output = self.result
            if suffix in {".jpg", ".jpeg"}: output = output.convert("RGB"); kwargs.update(quality=100, subsampling=0)
            elif suffix in {".tif", ".tiff"}: kwargs["compression"] = "tiff_lzw"
            output.save(filename, **kwargs); self.statusBar().showMessage(f"Saved {filename}")
        except Exception as exc: QMessageBox.critical(self, "Could not save image", str(exc))

    @staticmethod
    def _hex(color): return "#%02X%02X%02X" % color

    def _update_swatches(self) -> None:
        for button, label, color in ((self.source_button, "Source", self.source_color), (self.target_button, "Target", self.target_color)):
            fg = "black" if sum(color) > 430 else "white"
            button.setText(f"{label}  {self._hex(color)}"); button.setStyleSheet(f"background:{self._hex(color)};color:{fg};padding:9px")


def run() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    window = ColorSwapWindow(); window.show(); sys.exit(app.exec())
