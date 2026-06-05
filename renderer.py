"""Draw virtual drum pads and hand overlays on the camera frame."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

import cv2
import numpy as np

from config import HIT_FLASH_MS
from tracking import HandDetection

if TYPE_CHECKING:
    from config import DrumPad

PAD_ALPHA = 0.35
FLASH_ALPHA = 0.75


class Renderer:
    def __init__(self) -> None:
        self.show_skeleton = False
        self._flash_until: dict[str, float] = {}

    def register_hit(self, pad_id: str) -> None:
        self._flash_until[pad_id] = time.monotonic() + HIT_FLASH_MS / 1000.0

    def draw(
        self,
        frame: np.ndarray,
        pads: tuple["DrumPad", ...],
        detections: list[HandDetection],
        velocity_threshold: float,
        hit_count: int = 0,
    ) -> np.ndarray:
        h, w = frame.shape[:2]
        now = time.monotonic()
        any_flash = any(now < t for t in self._flash_until.values())
        blend = FLASH_ALPHA if any_flash else PAD_ALPHA

        layer = np.zeros_like(frame)
        for pad in pads:
            cx = int(pad.cx * w)
            cy = int(pad.cy * h)
            r = int(pad.radius * min(w, h))
            flashing = now < self._flash_until.get(pad.id, 0.0)
            color = (255, 255, 255) if flashing else pad.color
            cv2.circle(layer, (cx, cy), r, color, -1)
            cv2.circle(layer, (cx, cy), r, (255, 255, 255), 2)
            cv2.putText(
                layer,
                pad.label,
                (cx - 30, cy + 6),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (255, 255, 255),
                1,
                cv2.LINE_AA,
            )

        mask = layer.any(axis=2)
        out = frame.copy()
        blended = cv2.addWeighted(layer, blend, frame, 1 - blend, 0)
        out[mask] = blended[mask]

        for det in detections:
            x, y = det.tip_px
            cv2.circle(out, (x, y), 8, (0, 255, 180), -1)
            if self.show_skeleton and det.landmarks_px:
                for lx, ly in det.landmarks_px:
                    cv2.circle(out, (lx, ly), 2, (0, 200, 255), -1)
                connections = (
                    (0, 1), (1, 2), (2, 3), (3, 4),
                    (0, 5), (5, 6), (6, 7), (7, 8),
                    (0, 9), (9, 10), (10, 11), (11, 12),
                    (0, 13), (13, 14), (14, 15), (15, 16),
                    (0, 17), (17, 18), (18, 19), (19, 20),
                    (5, 9), (9, 13), (13, 17),
                )
                for a, b in connections:
                    if a < len(det.landmarks_px) and b < len(det.landmarks_px):
                        cv2.line(out, det.landmarks_px[a], det.landmarks_px[b], (0, 180, 255), 1)

        hands_text = f"Hands: {len(detections)}"
        hands_color = (0, 255, 0) if detections else (0, 0, 255)
        cv2.putText(
            out,
            hands_text,
            (10, 24),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            hands_color,
            2,
            cv2.LINE_AA,
        )
        cv2.putText(
            out,
            f"Hits: {hit_count}",
            (10, 48),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2,
            cv2.LINE_AA,
        )

        cv2.putText(
            out,
            f"Sens: {velocity_threshold:.0f}  |  h=skeleton m=mirror +/-=sens t=test q=quit",
            (10, h - 12),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (220, 220, 220),
            1,
            cv2.LINE_AA,
        )
        return out

    @staticmethod
    def destroy() -> None:
        cv2.destroyAllWindows()
