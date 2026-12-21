import cv2
from pathlib import Path
from typing import Iterator

import numpy as np


class VideoProcessor:
    """Read and extract frames from video files."""

    def __init__(self, video_path: str):
        self.video_path = Path(video_path)
        self.capture = None

        if not self.video_path.is_file():
            raise FileNotFoundError(
                f"Video file not found: {self.video_path}"
            )

    def open(self) -> None:
        """Open the video file."""

        self.capture = cv2.VideoCapture(str(self.video_path))

        if not self.capture.isOpened():
            self.capture.release()
            self.capture = None
            raise RuntimeError("Unable to open video file.")

    @property
    def fps(self) -> float:
        if self.capture is None:
            return 0.0

        return self.capture.get(cv2.CAP_PROP_FPS)

    @property
    def frame_count(self) -> int:
        if self.capture is None:
            return 0

        return int(self.capture.get(cv2.CAP_PROP_FRAME_COUNT))

    @property
    def duration(self) -> float:
        if self.fps <= 0:
            return 0.0

        return self.frame_count / self.fps

    def frames(self) -> Iterator[np.ndarray]:
        """Yield video frames one at a time."""

        if self.capture is None:
            raise RuntimeError("Open the video before extracting frames.")

        while True:
            success, frame = self.capture.read()

            if not success:
                break

            yield frame

    def rewind(self) -> None:
        """Return playback to the beginning."""

        if self.capture is not None:
            self.capture.set(cv2.CAP_PROP_POS_FRAMES, 0)

    def close(self) -> None:
        """Release video resources."""

        if self.capture is not None:
            self.capture.release()
            self.capture = None

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
