"""Finds egg centres in a frame and learns the egg size by itself."""
from collections import deque

import cv2
import numpy as np

WORK_SIZE = 480  # longest side of the frame used for analysis, in pixels
MIN_CONTRAST = 45  # lightness step (0-255) between eggs and belt; less means the belt is empty


class EggDetector:
    def __init__(self, sensitivity=0.6):
        # Share of the typical egg size a bright spot must reach to count as an egg.
        self.sensitivity = sensitivity
        self._sizes = deque(maxlen=400)

    @property
    def egg_radius(self):
        """Typical half-width of an egg in working pixels, or None before anything was seen."""
        return float(np.median(self._sizes)) if self._sizes else None

    def detect(self, frame):
        """Return (centres in working pixels, thickness map used to find them)."""
        thickness = self._thickness(shrink(frame))
        smallest = max(3.0, 0.015 * max(thickness.shape))

        rough = self._summits(thickness, smallest, spacing=2 * smallest)
        self._sizes.extend(height for _, _, height in rough)
        radius = self.egg_radius
        if radius is None:
            return [], thickness

        summits = self._summits(thickness, self.sensitivity * radius, spacing=1.3 * radius)
        return [(x, y) for x, y, height in summits if height < 1.8 * radius], thickness

    def _thickness(self, frame):
        """Distance of every bright pixel to the nearest dark one: highest in the middle of an egg."""
        lightness = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)[:, :, 0], (5, 5), 0)
        _, bright = cv2.threshold(lightness, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        if bright.min() == bright.max():
            return np.zeros(bright.shape, np.float32)
        eggs, belt = cv2.mean(lightness, bright)[0], cv2.mean(lightness, 255 - bright)[0]
        if eggs - belt < MIN_CONTRAST:
            return np.zeros(bright.shape, np.float32)
        if self.egg_radius:
            bright = self._without_marks(bright, self.egg_radius)
        return cv2.GaussianBlur(self._depth(bright), (0, 0), 1.2)

    @staticmethod
    def _depth(bright):
        # A dark frame around the picture keeps eggs cut off by the edge from looking bigger.
        padded = cv2.copyMakeBorder(bright, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)
        return cv2.distanceTransform(padded, cv2.DIST_L2, 5)[1:-1, 1:-1]

    def _without_marks(self, bright, radius):
        """Fill the dark spots inside eggs, that is dirt and cracks: they would split an egg in two."""
        count, labels, stats, middles = cv2.connectedComponentsWithStats(255 - bright, connectivity=4)
        small = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] <= 0.45 * radius ** 2]
        if not small:
            return bright
        # Gaps between touching eggs are small and dark too, but they have whole eggs close by on
        # several sides. A mark that matters has none: it took away the middle of its own egg.
        whole = np.array([(x, y) for x, y, _ in self._summits(self._depth(bright), 0.8 * radius, 1.3 * radius)])
        wanted = np.zeros(count, bool)
        for i in small:
            away = np.hypot(*(whole - middles[i]).T) / radius if len(whole) else np.empty(0)
            wanted[i] = (away < 1.45).sum() < 2 and (away < 1.75).sum() < 3
        return np.where(wanted[labels], 255, bright).astype(np.uint8)

    @staticmethod
    def _summits(thickness, lowest, spacing):
        """Local maxima of at least `lowest`, no two closer than `spacing`; highest first."""
        neighbourhood = cv2.dilate(thickness, np.ones((3, 3), np.uint8))
        ys, xs = np.nonzero((thickness >= neighbourhood) & (thickness >= lowest))
        heights = thickness[ys, xs]
        kept = []
        for i in np.argsort(-heights):
            x, y = float(xs[i]), float(ys[i])
            if all((x - kx) ** 2 + (y - ky) ** 2 >= spacing ** 2 for kx, ky, _ in kept):
                kept.append((x, y, float(heights[i])))
        return kept


def shrink(frame):
    scale = WORK_SIZE / max(frame.shape[:2])
    return cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
