"""Strike detection: velocity, pad regions, cooldown."""

from __future__ import annotations

import math
import time
from collections import deque
from dataclasses import dataclass, field

from config import (
    EDGE_TRIGGER,
    HIT_HISTORY_FRAMES,
    PAD_COOLDOWN_MS,
    PADS,
    STRIKE_VELOCITY_THRESHOLD,
    DrumPad,
)
from tracking import HandDetection, striker_point


@dataclass
class _FramePoints:
    tip: tuple[int, int]
    palm: tuple[int, int]


@dataclass
class _HandState:
    history: deque[_FramePoints] = field(
        default_factory=lambda: deque(maxlen=HIT_HISTORY_FRAMES)
    )
    prev_inside: dict[str, bool] = field(default_factory=dict)


class HitDetector:
    def __init__(self, velocity_threshold: float = STRIKE_VELOCITY_THRESHOLD) -> None:
        self.velocity_threshold = velocity_threshold
        self.cooldown_ms = PAD_COOLDOWN_MS
        # Strikes that landed on a pad but were dropped by the per-pad cooldown
        # (usually hand jitter re-entering the pad right after a real hit).
        self.suppressed = 0
        self._hand_states: dict[int, _HandState] = {}
        self._pad_last_hit: dict[str, float] = {}

    def adjust_sensitivity(self, delta: float) -> None:
        self.velocity_threshold = max(5.0, min(80.0, self.velocity_threshold + delta))

    def update(
        self,
        detections: list[HandDetection],
        frame_shape: tuple[int, ...],
    ) -> list[str]:
        h, w = frame_shape[:2]
        scale = min(w, h)
        active_ids = {d.hand_id for d in detections}
        for hid in list(self._hand_states):
            if hid not in active_ids:
                del self._hand_states[hid]

        hits: list[str] = []
        now = time.monotonic()
        cooldown_s = self.cooldown_ms / 1000.0

        for det in detections:
            state = self._hand_states.setdefault(det.hand_id, _HandState())
            state.history.append(_FramePoints(tip=det.tip_px, palm=det.palm_px))
            if len(state.history) < 2:
                for pad in PADS:
                    px, py = striker_point(det, pad.use_palm)
                    state.prev_inside[pad.id] = _point_in_pad(px, py, pad, w, h, scale)
                continue

            prev_pts = state.history[-2]
            curr_pts = state.history[-1]

            for pad in PADS:
                use_palm = pad.use_palm
                if use_palm:
                    x0, y0 = prev_pts.palm
                    x1, y1 = curr_pts.palm
                else:
                    x0, y0 = prev_pts.tip
                    x1, y1 = curr_pts.tip

                vy = y1 - y0
                inside = _point_in_pad(x1, y1, pad, w, h, scale)
                was_inside = state.prev_inside.get(pad.id, False)
                state.prev_inside[pad.id] = inside

                if vy <= self.velocity_threshold:
                    continue
                if not inside:
                    continue
                if EDGE_TRIGGER and was_inside:
                    continue
                last = self._pad_last_hit.get(pad.id, 0.0)
                if now - last < cooldown_s:
                    self.suppressed += 1
                    continue

                self._pad_last_hit[pad.id] = now
                hits.append(pad.id)

        return hits


def _point_in_pad(px: int, py: int, pad: DrumPad, w: int, h: int, scale: float) -> bool:
    cx = pad.cx * w
    cy = pad.cy * h
    r = pad.radius * scale
    return math.hypot(px - cx, py - cy) < r
