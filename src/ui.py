import cv2
import numpy as np
import random

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QImage, QPixmap, QShortcut, QKeySequence
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QPlainTextEdit, QFileDialog,
    QSlider, QComboBox
)

from src.ascii_renderer import ASCIIRenderer
from src.video_processor import VideoProcessor
from src.dot_renderer import DotMatrixRenderer


class CyperVisionWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("CyperVision")
        self.resize(1100, 750)

        self.video = None
        self.frame_iterator = None
        self.current_frame = None
        self.is_playing = False
        self.needs_materialisation = True
        self.current_frame_index = 0
        self.cinema_mode = False
        self.is_materialising = False
        self.materialise_step = 0
        self.materialise_steps = 36
        self.materialise_orders = {}

        self.materialise_timer = QTimer(self)
        self.materialise_timer.timeout.connect(self.advance_materialisation)

        self.renderer = ASCIIRenderer(width=160)
        self.dot_renderer = DotMatrixRenderer(width=240)
        self.current_frame = None

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.next_frame)

        self.setup_ui()

        self.shortcuts = []
        bindings = [
            ("Space", self.toggle_play),
            ("K", self.restart_video),
            ("L", self.stop_and_rewind),
            ("Left", lambda: self.seek_video(-5)),
            ("Right", lambda: self.seek_video(5)),
            ("F11", self.toggle_cinema_mode),
            ("Escape", self.exit_cinema_mode),
        ]

        for key, callback in bindings:
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
            shortcut.activated.connect(callback)
            self.shortcuts.append(shortcut)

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
        self.display.setFont(QFont("DejaVu Sans Mono", 5))

        self.display.setStyleSheet("""
            QPlainTextEdit {
                background-color: #000000;
                color: #FFFFFF;
                border: 1px solid #333333;
                padding: 12px;
            }
        """)

        layout.addWidget(self.display, 1)

        self.dot_display = QLabel()
        self.dot_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.dot_display.setStyleSheet("background-color: black;")
        self.dot_display.hide()
        layout.addWidget(self.dot_display, 1)

        controls = QHBoxLayout()

        self.mode_box = QComboBox()
        self.mode_box.addItems(["ASCII", "Dot Matrix"])
        self.mode_box.currentTextChanged.connect(self.change_mode)
        controls.addWidget(self.mode_box)

        self.open_button = QPushButton("Open Video")
        self.open_button.clicked.connect(
            lambda: print("DEBUG: Open Video button clicked", flush=True)
        )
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
        self.density_slider.setRange(60, 240)
        self.density_slider.setValue(160)
        self.density_slider.valueChanged.connect(self.change_density)

        density_layout.addWidget(self.density_slider)
        layout.addLayout(density_layout)

        # Hybrid Dot Matrix customisation controls
        self.dot_controls = QWidget()
        dot_layout = QVBoxLayout(self.dot_controls)

        self.spacing_label = QLabel("Dot Spacing: 4")
        dot_layout.addWidget(self.spacing_label)
        self.spacing_slider = QSlider(Qt.Orientation.Horizontal)
        self.spacing_slider.setRange(2, 10)
        self.spacing_slider.setValue(4)
        self.spacing_slider.valueChanged.connect(self.change_dot_spacing)
        dot_layout.addWidget(self.spacing_slider)

        self.dot_size_label = QLabel("Dot Size: 1")
        dot_layout.addWidget(self.dot_size_label)
        self.dot_size_slider = QSlider(Qt.Orientation.Horizontal)
        self.dot_size_slider.setRange(1, 5)
        self.dot_size_slider.setValue(1)
        self.dot_size_slider.valueChanged.connect(self.change_dot_size)
        dot_layout.addWidget(self.dot_size_slider)

        self.threshold_label = QLabel("Brightness Threshold: 5%")
        dot_layout.addWidget(self.threshold_label)
        self.threshold_slider = QSlider(Qt.Orientation.Horizontal)
        self.threshold_slider.setRange(0, 50)
        self.threshold_slider.setValue(5)
        self.threshold_slider.valueChanged.connect(self.change_threshold)
        dot_layout.addWidget(self.threshold_slider)

        layout.addWidget(self.dot_controls)
        self.dot_controls.hide()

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
                border-radius: 0px;
            }

            QPushButton:hover {
                background-color: #353535;
                border: 1px solid #444444;
            }

            QPushButton:pressed {
                background-color: #222222;
                border: 1px solid #444444;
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

            first_frame = next(self.frame_iterator, None)
            if first_frame is None:
                raise RuntimeError("The selected video contains no frames.")

            self.current_frame = first_frame.copy()
            self.current_frame_index = 0
            self.needs_materialisation = True
            self.is_playing = False

            fps = self.video.fps
            interval = max(1, round(1000 / fps)) if fps > 0 else 33
            self.timer.setInterval(interval)

            self.status.setText(
                f"{path.split('/')[-1]} | "
                f"{self.video.frame_count} frames | {fps:.2f} FPS"
            )

            self.play_button.setEnabled(True)
            self.restart_button.setEnabled(True)

            self.display.clear()
            self.dot_display.clear()
            self.status.setText("Video loaded. Press Space to start.")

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
            self.current_frame_index += 1
            self.render_current_frame()
        except Exception as error:
            self.stop_video()
            self.status.setText(f"Rendering error: {error}")

    def render_current_frame(self):
        if self.current_frame is None:
            return

        if self.is_materialising:
            self.render_particle_frame()
            return

        if self.mode_box.currentText() == "ASCII":
            self.dot_display.hide()
            self.display.show()
            ascii_frame = self.renderer.render_frame(self.current_frame)
            self.display.setPlainText(ascii_frame)
        else:
            self.display.hide()
            self.dot_display.show()
            image = self.dot_renderer.render_frame(self.current_frame)
            self.show_image(image)

    def show_image(self, image):
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        height, width, channels = image.shape

        qimage = QImage(
            image.data, width, height, channels * width,
            QImage.Format.Format_RGB888
        ).copy()

        pixmap = QPixmap.fromImage(qimage)
        self.dot_display.setPixmap(
            pixmap.scaled(
                self.dot_display.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
        )

    def make_ascii_image(self):
        text = self.renderer.render_frame(self.current_frame)
        lines = text.splitlines()

        font = cv2.FONT_HERSHEY_PLAIN
        scale = 0.65
        thickness = 1
        char_width = 8
        char_height = 10

        width = max(1, max((len(line) for line in lines), default=1) * char_width)
        height = max(1, len(lines) * char_height)

        image = np.zeros((height, width, 3), dtype=np.uint8)

        selected = self.display.palette().text().color().name()
        rgb = tuple(int(selected[i:i + 2], 16) for i in (1, 3, 5))
        color = (rgb[2], rgb[1], rgb[0])

        for row, line in enumerate(lines):
            cv2.putText(
                image, line, (0, (row + 1) * char_height - 2),
                font, scale, color, thickness, cv2.LINE_AA
            )

        return image

    def start_materialisation(self):
        self.timer.stop()
        self.materialise_timer.stop()

        self.is_materialising = True
        self.materialise_step = 0
        self.materialise_steps = 100
        self.materialise_hold = 0

        if self.mode_box.currentText() == "ASCII":
            target = self.make_ascii_image()
        else:
            target = self.dot_renderer.render_frame(
                self.current_frame
            ).copy()

        self.particle_target = target
        height, width = target.shape[:2]
        tile = 12
        self.particle_tiles = []
        rng = random.Random(42)

        vectors = [
            (-1, 0), (1, 0), (0, -1), (0, 1),
            (-0.707, -0.707), (0.707, -0.707),
            (-0.707, 0.707), (0.707, 0.707)
        ]

        distance = max(width, height) * 0.85

        for y in range(0, height, tile):
            for x in range(0, width, tile):
                patch = target[
                    y:min(y + tile, height),
                    x:min(x + tile, width)
                ].copy()

                if not np.any(patch):
                    continue

                dx, dy = vectors[rng.randrange(len(vectors))]
                self.particle_tiles.append((
                    x, y, patch,
                    int(x + dx * distance),
                    int(y + dy * distance)
                ))

        self.is_playing = False
        self.play_button.setEnabled(False)
        self.play_button.setText("Materialising...")
        self.status.setText("Particles converging...")

        if self.mode_box.currentText() == "ASCII":
            self.dot_display.hide()
            self.display.show()
        else:
            self.display.hide()
            self.dot_display.show()

        self.render_particle_frame()
        self.materialise_timer.start(25)

    def render_particle_frame(self):
        if self.particle_target is None:
            return

        target = self.particle_target
        height, width = target.shape[:2]
        canvas = np.zeros_like(target)

        progress = min(1.0, self.materialise_step / self.materialise_steps)
        eased = 1 - (1 - progress) ** 3

        for x, y, patch, start_x, start_y in self.particle_tiles:
            current_x = round(start_x + (x - start_x) * eased)
            current_y = round(start_y + (y - start_y) * eased)

            patch_height, patch_width = patch.shape[:2]

            src_x1 = max(0, -current_x)
            src_y1 = max(0, -current_y)
            src_x2 = min(patch_width, width - current_x)
            src_y2 = min(patch_height, height - current_y)

            if src_x1 >= src_x2 or src_y1 >= src_y2:
                continue

            dst_x1 = current_x + src_x1
            dst_y1 = current_y + src_y1
            dst_x2 = current_x + src_x2
            dst_y2 = current_y + src_y2

            canvas[dst_y1:dst_y2, dst_x1:dst_x2] = patch[
                src_y1:src_y2, src_x1:src_x2
            ]

        self.display.hide()
        self.dot_display.show()
        self.show_image(canvas)

    def advance_materialisation(self):
        if self.materialise_step < self.materialise_steps:
            self.materialise_step += 1
            self.render_particle_frame()
            return

        # Hold the completed frame for approximately one second.
        if self.materialise_hold < 1:
            self.materialise_hold += 1
            return

        self.materialise_timer.stop()
        self.is_materialising = False
        self.particle_tiles = []
        self.particle_target = None

        self.render_current_frame()

        self.needs_materialisation = False
        self.is_playing = True
        self.play_button.setEnabled(True)
        self.play_button.setText("Pause")
        self.status.setText("Playback started.")
        self.timer.start()


    def change_mode(self, mode):
        self.dot_controls.setVisible(mode == "Dot Matrix")
        self.render_current_frame()

    def change_dot_spacing(self, value):
        self.dot_renderer.dot_spacing = value
        self.spacing_label.setText(f"Dot Spacing: {value}")
        self.render_current_frame()

    def change_dot_size(self, value):
        self.dot_renderer.dot_size = value
        self.dot_size_label.setText(f"Dot Size: {value}")
        self.render_current_frame()

    def change_threshold(self, value):
        self.dot_renderer.brightness_threshold = value
        self.threshold_label.setText(f"Brightness Threshold: {value}%")
        self.render_current_frame()

    def toggle_play(self):
        if self.is_materialising or self.frame_iterator is None:
            return

        if self.is_playing:
            self.timer.stop()
            self.is_playing = False
            self.play_button.setText("Play")
            self.status.setText("Paused.")
        elif self.needs_materialisation:
            self.restart_video()
        else:
            self.timer.start()
            self.is_playing = True
            self.play_button.setText("Pause")
            self.status.setText("Playback resumed.")

    def restart_video(self):
        if self.video is None:
            return

        self.timer.stop()
        self.materialise_timer.stop()
        self.is_playing = False
        self.needs_materialisation = True
        self.current_frame_index = 0
        self.video.rewind()
        self.frame_iterator = self.video.frames()

        first_frame = next(self.frame_iterator, None)
        if first_frame is None:
            self.status.setText("Unable to read the first frame.")
            return

        self.current_frame = first_frame.copy()
        self.start_materialisation()

    def change_color(self, color):
        colors = {
            "White": "#FFFFFF",
            "Green": "#00FF66",
            "Cyan": "#00CCFF",
            "Gold": "#FFD700",
            "Pink": "#FF66AA"
        }

        selected = colors.get(color, "#FFFFFF")

        rgb = tuple(
            int(selected[i:i + 2], 16)
            for i in (1, 3, 5)
        )
        self.dot_renderer.color = (rgb[2], rgb[1], rgb[0])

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
        self.render_current_frame()

    def stop_video(self):
        self.timer.stop()
        self.materialise_timer.stop()
        self.is_materialising = False
        self.is_playing = False
        self.play_button.setEnabled(False)
        self.play_button.setText("Play")

        if self.video is not None:
            self.video.close()
            self.video = None

        self.frame_iterator = None
        self.current_frame = None

    def exit_cinema_mode(self):
        if self.cinema_mode:
            self.toggle_cinema_mode()

    def toggle_cinema_mode(self):
        self.cinema_mode = not self.cinema_mode

        widgets = [
            self.title_label,
            self.mode_box,
            self.dot_controls,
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

    def seek_video(self, seconds):
        if self.video is None or self.is_materialising:
            return

        fps = self.video.fps
        if fps <= 0:
            return

        target = self.current_frame_index + round(seconds * fps)
        target = max(0, min(self.video.frame_count - 1, target))
        was_playing = self.is_playing

        self.timer.stop()
        self.video.capture.set(cv2.CAP_PROP_POS_FRAMES, target)
        self.frame_iterator = self.video.frames()
        frame = next(self.frame_iterator, None)

        if frame is None:
            return

        self.current_frame_index = target
        self.current_frame = frame.copy()
        self.needs_materialisation = False
        self.render_current_frame()

        self.is_playing = was_playing
        if was_playing:
            self.timer.start()
            self.play_button.setText("Pause")
            self.status.setText("Playing.")
        else:
            self.play_button.setText("Play")
            self.status.setText("Paused.")

    def stop_and_rewind(self):
        if self.video is None:
            return

        self.timer.stop()
        self.materialise_timer.stop()
        self.is_materialising = False
        self.is_playing = False
        self.needs_materialisation = True
        self.current_frame_index = 0

        self.video.rewind()
        self.frame_iterator = self.video.frames()
        first_frame = next(self.frame_iterator, None)

        if first_frame is not None:
            self.current_frame = first_frame.copy()

        self.particle_tiles = []
        self.particle_target = None
        self.materialise_step = 0
        self.materialise_hold = 0

        self.current_frame = None
        self.display.clear()
        self.dot_display.clear()
        self.play_button.setEnabled(True)
        self.play_button.setText("Play")
        self.status.setText("Stopped. Press Space to start.")

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Space:
            self.toggle_play()
            return

        if event.key() == Qt.Key.Key_Left:
            self.seek_video(-5)
            return

        if event.key() == Qt.Key.Key_Right:
            self.seek_video(5)
            return

        if event.key() == Qt.Key.Key_K:
            self.restart_video()
            return

        if event.key() == Qt.Key.Key_L:
            self.stop_and_rewind()
            return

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
