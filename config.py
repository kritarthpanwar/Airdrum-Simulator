"""AirDrum configuration: pad layout, thresholds, paths."""

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOUNDS_DIR = ROOT / "assets" / "sounds"
MODEL_PATH = ROOT / "assets" / "models" / "hand_landmarker.task"

# Webcam
CAMERA_INDEX = 0
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
MIRROR_DEFAULT = True

# MediaPipe Hand Landmarker (Tasks API)
MAX_NUM_HANDS = 2
MIN_DETECTION_CONFIDENCE = 0.6
MIN_TRACKING_CONFIDENCE = 0.5

# Hit detection
STRIKE_VELOCITY_THRESHOLD = 16.0
PAD_COOLDOWN_MS = 100
HIT_HISTORY_FRAMES = 4
EDGE_TRIGGER = True
USE_PALM_FOR_KICK = True

# Visual feedback
HIT_FLASH_MS = 100

# Audio
AUDIO_FREQUENCY = 44100
# Backend: "auto" (polyphonic sounddevice via WASAPI, falls back to winsound),
# "winsound" (Windows, reliable but one sound at a time), or "sounddevice".
AUDIO_BACKEND = "auto"

WINDOW_NAME = "AirDrum"


@dataclass(frozen=True)
class DrumPad:
    id: str
    label: str
    cx: float
    cy: float
    radius: float
    color: tuple[int, int, int]
    sound_file: str
    use_palm: bool = False


PADS: tuple[DrumPad, ...] = (
    DrumPad("hihat", "Hi-Hat", 0.22, 0.45, 0.08, (180, 200, 80), "hihat.wav"),
    DrumPad("snare", "Snare", 0.50, 0.55, 0.10, (220, 120, 80), "snare.wav"),
    DrumPad("kick", "Kick", 0.50, 0.78, 0.12, (100, 140, 220), "kick.wav", use_palm=True),
    DrumPad("tom_high", "Tom H", 0.38, 0.48, 0.07, (160, 100, 180), "tom1.wav"),
    DrumPad("tom_low", "Tom L", 0.62, 0.50, 0.07, (140, 90, 170), "tom1.wav"),
    DrumPad("crash", "Crash", 0.15, 0.25, 0.09, (80, 200, 200), "crash.wav"),
    DrumPad("ride", "Ride", 0.82, 0.35, 0.08, (200, 180, 60), "ride.wav"),
)

SOUND_FILES = tuple({p.sound_file for p in PADS})
