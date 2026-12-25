"""Count eggs moving down a conveyor belt with OpenCV.

Based on EggDetection by Harun Ozdemir (https://github.com/harunozdemir/EggDetection).
"""
import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

DEFAULT_SOURCE = ROOT / 'data' / 'video2.mp4'

SCALE_PERCENT = 40
OffsetRefLines = 50  # Adjust this value according to your usage

# Same defaults as the settings window
DEFAULT_RADIUS = (10, 30)
DEFAULT_AREA = (370, 1100)
DEFAULT_BORDER = 40


def reScaleFrame(frame, percent=75):
    width = int(frame.shape[1] * percent // 100)
    height = int(frame.shape[0] * percent // 100)
    return cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)


def toInt(text, default=0):
    """The settings fields can be empty or hold a lone '-' while the user is typing."""
    try:
        return int(text)
    except (TypeError, ValueError):
        return default


def findPeaks(frame, borderSize):
    """Mask with one blob per egg, separating eggs that touch each other."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    _, bw = cv2.threshold(hsv[:, :, 2], 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    morph = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, kernel)
    dist = cv2.distanceTransform(morph, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)

    distborder = cv2.copyMakeBorder(dist, borderSize, borderSize, borderSize, borderSize,
                                    cv2.BORDER_CONSTANT | cv2.BORDER_ISOLATED, value=0)
    gap = 10
    kernel2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * (borderSize - gap) + 1, 2 * (borderSize - gap) + 1))
    kernel2 = cv2.copyMakeBorder(kernel2, gap, gap, gap, gap,
                                 cv2.BORDER_CONSTANT | cv2.BORDER_ISOLATED, value=0)
    distTempl = cv2.distanceTransform(kernel2, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)

    nxcor = cv2.matchTemplate(distborder, distTempl, cv2.TM_CCOEFF_NORMED)
    _, mx, _, _ = cv2.minMaxLoc(nxcor)
    _, peaks = cv2.threshold(nxcor, mx * 0.5, 255, cv2.THRESH_BINARY)
    return cv2.convertScaleAbs(peaks)


def findEggs(peaks, radiusRange, areaRange):
    """List of (x, y, ellipse axes, angle, area) for every blob that passes the size filters."""
    eggs = []
    contours, _ = cv2.findContours(peaks, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    for contour in contours:
        if len(contour) < 5:
            continue
        _, radius = cv2.minEnclosingCircle(contour)
        area = cv2.contourArea(contour)
        if not radiusRange[0] <= int(radius) <= radiusRange[1]:
            continue
        if not areaRange[0] <= area <= areaRange[1]:
            continue
        center, axis, angle = cv2.fitEllipse(contour)
        if not np.isfinite((*center, *axis, angle)).all():
            continue  # fitEllipse can fail on degenerate contours
        eggs.append((center[0], center[1], axis, angle, area))
    return eggs


class LineCounter:
    """Follow eggs from frame to frame and count each one once when it crosses the line downwards."""

    def __init__(self, maxDistance=25, maxMissed=5):
        self.maxDistance = maxDistance
        self.maxMissed = maxMissed
        self.tracks = []  # [x, y, missed frames, counted]
        self.count = 0

    def update(self, points, lineY):
        pairs = sorted(
            (np.hypot(p[0] - t[0], p[1] - t[1]), ti, pi)
            for ti, t in enumerate(self.tracks) for pi, p in enumerate(points))
        usedTracks, usedPoints = set(), set()
        for distance, ti, pi in pairs:
            if distance > self.maxDistance:
                break
            if ti in usedTracks or pi in usedPoints:
                continue
            usedTracks.add(ti)
            usedPoints.add(pi)
            track, (x, y) = self.tracks[ti], points[pi]
            if track[1] < lineY <= y and not track[3]:
                self.count += 1
                track[3] = True
            track[0], track[1], track[2] = x, y, 0

        for ti, track in enumerate(self.tracks):
            if ti not in usedTracks:
                track[2] += 1
        self.tracks = [t for t in self.tracks if t[2] <= self.maxMissed]
        self.tracks += [[x, y, 0, False] for pi, (x, y) in enumerate(points) if pi not in usedPoints]
        return self.count


def drawOverlay(frame, eggs, eggCount):
    height, width = frame.shape[:2]
    middle = height // 2
    cv2.line(frame, (0, middle + OffsetRefLines), (width, middle + OffsetRefLines), (255, 0, 0), 2)
    cv2.line(frame, (0, middle), (width, middle), (0, 255, 0), 6)
    cv2.line(frame, (0, middle - OffsetRefLines), (width, middle - OffsetRefLines), (255, 0, 0), 2)
    for x, y, axis, angle, area in eggs:
        if abs(y - middle) <= OffsetRefLines:
            center = (int(x), int(y))
            axes = (max(int(axis[0]) - 2, 1), max(int(axis[1]) - 2, 1))
            cv2.ellipse(frame, center, axes, int(angle), 0, 360, (255, 0, 0), 2)
            cv2.circle(frame, center, 1, (0, 255, 0), 15)
            cv2.putText(frame, str(int(area)), center, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 0, 1, cv2.LINE_AA)
    cv2.putText(frame, "Entrance Eggs: {}".format(eggCount), (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                (250, 0, 1), 2)


def openSource(source):
    """A digit is a webcam index; anything else is a file path or stream URL."""
    cap = cv2.VideoCapture(int(source) if str(source).isdigit() else str(source))
    # Recent OpenCV versions rotate phone videos, which would make the belt run sideways.
    cap.set(cv2.CAP_PROP_ORIENTATION_AUTO, 0)
    return cap


def run(source, gui=True):
    cap = openSource(source)
    if not cap.isOpened():
        raise SystemExit('Cannot open video source: {}'.format(source))

    settings = None
    if gui:
        from PyQt5.QtWidgets import QApplication
        from dialogs.frame_window import FrameWindow
        from dialogs.settings_dialog import Settings
        app = QApplication(sys.argv[:1])
        settings = Settings()
        frameWindow, maskWindow = FrameWindow('Original Frame'), FrameWindow('Masks Frame')

    counter = LineCounter()
    radiusRange, areaRange, borderSize = DEFAULT_RADIUS, DEFAULT_AREA, DEFAULT_BORDER

    while True:
        grabbed, frame = cap.read()
        if not grabbed:
            print('End of the video')
            break

        if settings:
            radiusRange = [toInt(v) for v in settings.getRadius()]
            areaRange = [toInt(v) for v in settings.getArea()]
            borderSize = settings.getBorderSizeValue()

        small = reScaleFrame(frame, percent=SCALE_PERCENT)
        peaks = findPeaks(small, borderSize)
        eggs = findEggs(peaks, radiusRange, areaRange)
        counter.update([(egg[0], egg[1]) for egg in eggs], small.shape[0] // 2)

        if gui:
            drawOverlay(small, eggs, counter.count)
            frameWindow.showFrame(small)
            maskWindow.showFrame(peaks)
            app.processEvents()
            if frameWindow.closed or maskWindow.closed:  # Esc or window closed
                break

    cap.release()
    print('Egg count: {}'.format(counter.count))
    return counter.count


def main():
    parser = argparse.ArgumentParser(description='Count eggs moving down a conveyor belt.')
    parser.add_argument('--source', default=str(DEFAULT_SOURCE),
                        help='video file, webcam index such as 0, or stream URL (default: data/video2.mp4)')
    parser.add_argument('--no-gui', action='store_true', help='only print the final count')
    args = parser.parse_args()
    run(args.source, gui=not args.no_gui)


if __name__ == '__main__':
    main()
