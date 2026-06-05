"""Generate simple placeholder drum WAV files for AirDrum."""

import math
import struct
import wave
from pathlib import Path

from config import SOUNDS_DIR, SOUND_FILES

SAMPLE_RATE = 44100


def _write_wav(path: Path, samples: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = b"".join(
        struct.pack("<h", max(-32767, min(32767, int(s * 32767)))) for s in samples
    )
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm)


def _envelope(n: int, attack: float, decay: float) -> list[float]:
    out = []
    for i in range(n):
        t = i / SAMPLE_RATE
        if t < attack:
            env = t / attack
        else:
            env = math.exp(-(t - attack) / decay)
        out.append(env)
    return out


def kick() -> list[float]:
    n = int(SAMPLE_RATE * 0.25)
    env = _envelope(n, 0.002, 0.12)
    return [math.sin(2 * math.pi * 55 * i / SAMPLE_RATE) * env[i] for i in range(n)]


def snare() -> list[float]:
    n = int(SAMPLE_RATE * 0.18)
    env = _envelope(n, 0.001, 0.06)
    return [
        (math.sin(2 * math.pi * 180 * i / SAMPLE_RATE) * 0.4 + (hash(i) % 7 - 3) / 3.0)
        * env[i]
        for i in range(n)
    ]


def hihat() -> list[float]:
    n = int(SAMPLE_RATE * 0.08)
    env = _envelope(n, 0.001, 0.02)
    return [(hash(i * 31) % 5 - 2) / 2.5 * env[i] for i in range(n)]


def tom() -> list[float]:
    n = int(SAMPLE_RATE * 0.2)
    env = _envelope(n, 0.002, 0.1)
    return [math.sin(2 * math.pi * 120 * i / SAMPLE_RATE) * env[i] for i in range(n)]


def crash() -> list[float]:
    n = int(SAMPLE_RATE * 0.35)
    env = _envelope(n, 0.003, 0.25)
    return [(hash(i * 17) % 9 - 4) / 4.0 * env[i] for i in range(n)]


def ride() -> list[float]:
    n = int(SAMPLE_RATE * 0.25)
    env = _envelope(n, 0.002, 0.15)
    return [
        (math.sin(2 * math.pi * 800 * i / SAMPLE_RATE) * 0.3 + (hash(i) % 5 - 2) / 4.0)
        * env[i]
        for i in range(n)
    ]


GENERATORS = {
    "kick.wav": kick,
    "snare.wav": snare,
    "hihat.wav": hihat,
    "tom1.wav": tom,
    "crash.wav": crash,
    "ride.wav": ride,
}


def main() -> None:
    for name in SOUND_FILES:
        gen = GENERATORS.get(name)
        if gen is None:
            raise ValueError(f"No generator for {name}")
        path = SOUNDS_DIR / name
        _write_wav(path, gen())
        print(f"Wrote {path}")


if __name__ == "__main__":
    main()
