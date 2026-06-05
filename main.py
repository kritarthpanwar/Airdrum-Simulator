"""AirDrum — webcam air drum simulator."""

from __future__ import annotations

import sys

import cv2

from audio_engine import AudioEngine
from camera import Camera
from config import MIRROR_DEFAULT, PADS, SOUNDS_DIR, WINDOW_NAME
from hit_detection import HitDetector
from renderer import Renderer
from tracking import HandTracker


def _ensure_sounds() -> None:
    for pad in PADS:
        if not (SOUNDS_DIR / pad.sound_file).exists():
            print("Generating placeholder sounds...")
            from generate_sounds import main as gen_sounds

            gen_sounds()
            return


def main() -> int:
    _ensure_sounds()

    camera = Camera(mirror=MIRROR_DEFAULT)
    tracker = HandTracker()
    audio = AudioEngine()
    detector = HitDetector()
    renderer = Renderer()

    print("AirDrum running. Press 't' to test a sound, 'q' to quit.")
    hit_count = 0

    try:
        while True:
            frame = camera.read()
            if frame is None:
                print("Failed to read from camera.")
                return 1

            detections = tracker.process(frame)
            hits = detector.update(detections, frame.shape)

            for pad_id in hits:
                audio.play(pad_id)
                renderer.register_hit(pad_id)
                hit_count += 1
                print(f"HIT: {pad_id} (total {hit_count})")

            ui = renderer.draw(
                frame, PADS, detections, detector.velocity_threshold, hit_count
            )
            cv2.imshow(WINDOW_NAME, ui)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("m"):
                camera.mirror = not camera.mirror
            if key == ord("h"):
                renderer.show_skeleton = not renderer.show_skeleton
            if key == ord("t"):
                audio.play("snare")
                renderer.register_hit("snare")
                print("TEST: played snare")
            if key in (ord("+"), ord("=")):
                detector.adjust_sensitivity(-3.0)
            if key == ord("-"):
                detector.adjust_sensitivity(3.0)
    finally:
        tracker.close()
        camera.release()
        audio.quit()
        renderer.destroy()

    return 0


if __name__ == "__main__":
    sys.exit(main())
