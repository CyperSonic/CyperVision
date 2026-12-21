import cv2

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QPlainTextEdit, QFileDialog,
    QSlider, QComboBox
)

from src.ascii_renderer import ASCIIRenderer
from src.video_processor import VideoProcessor


class CyperVisionWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("CyperVision")
        self.resize(1100, 750)

        self.video = None
        self.frame_iterator = None
        self.current_frame = None
        self.is_playing = False
        self.cinema_mode = False

        self.renderer = ASCIIRenderer(width=80)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.next_frame)

        self.setup_ui()

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setSpacing(12)

        self.title_label = QLabel("CYPERVISION")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setStyleSheet(
            "font-size: 25px; font-weight: bold; color: white;"
        )
        layout.addWidget(self.title_label)

        self.display = QPlainTextEdit()
        self.display.setReadOnly(True)
        self.display.setLineWrapMode(
            QPlainTextEdit.LineWrapMode.NoWrap
        )
        self.display.setFont(QFont("DejaVu Sans Mono", 7))

        self.display.setStyleSheet("""
            QPlainTextEdit {
                background-color: #000000;
                color: #FFFFFF;
                border: 1px solid #333333;
                padding: 12px;
            }
        """)

        layout.addWidget(self.display, 1)

        controls = QHBoxLayout()

        self.open_button = QPushButton("Open Video")
        self.open_button.clicked.connect(self.open_video)
        controls.addWidget(self.open_button)

        self.play_button = QPushButton("Play")
        self.play_button.clicked.connect(self.toggle_play)
        self.play_button.setEnabled(False)
        controls.addWidget(self.play_button)

        self.restart_button = QPushButton("Restart")
        self.restart_button.clicked.connect(self.restart_video)
        self.restart_button.setEnabled(False)
        controls.addWidget(self.restart_button)

        self.color_box = QComboBox()
        self.color_box.addItems([
            "White", "Green", "Cyan", "Gold", "Pink"
        ])
        self.color_box.currentTextChanged.connect(self.change_color)
        controls.addWidget(self.color_box)

        layout.addLayout(controls)

        density_layout = QHBoxLayout()
        self.density_label = QLabel("Character Density:")
        density_layout.addWidget(self.density_label)

        self.density_slider = QSlider(Qt.Orientation.Horizontal)
        self.density_slider.setRange(40, 140)
        self.density_slider.setValue(80)
        self.density_slider.valueChanged.connect(self.change_density)

        density_layout.addWidget(self.density_slider)
        layout.addLayout(density_layout)

        self.status = QLabel("Open a video to begin.")
        self.status.setStyleSheet("color: #AAAAAA;")
        layout.addWidget(self.status)

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #111111;
                color: white;
            }
            QPushButton, QComboBox {
                background-color: #292929;
                color: white;
                padding: 8px;
                border: 1px solid #444444;
            }
            QPushButton:hover {
                background-color: #404040;
            }
        """)

    def open_video(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Video",
            "",
            "Video Files (*.mp4 *.avi *.mkv *.mov)"
        )

        if not path:
            return

        self.stop_video()

        try:
            self.video = VideoProcessor(path)
            self.video.open()
            self.frame_iterator = self.video.frames()

            fps = self.video.fps
            interval = max(1, round(1000 / fps)) if fps > 0 else 33
            self.timer.setInterval(interval)

            self.status.setText(
                f"{path.split('/')[-1]} | "
                f"{self.video.frame_count} frames | {fps:.2f} FPS"
            )

            self.play_button.setEnabled(True)
            self.restart_button.setEnabled(True)

            self.next_frame()
            self.play_button.setText("Play")

        except Exception as error:
            self.status.setText(f"Error: {error}")
            self.stop_video()

    def next_frame(self):
        if self.frame_iterator is None:
            return

        try:
            frame = next(self.frame_iterator)
        except StopIteration:
            self.timer.stop()
            self.is_playing = False
            self.play_button.setText("Play")
            self.status.setText("Video finished.")
            return

        try:
            self.current_frame = frame.copy()
            ascii_frame = self.renderer.render_frame(self.current_frame)
            self.display.setPlainText(ascii_frame)
        except Exception as error:
            self.stop_video()
            self.status.setText(f"Rendering error: {error}")

    def toggle_play(self):
        if self.frame_iterator is None:
            return

        if self.is_playing:
            self.timer.stop()
            self.is_playing = False
            self.play_button.setText("Play")
        else:
            self.timer.start()
            self.is_playing = True
            self.play_button.setText("Pause")

    def restart_video(self):
        if self.video is None:
            return

        self.timer.stop()
        self.video.rewind()
        self.frame_iterator = self.video.frames()

        self.is_playing = False
        self.play_button.setText("Play")
        self.next_frame()

    def change_color(self, color):
        colors = {
            "White": "#FFFFFF",
            "Green": "#00FF66",
            "Cyan": "#00CCFF",
            "Gold": "#FFD700",
            "Pink": "#FF66AA"
        }

        selected = colors.get(color, "#FFFFFF")

        self.display.setStyleSheet(f"""
            QPlainTextEdit {{
                background-color: #000000;
                color: {selected};
                border: 1px solid #333333;
                padding: 12px;
            }}
        """)

    def change_density(self, value):
        self.renderer.width = value

        if self.current_frame is not None:
            ascii_frame = self.renderer.render_frame(self.current_frame)
            self.display.setPlainText(ascii_frame)

    def stop_video(self):
        self.timer.stop()
        self.is_playing = False

        if self.video is not None:
            self.video.close()
            self.video = None

        self.frame_iterator = None
        self.current_frame = None

    def toggle_cinema_mode(self):
        self.cinema_mode = not self.cinema_mode

        widgets = [
            self.title_label,
            self.open_button,
            self.play_button,
            self.restart_button,
            self.color_box,
            self.density_label,
            self.density_slider,
            self.status,
        ]

        for widget in widgets:
            widget.setVisible(not self.cinema_mode)

        if self.cinema_mode:
            self.showFullScreen()
        else:
            self.showNormal()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_F11:
            self.toggle_cinema_mode()
            return

        if event.key() == Qt.Key.Key_Escape and self.cinema_mode:
            self.toggle_cinema_mode()
            return

        super().keyPressEvent(event)

    def closeEvent(self, event):
        self.stop_video()
        event.accept()
