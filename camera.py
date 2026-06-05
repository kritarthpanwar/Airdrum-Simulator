"""Webcam capture with optional horizontal mirror."""

from __future__ import annotations

import cv2

from config import CAMERA_INDEX, FRAME_HEIGHT, FRAME_WIDTH


class Camera:
    def __init__(
        self,
        index: int = CAMERA_INDEX,
        width: int = FRAME_WIDTH,
        height: int = FRAME_HEIGHT,
        mirror: bool = True,
    ) -> None:
        self._cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if not self._cap.isOpened():
            self._cap = cv2.VideoCapture(index)
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.mirror = mirror

        if not self._cap.isOpened():
            raise RuntimeError(f"Could not open camera index {index}")

    def read(self):
        ok, frame = self._cap.read()
        if not ok or frame is None:
            return None
        if self.mirror:
            frame = cv2.flip(frame, 1)
        return frame

    def release(self) -> None:
        self._cap.release()
