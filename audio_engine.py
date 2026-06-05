"""Drum sample playback with a reliable Windows backend and a sounddevice fallback.

winsound (Windows) always plays through the system default output device, which
avoids the common case where sounddevice/PortAudio opens a device endpoint that
is not where the user actually hears audio. Its limitation is single-voice
playback (a new hit interrupts the previous one). The sounddevice backend mixes
overlapping voices but depends on PortAudio picking the right device.
"""

from __future__ import annotations

import threading
import wave
from pathlib import Path

from config import AUDIO_BACKEND, AUDIO_FREQUENCY, PADS, SOUNDS_DIR




class _WinsoundBackend:
    def __init__(self, pad_to_path: dict[str, str]) -> None:
        import winsound

        self._winsound = winsound
        self._pad_to_path = pad_to_path
        print("Audio backend: winsound (system default output device)")

    def play(self, pad_id: str) -> None:
        path = self._pad_to_path.get(pad_id)
        if path:
            self._winsound.PlaySound(
                path, self._winsound.SND_FILENAME | self._winsound.SND_ASYNC
            )

    def quit(self) -> None:
        self._winsound.PlaySound(None, self._winsound.SND_PURGE)


class _SoundDeviceBackend:
    BLOCKSIZE = 256
    MAX_VOICES = 16

    def __init__(self, pad_to_path: dict[str, str]) -> None:
        import numpy as np
        import sounddevice as sd

        self._np = np
        self._sd = sd
        self._samples: dict[str, "np.ndarray"] = {}
        self._pad_to_sound: dict[str, str] = {}
        for pad_id, path in pad_to_path.items():
            if path not in self._samples:
                self._samples[path] = self._load_wav(Path(path))
            self._pad_to_sound[pad_id] = path

        self._voices: list[list] = []
        self._lock = threading.Lock()

        device = self._preferred_output_device()
        samplerate = AUDIO_FREQUENCY
        try:
            info = sd.query_devices(device, kind="output")
            samplerate = int(info["default_samplerate"])
            print(f"Audio backend: sounddevice -> {info['name']} @ {samplerate} Hz")
        except Exception as exc:  # noqa: BLE001
            print(f"Audio backend: sounddevice (device query failed: {exc})")

        if samplerate != AUDIO_FREQUENCY:
            self._samples = {
                k: self._resample(v, AUDIO_FREQUENCY, samplerate)
                for k, v in self._samples.items()
            }

        self._stream = sd.OutputStream(
            samplerate=samplerate,
            channels=1,
            blocksize=self.BLOCKSIZE,
            dtype="float32",
            device=device,
            callback=self._callback,
        )
        self._stream.start()

    def _resample(self, sample, src_rate: int, dst_rate: int):
        np = self._np
        if src_rate == dst_rate:
            return sample
        duration = sample.shape[0] / src_rate
        dst_len = int(round(duration * dst_rate))
        src_idx = np.linspace(0.0, sample.shape[0] - 1, dst_len)
        return np.interp(src_idx, np.arange(sample.shape[0]), sample).astype(np.float32)

    def _preferred_output_device(self):
        """Prefer the WASAPI default output (follows the Windows default device).

        MME (sounddevice's default on Windows) can be silently intercepted by
        audio enhancers like FxSound, so WASAPI is far more reliable.
        """
        sd = self._sd
        try:
            for hostapi in sd.query_hostapis():
                if "WASAPI" in hostapi["name"]:
                    dev = hostapi["default_output_device"]
                    if dev is not None and dev >= 0:
                        return dev
        except Exception:  # noqa: BLE001
            pass
        return None

    def _load_wav(self, path: Path):
        with wave.open(str(path), "rb") as wf:
            data = wf.readframes(wf.getnframes())
        return self._np.frombuffer(data, dtype=self._np.int16).astype(self._np.float32) / 32768.0

    def _callback(self, outdata, frames, time_info, status) -> None:  # noqa: ANN001
        out = outdata[:, 0]
        out.fill(0.0)
        with self._lock:
            surviving: list[list] = []
            for voice in self._voices:
                sample, pos = voice
                chunk = sample[pos : pos + frames]
                n = chunk.shape[0]
                if n:
                    out[:n] += chunk
                new_pos = pos + n
                if new_pos < sample.shape[0]:
                    voice[1] = new_pos
                    surviving.append(voice)
            self._voices = surviving
        self._np.clip(out, -1.0, 1.0, out=out)

    def play(self, pad_id: str) -> None:
        key = self._pad_to_sound.get(pad_id)
        if not key:
            return
        sample = self._samples[key]
        with self._lock:
            if len(self._voices) >= self.MAX_VOICES:
                self._voices.pop(0)
            self._voices.append([sample, 0])

    def quit(self) -> None:
        try:
            self._stream.stop()
            self._stream.close()
        except Exception:  # noqa: BLE001
            pass


class AudioEngine:
    def __init__(self, sounds_dir: Path = SOUNDS_DIR) -> None:
        pad_to_path: dict[str, str] = {}
        for pad in PADS:
            path = sounds_dir / pad.sound_file
            if not path.exists():
                raise FileNotFoundError(
                    f"Missing sound file: {path}. Run: python generate_sounds.py"
                )
            pad_to_path[pad.id] = str(path)

        self._backend = self._build_backend(pad_to_path)

    @staticmethod
    def _build_backend(pad_to_path: dict[str, str]):
        backend = AUDIO_BACKEND
        if backend == "winsound":
            return _WinsoundBackend(pad_to_path)
        if backend == "sounddevice":
            return _SoundDeviceBackend(pad_to_path)

        # auto: prefer polyphonic sounddevice; fall back to winsound on failure.
        try:
            return _SoundDeviceBackend(pad_to_path)
        except Exception as exc:  # noqa: BLE001
            print(f"sounddevice unavailable ({exc}); falling back to winsound.")
            return _WinsoundBackend(pad_to_path)

    def play(self, pad_id: str) -> None:
        self._backend.play(pad_id)

    def quit(self) -> None:
        self._backend.quit()
