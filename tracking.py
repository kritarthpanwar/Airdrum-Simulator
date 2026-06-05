"""MediaPipe Tasks hand landmarker: landmarks to screen coordinates."""

from __future__ import annotations

import urllib.request
from dataclasses import dataclass
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_tasks
from mediapipe.tasks.python import vision

from config import (
    MAX_NUM_HANDS,
    MIN_DETECTION_CONFIDENCE,
    MIN_TRACKING_CONFIDENCE,
    MODEL_PATH,
    USE_PALM_FOR_KICK,
)

TIP_INDEX = 8
PALM_INDICES = (0, 5, 9, 13, 17)

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)


def ensure_hand_model(path: Path = MODEL_PATH) -> Path:
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading hand landmarker model to {path}...")
    urllib.request.urlretrieve(MODEL_URL, path)
    return path


@dataclass
class HandDetection:
    hand_id: int
    tip_px: tuple[int, int]
    palm_px: tuple[int, int]
    landmarks_px: list[tuple[int, int]]


class HandTracker:
    def __init__(self) -> None:
        model_path = ensure_hand_model()
        options = vision.HandLandmarkerOptions(
            base_options=mp_tasks.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=MAX_NUM_HANDS,
            min_hand_detection_confidence=MIN_DETECTION_CONFIDENCE,
            min_hand_presence_confidence=MIN_DETECTION_CONFIDENCE,
            min_tracking_confidence=MIN_TRACKING_CONFIDENCE,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(options)
        self._timestamp_ms = 0

    def process(self, frame: np.ndarray) -> list[HandDetection]:
        rgb = np.ascontiguousarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        self._timestamp_ms += 33
        result = self._landmarker.detect_for_video(mp_image, self._timestamp_ms)
        if not result.hand_landmarks:
            return []

        h, w = frame.shape[:2]
        detections: list[HandDetection] = []
        for idx, hand_lms in enumerate(result.hand_landmarks):
            landmarks_px = [(int(lm.x * w), int(lm.y * h)) for lm in hand_lms]
            tip = landmarks_px[TIP_INDEX]
            palm_x = int(sum(landmarks_px[i][0] for i in PALM_INDICES) / len(PALM_INDICES))
            palm_y = int(sum(landmarks_px[i][1] for i in PALM_INDICES) / len(PALM_INDICES))
            detections.append(
                HandDetection(
                    hand_id=idx,
                    tip_px=tip,
                    palm_px=(palm_x, palm_y),
                    landmarks_px=landmarks_px,
                )
            )
        return detections

    def close(self) -> None:
        self._landmarker.close()


def striker_point(det: HandDetection, use_palm: bool) -> tuple[int, int]:
    if use_palm and USE_PALM_FOR_KICK:
        return det.palm_px
    return det.tip_px
