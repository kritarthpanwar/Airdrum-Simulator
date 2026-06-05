# AirDrum

Webcam-based air drum simulator: virtual drum pads overlaid on your camera feed, with real-time sounds triggered by hand strikes (MediaPipe hand tracking). Uses Python 3.10–3.12 recommended (3.14 may lack some wheels; use 3.11 if install fails).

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

## Controls

| Key | Action |
|-----|--------|
| `q` | Quit |
| `m` | Toggle mirror |
| `h` | Toggle hand skeleton |
| `+` / `-` | Increase / decrease strike sensitivity |

## Tips

- Use good lighting and keep your hands visible in the frame.
- Strike downward into a pad region with a quick motion (velocity-based detection).
- Adjust sensitivity with `+` / `-` if hits are too hard or too soft to trigger.
- Edit pad positions and thresholds in `config.py`.

## Troubleshooting

- **`module 'mediapipe' has no attribute 'solutions'`** — MediaPipe 0.10.30+ removed the old API. Pull the latest project code and run `python main.py` again (uses the Tasks API).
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
- `config.py` — pads, thresholds, paths
