"""Opens video files, cameras, streams and the built-in demo."""
import cv2

from .demo import DemoBelt


def open_source(name):
    """`name` is "demo", a camera number, a file path or a stream URL."""
    if name == "demo":
        return DemoBelt()
    capture = cv2.VideoCapture(int(name) if name.isdigit() else name)
    if not capture.isOpened():
        raise OSError("Cannot open video source: {}".format(name))
    return capture
