"""Synthesises all of the game's audio. Run from the repo root: python -m game.keeptime.tools.makeaudio

This needs numpy, which the game itself doesn't.
"""
import wave

import numpy as np

RATE = 44100
OUT = "game/keeptime/audio/"
rng = np.random.default_rng(3)

# C major pentatonic, so that any notes the player puts together sound right. From the top of the staff to the bottom.
SCALE = [79, 76, 74, 72, 69, 67, 64, 62, 60]
CHORDS = {"C": (36, (60, 64, 67, 74)), "Am": (33, (57, 60, 64, 69)), "F": (29, (57, 60, 65, 69)),
          "G": (31, (55, 59, 62, 67)), "Em": (28, (55, 59, 64, 67))}


def Hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def Time(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def Fade(sound, attack=0.002, release=0.03):
    a, r = max(1, int(attack * RATE)), int(release * RATE)
    sound[:a] *= np.linspace(0, 1, a)
    sound[-r:] *= np.linspace(1, 0, r)
    return sound


def LowPass(sound, cutoff):
    """In the frequency domain, so there's no loop."""
    spectrum = np.fft.rfft(sound)
    frequencies = np.fft.rfftfreq(len(sound), 1 / RATE)
    return np.fft.irfft(spectrum / (1 + (frequencies / cutoff) ** 4), len(sound))


def HighPass(sound, cutoff):
    return sound - LowPass(sound, cutoff)


def Room(sound, amount=0.25, length=0.5):
    """A little reverb."""
    t = Time(length)
    impulse = rng.normal(size=len(t)) * np.exp(-t * 9)
    impulse = LowPass(impulse, 3500)
    size = len(sound) + len(impulse)
    wet = np.fft.irfft(np.fft.rfft(sound, size) * np.fft.rfft(impulse, size), size)
    wet *= np.abs(sound).max() / (np.abs(wet).max() + 1e-9)
    dry = np.pad(sound, (0, size - len(sound)))
    return Fade(dry + wet * amount, 0.0005, 0.1)


def Save(name, sound, peak=0.8):
    sound = sound / (np.abs(sound).max() + 1e-9) * peak
    with wave.open(f"{OUT}{name}.wav", "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((sound * 32767).astype("<i2").tobytes())


# ---------------------------------------- Instruments

def Harp(note):
    f, t = Hz(note), Time(1.1)
    sound = sum(np.sin(np.pi * k * 0.28) / k ** 1.25 * np.sin(2 * np.pi * f * k * (1 + 0.0002 * k * k) * t) *
                np.exp(-t * (2.8 + 1.5 * k)) for k in range(1, 12))
    return Room(Fade(sound, 0.001), 0.22)


def Drum(note):
    """A tuned tom, two octaves down."""
    f, t = Hz(note - 24), Time(0.5)
    bend = f * (1 + 0.9 * np.exp(-t * 32))
    phase = 2 * np.pi * np.cumsum(bend) / RATE
    sound = np.sin(phase) * np.exp(-t * 9) + 0.4 * np.sin(phase * 1.59) * np.exp(-t * 16)
    sound += LowPass(rng.normal(size=len(t)), 2600) * np.exp(-t * 60) * 0.7
    return Room(Fade(np.tanh(sound * 1.5), 0.001), 0.15, 0.3)


def Bell(note):
    f, t = Hz(note + 12), Time(1.6)
    parts = ((0.5, 0.35, 2.2), (1, 1, 2.6), (1.19, 0.25, 4), (2, 0.55, 4), (2.76, 0.4, 6), (5.4, 0.18, 11))
    return Room(Fade(sum(level * np.sin(2 * np.pi * f * k * t) * np.exp(-t * decay) for k, level, decay in parts), .001),
                0.3)


def Horn(note):
    f, t = Hz(note - 12), Time(0.55)
    vibrato = 2 * np.pi * f * t + 0.12 * np.sin(2 * np.pi * 5.5 * t)
    swell = np.minimum(1, t / 0.035) * np.exp(-t * 2.4)
    sound = sum(np.sin(vibrato * k) / k * np.minimum(1, np.maximum(0.05, swell * 1.5 - k * 0.055)) for k in range(1, 14))
    return Room(Fade(sound * swell, 0.004, 0.12), 0.25)


# ---------------------------------------- The band

def Bass(note):
    f, t = Hz(note), Time(0.6)
    sound = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.5 * np.exp(-t * (3 + k * 1.6)) for k in range(1, 9))
    return Fade(np.tanh(sound * 1.3), 0.004, 0.08)


def Pad(notes):
    t = Time(3.6)
    sound = np.zeros(len(t))
    for note in notes:
        for detune in (-0.06, 0.05):
            f = Hz(note + detune)
            sound += sum(np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6)) / k ** 2.1 for k in range(1, 7))
    envelope = np.minimum(1, t / 0.5) * np.minimum(1, (3.6 - t) / 1.3)
    return sound * envelope * (0.9 + 0.1 * np.sin(2 * np.pi * 0.8 * t))


def Kick():
    t = Time(0.32)
    return Fade(np.tanh(np.sin(2 * np.pi * (46 * t - 6.5 * np.exp(-t * 28))) * np.exp(-t * 11) * 1.8), 0.001)


def Snare():
    """Brushes, not sticks."""
    t = Time(0.26)
    return Fade(HighPass(rng.normal(size=len(t)), 1500) * np.exp(-t * 19) * 0.5 +
                np.sin(2 * np.pi * 185 * t) * np.exp(-t * 26), 0.003)


