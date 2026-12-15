"""AirDrum — webcam air drum simulator."""

from __future__ import annotations

import argparse
import sys
import time

import cv2

from audio_engine import AudioEngine
from camera import Camera
from config import MIRROR_DEFAULT, PADS, SOUNDS_DIR, WINDOW_NAME
from hit_detection import HitDetector
from renderer import Renderer
from tracking import HandTracker

FPS_SMOOTHING = 0.9


def _ensure_sounds() -> None:
    for pad in PADS:
        if not (SOUNDS_DIR / pad.sound_file).exists():
            print("Generating placeholder sounds...")
            from generate_sounds import main as gen_sounds

            gen_sounds()
            return


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Webcam air drum simulator")
    parser.add_argument(
        "--no-panel",
        action="store_true",
        help="run without the Dear PyGui control panel (camera window only)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    _ensure_sounds()

    camera = Camera(mirror=MIRROR_DEFAULT)
    tracker = HandTracker()
    audio = AudioEngine()
    detector = HitDetector()
    renderer = Renderer()

    hit_count = 0
    pad_hits: dict[str, int] = {pad.id: 0 for pad in PADS}

    def test_sound() -> None:
        audio.play("snare")
        renderer.register_hit("snare")
        print("TEST: played snare")

    def reset_counters() -> None:
        nonlocal hit_count
        hit_count = 0
        for pad_id in pad_hits:
            pad_hits[pad_id] = 0
        detector.suppressed = 0

    panel = None
    if not args.no_panel:
        try:
            from control_panel import ControlPanel

            panel = ControlPanel(detector, camera, renderer, test_sound, reset_counters)
        except Exception as exc:  # noqa: BLE001
            print(f"Control panel unavailable ({exc}); running camera window only.")

    print("AirDrum running. Press 't' to test a sound, 'q' to quit.")
    fps = 0.0
    last_frame = time.perf_counter()

    try:
        while True:
            frame = camera.read()
            if frame is None:
                print("Failed to read from camera.")
                return 1
            captured = time.perf_counter()

            detections = tracker.process(frame)
            hits = detector.update(detections, frame.shape)

            for pad_id in hits:
                audio.play(pad_id)
                renderer.register_hit(pad_id)
                hit_count += 1
                pad_hits[pad_id] += 1
                print(f"HIT: {pad_id} (total {hit_count})")

            # Time from having the frame to triggering its sounds.
            latency_ms = (time.perf_counter() - captured) * 1000.0
            interval = captured - last_frame
            last_frame = captured
            if interval > 0:
                instant = 1.0 / interval
                fps = instant if fps == 0.0 else FPS_SMOOTHING * fps + (1 - FPS_SMOOTHING) * instant

            ui = renderer.draw(
                frame, PADS, detections, detector.velocity_threshold, hit_count
            )
            cv2.imshow(WINDOW_NAME, ui)

            if panel is not None:
                panel.update(fps, latency_ms, len(detections), hit_count, pad_hits)
                panel.render()
                if not panel.running:
                    break

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            if key == ord("m"):
                camera.mirror = not camera.mirror
            if key == ord("h"):
                renderer.show_skeleton = not renderer.show_skeleton
            if key == ord("t"):
                test_sound()
            if key in (ord("+"), ord("=")):
                detector.adjust_sensitivity(-3.0)
            if key == ord("-"):
                detector.adjust_sensitivity(3.0)
    finally:
        if panel is not None:
            panel.close()
        tracker.close()
        camera.release()
        audio.quit()
        renderer.destroy()

    return 0


if __name__ == "__main__":
    sys.exit(main())
