import cv2
import numpy as np


class DotMatrixRenderer:
    """Hybrid dot renderer with brightness and size modulation."""

    def __init__(
        self,
        width: int = 160,
        color: tuple[int, int, int] = (255, 255, 255),
        dot_spacing: int = 4,
        dot_size: int = 2,
        brightness_threshold: int = 5,
    ):
        self.width = width
        self.color = color
        self.dot_spacing = dot_spacing
        self.dot_size = dot_size
        self.brightness_threshold = brightness_threshold

    def render_frame(self, frame: np.ndarray) -> np.ndarray:
        if frame is None or frame.size == 0:
            raise ValueError("Invalid or empty image frame.")

        if self.width <= 0:
            raise ValueError("Width must be positive.")

        if self.dot_spacing < 2:
            raise ValueError("Dot spacing must be at least 2.")

        if self.dot_size < 1:
            raise ValueError("Dot size must be positive.")

        if not 0 <= self.brightness_threshold <= 100:
            raise ValueError("Brightness threshold must be between 0 and 100.")

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        original_height, original_width = gray.shape
        rows = max(1, round(self.width * original_height / original_width))

        brightness = cv2.resize(
            gray,
            (self.width, rows),
            interpolation=cv2.INTER_AREA,
        ).astype(np.float32) / 255.0

        threshold = self.brightness_threshold / 100.0
        visible = brightness > threshold

        # Remap brightness above the threshold to the full intensity range.
        normalized = np.clip(
            (brightness - threshold) / max(1e-6, 1.0 - threshold),
            0.0,
            1.0,
        )

        spacing = self.dot_spacing
        max_radius = max(1, min(self.dot_size, spacing // 2))

        radii = np.rint(normalized * max_radius).astype(np.int16)
        radii[visible & (radii == 0)] = 1
        radii[~visible] = 0

        radius_map = np.repeat(
            np.repeat(radii, spacing, axis=0),
            spacing,
            axis=1,
        )

        # Gently compress highlight contrast without changing dot sizes.
        # Preserve facial midtones while gently compressing bright highlights.
        highlight_start = 0.65
        highlight_strength = 0.65

        intensity = normalized.copy()
        highlights = normalized > highlight_start

        excess = (
            (normalized[highlights] - highlight_start)
            / (1.0 - highlight_start)
        )

        intensity[highlights] = highlight_start + (
            (1.0 - highlight_start)
            * (1.0 - np.exp(-highlight_strength * excess))
        )

        intensity_map = np.repeat(
            np.repeat(intensity, spacing, axis=0),
            spacing,
            axis=1,
        )

        offsets = np.arange(spacing) - spacing // 2
        dy, dx = np.meshgrid(offsets, offsets, indexing="ij")
        distance_squared = dx**2 + dy**2
        distance_map = np.tile(distance_squared, (rows, self.width))

        mask = (
            (radius_map > 0)
            & (distance_map <= radius_map**2)
        )

        output = np.zeros(
            (rows * spacing, self.width * spacing, 3),
            dtype=np.uint8,
        )

        color = np.asarray(self.color, dtype=np.float32)
        pixel_values = intensity_map[..., None] * color

        output[mask] = np.clip(
            pixel_values[mask],
            0,
            255,
        ).astype(np.uint8)

        return output
