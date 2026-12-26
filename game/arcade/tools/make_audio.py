"""Synthesises the arcade's sounds and its music loop. Needs numpy. Run from the repo root:
    python game/arcade/tools/make_audio.py"""
import wave

import numpy as np

OUT = "game/arcade/audio/"
RATE = 44100
rng = np.random.default_rng(7)


def Hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def Note(midi, seconds, kind="pulse", duty=0.25, decay=4.0):
    t = np.arange(int(seconds * RATE)) / RATE
    phase = t * Hz(midi) % 1
    if kind == "pulse":
        # Smooth edges, so high notes don't ring harshly
        s = np.tanh((np.sin(2 * np.pi * phase) + (0.5 - duty) * -1.4) * 5)
        s -= s.mean()
    else:
        s = 2 * np.abs(2 * phase - 1) - 1
    envelope = np.exp(-t * decay) * np.minimum(1, t / 0.004) * np.minimum(1, (seconds - t) / 0.01)
    return s * envelope


def Save(name, s, peak):
    s = s / np.abs(s).max() * peak
    with wave.open(OUT + name + ".wav", "wb") as f:
        f.setnchannels(1 if s.ndim == 1 else 2)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((s * 32767).astype("<i2").tobytes())


def Music():
    beat = 60 / 104
    step = beat / 4
    chords = [(45, (57, 60, 64, 67)), (41, (57, 60, 65, 69)), (48, (55, 60, 64, 67)), (43, (55, 59, 62, 66))] * 2
    length = int(round(len(chords) * 16 * step * RATE))
    mix = np.zeros((length, 2))

    def Add(at, s, volume, pan=0.0):   # Tails wrap round to the start, so the loop has no seam.
        index = (int(at * RATE) + np.arange(len(s))) % length
        mix[index, 0] += s * volume * (1 - max(0, pan))
        mix[index, 1] += s * volume * (1 + min(0, pan))

    melody = {4: [(0, 76, 3), (3, 74, 1), (4, 72, 4), (10, 69, 2), (12, 72, 4)], 5: [(0, 74, 3), (3, 72, 1), (4, 69, 8)],
              6: [(0, 76, 3), (3, 79, 1), (4, 76, 4), (10, 74, 2), (12, 72, 4)], 7: [(0, 74, 6), (6, 71, 2), (8, 67, 4), (12, 71, 4)]}
    for bar, (root, chord) in enumerate(chords):
        start = bar * 16 * step
        for i in (0, 3, 6, 8, 11, 14):
            Add(start + i * step, Note(root - 12 + (12 if i in (6, 14) else 0), step * 2.2, "triangle", decay=3), 0.55)
        for i in range(16):
            note = Note(chord[(i * 3) % 4] + 12 * (i % 8 > 4), step * 2.5, duty=0.18, decay=9)
            Add(start + i * step, note, 0.13, 0.5 if i % 2 else -0.5)
            Add(start + (i + 3) * step, note, 0.05, -0.5 if i % 2 else 0.5)
            hat = rng.normal(size=int(0.03 * RATE)) * np.exp(-np.arange(int(0.03 * RATE)) / RATE * 160)
            Add(start + i * step, np.diff(hat, prepend=0), 0.10 if i % 4 == 2 else 0.04)
        for note in chord:
            Add(start, Note(note, step * 16, "triangle", decay=0.6), 0.08)
        for i in (0, 8) + ((14,) if bar % 4 == 3 else ()):
            t = np.arange(int(0.2 * RATE)) / RATE
            Add(start + i * step, np.sin(2 * np.pi * (48 * t + 5 * (1 - np.exp(-t * 28)))) * np.exp(-t * 16), 0.7)
        for i in (4, 12):
            t = np.arange(int(0.16 * RATE)) / RATE
            Add(start + i * step, (rng.normal(size=len(t)) * 0.5 + np.sin(2 * np.pi * 190 * t)) * np.exp(-t * 26), 0.22)
        for i, note, steps in melody.get(bar, []):
            Add(start + i * step, Note(note, steps * step + 0.1, duty=0.5, decay=1.8), 0.17, 0.15)
            Add(start + (i + 3) * step, Note(note, steps * step + 0.1, duty=0.5, decay=1.8), 0.05, -0.6)
    Save("music", np.tanh(mix * 0.9), 0.5)


def Chain(notes, seconds, **options):
    return np.concatenate([Note(n, seconds, **options) for n in notes])


Music()
Save("move", Note(76, 0.07, decay=30), 0.25)
Save("coin", np.concatenate([Note(83, 0.07, duty=0.5, decay=4), Note(88, 0.45, duty=0.5, decay=7)]), 0.4)
Save("start", Chain((57, 64, 69, 72, 76, 81), 0.055, duty=0.3, decay=8), 0.35)