def Hat():
    t = Time(0.07)
    return Fade(HighPass(rng.normal(size=len(t)), 7000) * np.exp(-t * 65), 0.001, 0.01)


def Shaker():
    t = Time(0.1)
    return Fade(HighPass(rng.normal(size=len(t)), 5200) * np.sin(np.pi * np.minimum(1, t / 0.1)) ** 2, 0.02, 0.02)


# ---------------------------------------- Everything else

def Sequence(notes, gap, maker, length=2.0):
    sound = np.zeros(int((len(notes) * gap + length) * RATE))
    for i, group in enumerate(notes):
        for note in group if isinstance(group, tuple) else (group,):
            piece = maker(note)
            start = int(i * gap * RATE)
            piece = piece[:len(sound) - start]
            sound[start:start + len(piece)] += piece
    return Fade(sound, 0.001, 0.2)


def Noise(seconds, low, high, decay):
    t = Time(seconds)
    return Fade(HighPass(LowPass(rng.normal(size=len(t)), high), low) * np.exp(-t * decay), 0.002)


def Splat(seed):
    t = Time(0.22)
    f = 150 + seed * 45
    sound = np.sin(2 * np.pi * (f * t + (f / 26) * (1 - np.exp(-t * 26)))) * np.exp(-t * 20)
    return Fade(sound + LowPass(rng.normal(size=len(t)), 1400) * np.exp(-t * 34) * 0.9, 0.001)


def Applause(seconds=6.0):
    sound = np.zeros(int(seconds * RATE))
    clap = Time(0.03)
    for _ in range(2600):
        start = min(rng.exponential(1.9) + rng.uniform(0, 0.5), seconds - 0.1)
        piece = rng.normal(size=len(clap)) * np.exp(-clap * rng.uniform(110, 260)) * rng.uniform(0.2, 1)
        at = int(start * RATE)
        sound[at:at + len(piece)] += piece
    return Fade(HighPass(LowPass(sound, 3800), 500), 0.1, 1.2)


def Slide(start, end, seconds, noise=0.0):
    t = Time(seconds)
    phase = 2 * np.pi * np.cumsum(start * (end / start) ** (t / seconds)) / RATE
    return Fade(np.sin(phase) + 0.4 * np.sin(phase * 2) + noise * rng.normal(size=len(t)), 0.01, seconds * 0.4)


def Gong():
    t = Time(3.4)
    parts = (1, 1.48, 1.93, 2.51, 2.98, 3.7, 4.42)
    sound = sum(np.sin(2 * np.pi * 52 * k * t + k) * np.exp(-t * (0.9 + 0.35 * k)) / k ** 0.6 for k in parts)
    return Room(Fade(sound + Noise(3.4, 40, 700, 4) * 0.8, 0.004, 0.6), 0.4, 1.0)


def Main():
    for row, note in enumerate(SCALE):
        Save(f"harp{row}", Harp(note), 0.62)
        Save(f"drum{row}", Drum(note), 0.75)
        Save(f"bell{row}", Bell(note), 0.40)
        Save(f"horn{row}", Horn(note), 0.48)
    for name, (root, notes) in CHORDS.items():
        Save(f"bass_{name}", Bass(root + 12), 0.62)
        Save(f"bass_{name}_high", Bass(root + 19 if name != "C" else root + 24), 0.5)
        Save(f"pad_{name}", Pad(notes), 0.34)
    Save("kick", Kick(), 0.85)
    Save("snare", Snare(), 0.34)
    Save("hat", Hat(), 0.16)
    Save("shaker", Shaker(), 0.13)

    Save("place", Noise(0.12, 200, 2200, 45) + 0.6 * Slide(320, 190, 0.12), 0.5)
    Save("erase", np.concatenate([Noise(0.09, 900, 5000, 14), Noise(0.09, 900, 5000, 14), Noise(0.13, 900, 5000, 14)]), 0.4)
    Save("upgrade", Sequence([72, 76, 79, 84], 0.06, Harp, 1.0), 0.5)
    Save("hover", Slide(900, 1000, 0.03), 0.10)
    Save("click", Noise(0.05, 800, 5000, 90) + 0.5 * Slide(700, 500, 0.05), 0.35)
    Save("no", Slide(190, 150, 0.16), 0.35)
    Save("accent", Room(HighPass(rng.normal(size=int(0.12 * RATE)), 3500) * np.exp(-Time(0.12) * 24), 0.5, 0.6), 0.34)
    Save("miss", Noise(0.07, 100, 900, 50), 0.4)
    for i in range(3):
        Save(f"splat{i}", Splat(i), 0.34)
    Save("leak", Room(Slide(240, 70, 0.55, 0.12), 0.4), 0.65)
    Save("mute", Slide(420, 130, 0.22), 0.24)
    Save("ready", Sequence([72, 79, 84, 88], 0.05, Bell, 1.4), 0.4)
    Save("fortissimo", Sequence([(48, 60, 64, 67), (55, 67, 72, 76, 79)], 0.16, Horn, 1.0), 0.75)
    Save("wave", Sequence([(60, 64), (67, 72)], 0.13, Horn, 0.9), 0.42)
    Save("clear", Sequence([72, 76, 79, (84, 88)], 0.09, Harp, 1.4), 0.55)
    Save("boss", Gong(), 0.85)
    Save("hold", Bell(43), 0.5)
    Save("applause", Applause(), 0.5)


if __name__ == "__main__":
    Main()
