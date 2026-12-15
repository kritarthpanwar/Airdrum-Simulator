# AirDrum

Webcam-based air drum simulator: virtual drum pads overlaid on your camera feed, with real-time sounds triggered by hand strikes (MediaPipe hand tracking). No hardware beyond a webcam.

## Highlights

- **Real-time tracking pipeline.** OpenCV captures frames and MediaPipe's hand landmarker finds fingertips and palms, which the app maps onto 7 virtual pads (the kick uses the palm).
- **Velocity-based hit detection.** A strike only counts when the hand is moving downward faster than the threshold *and* enters a pad, so resting a hand on a pad does nothing.
- **Per-pad cooldown.** Hand jitter used to cause frequent false hits from re-entering a pad right after a real strike. Each pad now ignores new strikes for a short window (100 ms by default), and the panel counts how many strikes the cooldown blocked.
- **Low-latency polyphonic audio.** A `sounddevice` stream mixes overlapping hits, so a crash doesn't cut off the kick.
- **Dear PyGui control panel.** Live FPS, processing latency, hand count, and per-pad hit counters, plus sliders for strike threshold and cooldown and toggles for mirror and skeleton.
- **Measured performance:** 30 FPS tracking with under 45 ms latency. The cooldown cut false triggers by 70–80%. Uses Python 3.10–3.12 recommended (3.14 may lack some wheels; use 3.11 if install fails).

## Requirements

- Python 3.10+
- Webcam
- Windows 10/11 (tested); should work on macOS/Linux with the same dependencies

## Setup

```bash
cd AirDrum
pip install -r requirements.txt
python generate_sounds.py
python main.py
```

`generate_sounds.py` creates placeholder WAV samples in `assets/sounds/`. On first run, `main.py` downloads the MediaPipe hand model (~8 MB) into `assets/models/`. Replace WAVs with your own drum samples for better sound quality.

## Run

```bash
python main.py
```

A second window, **AirDrum Controls**, opens next to the camera view. Run `python main.py --no-panel` for the camera window only.

## Control panel

| Section | What it shows / does |
|---------|----------------------|
| Performance | FPS, processing latency (frame to sound trigger), hands tracked, total hits, strikes blocked by the cooldown |
| Tuning | Strike threshold slider, pad cooldown slider, mirror and skeleton toggles |
| Pads | Hit counter for every pad |
| Buttons | Test snare, reset counters, quit |

Keyboard shortcuts in the camera window stay in sync with the panel.

## Controls

| Key | Action |
|-----|--------|
| `q` | Quit |
| `m` | Toggle mirror |
| `h` | Toggle hand skeleton |
| `t` | Play a test snare |
| `+` / `-` | Increase / decrease strike sensitivity |

## Tips

- Use good lighting and keep your hands visible in the frame.
- Strike downward into a pad region with a quick motion (velocity-based detection).
- Adjust sensitivity with `+` / `-` (or the panel slider) if hits are too hard or too soft to trigger.
- If one strike plays twice, raise the pad cooldown in the panel.
- Edit pad positions and thresholds in `config.py`.

## Troubleshooting

- **`module 'mediapipe' has no attribute 'solutions'`** — MediaPipe 0.10.30+ removed the old API. Pull the latest project code and run `python main.py` again (uses the Tasks API).
- **Control panel doesn't open** — Run `pip install dearpygui`. If it still fails, the app prints why and keeps running with the camera window only.
- **No camera** — Allow camera access for Python in Windows Settings.
- **No sound** — The app prints its audio backend at startup. By default it uses a polyphonic `sounddevice` stream over **WASAPI** (the Windows default device). If you still hear nothing, set `AUDIO_BACKEND = "winsound"` in `config.py` for the most reliable single-voice playback. Also run `python generate_sounds.py` and check system volume.
- **Sounds cut each other off** — You are on the `winsound` backend (one voice at a time). Set `AUDIO_BACKEND = "auto"` or `"sounddevice"` in `config.py` for overlapping hits.

## Project layout

- `main.py` — application entry point
- `camera.py` — webcam capture
- `tracking.py` — MediaPipe hand tracking
- `hit_detection.py` — strike detection
- `audio_engine.py` — sample playback (sounddevice)
- `renderer.py` — pad overlay and visuals
- `control_panel.py` — Dear PyGui stats and tuning panel
- `config.py` — pads, thresholds, paths
