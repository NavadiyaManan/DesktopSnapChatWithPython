import sys
from datetime import datetime

import cv2
import numpy as np
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import (
    QApplication,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class SnapchatApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Snapchat Desktop Studio")
        self.setGeometry(120, 80, 1100, 720)

        self.cap = cv2.VideoCapture(0)
        self.current_filter = None

        self.effect_mirror = False
        self.effect_bars = False
        self.effect_light_leak = False
        self.effect_timestamp = True
        self.light_phase = 0.0

        self.title_label = QLabel("Snapchat Desktop Studio")
        self.title_label.setObjectName("title")

        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("status")

        self.image_label = QLabel(self)
        self.image_label.setObjectName("preview")
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setMinimumHeight(460)

        self.capture_button = QPushButton("Capture")
        self.capture_button.setObjectName("captureButton")
        self.capture_button.clicked.connect(self.capture_image)

        self.filter_buttons = []
        filters = [
            "None",
            "Blur",
            "Gray",
            "Sepia",
            "Invert",
            "Edge",
            "Cartoon",
            "Oil",
            "Sketch",
            "Vintage",
            "Glow",
            "Pixelate",
            "Sharpen",
            "Emboss",
            "Thermal",
        ]

        filter_layout = QGridLayout()
        filter_layout.setSpacing(8)

        for idx, filter_name in enumerate(filters):
            btn = QPushButton(filter_name)
            btn.clicked.connect(lambda checked, f=filter_name: self.set_filter(f))
            self.filter_buttons.append(btn)
            row, col = divmod(idx, 5)
            filter_layout.addWidget(btn, row, col)

        self.mirror_button = QPushButton("Mirror")
        self.bars_button = QPushButton("Cinematic Bars")
        self.leak_button = QPushButton("Light Leak")
        self.timestamp_button = QPushButton("Timestamp")

        self.mirror_button.setCheckable(True)
        self.bars_button.setCheckable(True)
        self.leak_button.setCheckable(True)
        self.timestamp_button.setCheckable(True)
        self.timestamp_button.setChecked(True)

        self.mirror_button.toggled.connect(self.toggle_mirror)
        self.bars_button.toggled.connect(self.toggle_bars)
        self.leak_button.toggled.connect(self.toggle_light_leak)
        self.timestamp_button.toggled.connect(self.toggle_timestamp)

        effects_layout = QGridLayout()
        effects_layout.setSpacing(8)
        effects_layout.addWidget(self.mirror_button, 0, 0)
        effects_layout.addWidget(self.bars_button, 0, 1)
        effects_layout.addWidget(self.leak_button, 0, 2)
        effects_layout.addWidget(self.timestamp_button, 0, 3)

        controls_layout = QVBoxLayout()
        controls_layout.setSpacing(14)

        filter_card = self._build_card("Filters", filter_layout)
        effects_card = self._build_card("FX Studio", effects_layout)

        actions_row = QHBoxLayout()
        actions_row.setSpacing(10)
        actions_row.addWidget(self.capture_button)

        controls_layout.addWidget(filter_card)
        controls_layout.addWidget(effects_card)
        controls_layout.addLayout(actions_row)

        main_layout = QVBoxLayout()
        main_layout.setSpacing(12)
        main_layout.addWidget(self.title_label)
        main_layout.addWidget(self.image_label, stretch=1)
        main_layout.addLayout(controls_layout)
        main_layout.addWidget(self.status_label)

        self.setLayout(main_layout)
        self._apply_styles()

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)

        if not self.cap.isOpened():
            self.status_label.setText("Camera not found. Check webcam permissions/device.")
            self.capture_button.setEnabled(False)
        else:
            self.timer.start(30)

    def _build_card(self, title_text, inner_layout):
        card = QWidget()
        card.setObjectName("card")

        card_title = QLabel(title_text)
        card_title.setObjectName("cardTitle")

        card_layout = QVBoxLayout()
        card_layout.setSpacing(8)
        card_layout.addWidget(card_title)
        card_layout.addLayout(inner_layout)
        card.setLayout(card_layout)
        return card

    def _apply_styles(self):
        self.setStyleSheet(
            """
            QWidget {
                background-color: #f4f7fb;
                color: #1f2937;
                font-family: 'Segoe UI', sans-serif;
                font-size: 13px;
            }
            QLabel#title {
                font-size: 30px;
                font-weight: 700;
                color: #0f172a;
                padding: 6px 2px;
            }
            QLabel#status {
                color: #334155;
                background: #e2e8f0;
                border-radius: 8px;
                padding: 8px 10px;
            }
            QLabel#preview {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #dbeafe, stop:1 #fde68a);
                border: 2px solid #bfdbfe;
                border-radius: 16px;
            }
            QWidget#card {
                background: #ffffff;
                border: 1px solid #dbe4f0;
                border-radius: 12px;
                padding: 10px;
            }
            QLabel#cardTitle {
                font-size: 16px;
                font-weight: 600;
                color: #0f172a;
            }
            QPushButton {
                background-color: #e2e8f0;
                border: none;
                border-radius: 10px;
                padding: 8px 10px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #cbd5e1;
            }
            QPushButton:checked {
                background-color: #93c5fd;
                color: #0c4a6e;
            }
            QPushButton#captureButton {
                background-color: #2563eb;
                color: white;
                min-height: 34px;
            }
            QPushButton#captureButton:hover {
                background-color: #1d4ed8;
            }
            """
        )

    def update_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            self.status_label.setText("Unable to read camera frame.")
            return

        frame = self.apply_filter(frame)
        frame = self.apply_effects(frame)
        self.display_image(frame)

    def apply_filter(self, frame):
        if self.current_filter == "Blur":
            frame = cv2.GaussianBlur(frame, (15, 15), 0)
        elif self.current_filter == "Gray":
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
        elif self.current_filter == "Sepia":
            kernel = np.array(
                [[0.272, 0.534, 0.131], [0.349, 0.686, 0.168], [0.393, 0.769, 0.189]]
            )
            frame = cv2.transform(frame, kernel)
        elif self.current_filter == "Invert":
            frame = cv2.bitwise_not(frame)
        elif self.current_filter == "Edge":
            frame = cv2.Canny(frame, 100, 200)
            frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
        elif self.current_filter == "Cartoon":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.medianBlur(gray, 5)
            edges = cv2.adaptiveThreshold(
                gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 9, 9
            )
            color = cv2.bilateralFilter(frame, 9, 300, 300)
            frame = cv2.bitwise_and(color, color, mask=edges)
        elif self.current_filter == "Oil":
            if hasattr(cv2, "xphoto") and hasattr(cv2.xphoto, "oilPainting"):
                frame = cv2.xphoto.oilPainting(frame, 7, 1)
            else:
                frame = cv2.bilateralFilter(frame, 9, 75, 75)
        elif self.current_filter == "Sketch":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            inv = cv2.bitwise_not(gray)
            blur = cv2.GaussianBlur(inv, (21, 21), 0)
            inv_blur = cv2.bitwise_not(blur)
            frame = cv2.divide(gray, inv_blur, scale=256.0)
            frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
        elif self.current_filter == "Vintage":
            frame = cv2.convertScaleAbs(frame, alpha=0.8, beta=20)
        elif self.current_filter == "Glow":
            glow = cv2.GaussianBlur(frame, (0, 0), 3)
            frame = cv2.addWeighted(frame, 1.2, glow, 0.6, 0)
        elif self.current_filter == "Pixelate":
            height, width = frame.shape[:2]
            temp = cv2.resize(
                frame,
                (max(1, width // 10), max(1, height // 10)),
                interpolation=cv2.INTER_LINEAR,
            )
            frame = cv2.resize(temp, (width, height), interpolation=cv2.INTER_NEAREST)
        elif self.current_filter == "Sharpen":
            kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
            frame = cv2.filter2D(frame, -1, kernel)
        elif self.current_filter == "Emboss":
            kernel = np.array([[-2, -1, 0], [-1, 1, 1], [0, 1, 2]])
            frame = cv2.filter2D(frame, -1, kernel)
        elif self.current_filter == "Thermal":
            frame = cv2.applyColorMap(frame, cv2.COLORMAP_JET)

        return np.clip(frame, 0, 255).astype(np.uint8)

    def apply_effects(self, frame):
        if self.effect_mirror:
            frame = cv2.flip(frame, 1)

        if self.effect_light_leak:
            frame = self._apply_light_leak(frame)

        if self.effect_bars:
            frame = self._apply_cinematic_bars(frame)

        if self.effect_timestamp:
            timestamp = datetime.now().strftime("%d %b %Y  %H:%M:%S")
            cv2.putText(
                frame,
                timestamp,
                (20, frame.shape[0] - 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )

        return frame

    def _apply_light_leak(self, frame):
        height, width = frame.shape[:2]
        overlay = np.zeros_like(frame, dtype=np.uint8)

        cx = int(width * (0.1 + 0.8 * ((np.sin(self.light_phase) + 1) / 2)))
        cy = int(height * 0.3)
        radius = max(80, int(min(width, height) * 0.35))

        cv2.circle(overlay, (cx, cy), radius, (40, 120, 255), -1)
        overlay = cv2.GaussianBlur(overlay, (0, 0), sigmaX=65, sigmaY=65)

        self.light_phase += 0.08
        return cv2.addWeighted(frame, 1.0, overlay, 0.25, 0)

    def _apply_cinematic_bars(self, frame):
        h, w = frame.shape[:2]
        bar_h = max(20, h // 10)
        frame[0:bar_h, 0:w] = 0
        frame[h - bar_h : h, 0:w] = 0
        return frame

    def set_filter(self, filter_name):
        self.current_filter = filter_name if filter_name != "None" else None
        self.status_label.setText(f"Filter: {filter_name}")

    def toggle_mirror(self, checked):
        self.effect_mirror = checked
        self.status_label.setText(f"Mirror: {'ON' if checked else 'OFF'}")

    def toggle_bars(self, checked):
        self.effect_bars = checked
        self.status_label.setText(f"Cinematic Bars: {'ON' if checked else 'OFF'}")

    def toggle_light_leak(self, checked):
        self.effect_light_leak = checked
        self.status_label.setText(f"Light Leak: {'ON' if checked else 'OFF'}")

    def toggle_timestamp(self, checked):
        self.effect_timestamp = checked
        self.status_label.setText(f"Timestamp: {'ON' if checked else 'OFF'}")

    def capture_image(self):
        if not self.cap.isOpened():
            self.status_label.setText("Camera unavailable. Cannot capture image.")
            return

        ret, frame = self.cap.read()
        if ret:
            frame = self.apply_filter(frame)
            frame = self.apply_effects(frame)
            filename = f"capture_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            cv2.imwrite(filename, frame)
            self.status_label.setText(f"Saved: {filename}")

    def display_image(self, frame):
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        self.image_label.setPixmap(
            pixmap.scaled(self.image_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

    def closeEvent(self, event):
        if self.cap.isOpened():
            self.cap.release()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SnapchatApp()
    window.show()
    sys.exit(app.exec_())
