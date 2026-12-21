import cv2
import numpy as np


class ASCIIRenderer:
    """Convert image frames into ASCII character representations."""

    DEFAULT_RAMP = " .'`^,:;Il!i~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"

    def __init__(self, width: int = 100, charset: str = DEFAULT_RAMP):
        if width <= 0:
            raise ValueError("Width must be positive.")

        if not charset:
            raise ValueError("Character set cannot be empty.")

        self.width = width
        self.charset = charset

    def render_frame(self, frame: np.ndarray) -> str:
        """Convert an OpenCV image frame into ASCII art."""

        if frame is None or frame.size == 0:
            raise ValueError("Invalid or empty image frame.")

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        original_height, original_width = gray.shape

        aspect_ratio = original_height / original_width
        new_height = max(1, int(self.width * aspect_ratio * 0.5))

        resized = cv2.resize(
            gray,
            (self.width, new_height),
            interpolation=cv2.INTER_AREA
        )

        ramp_indices = (
            resized.astype(np.float32)
            * (len(self.charset) - 1)
            / 255
        ).astype(np.uint8)

        rows = []

        for row in ramp_indices:
            rows.append("".join(self.charset[index] for index in row))

        return "\n".join(rows)
