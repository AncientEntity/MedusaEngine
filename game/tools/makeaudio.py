"""Synthesises every sound in game/audio. Needs numpy (the game itself does not).
Run from the repo root: python game/tools/makeaudio.py"""
import os
import wave

import numpy as np

OUT = "game/audio/"
RATE = 22050
rng = np.random.default_rng(9)

NOTES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def Freq(note):
    return 440.0 * 2 ** ((NOTES[note[:-1]] + 12 * (int(note[-1]) + 1) - 69) / 12)


def T(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def Save(name, data, peak=0.85):
    data = np.asarray(data, dtype=float)
    data = data / max(1e-6, np.abs(data).max()) * peak
    with wave.open(OUT + name + ".wav", "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(RATE)
        f.writeframes((data * 32767).astype("<i2").tobytes())


def LowPass(x, cutoff):
    spectrum = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1 / RATE)
    return np.fft.irfft(spectrum / (1 + (freqs / cutoff) ** 4), len(x))


def HighPass(x, cutoff):
    return x - LowPass(x, cutoff)


def Noise(seconds):
    return rng.uniform(-1, 1, int(seconds * RATE))


def Fade(x, attack=0.004, release=0.02):
    a, r = max(1, int(attack * RATE)), max(1, int(release * RATE))
    x = x.copy()
    x[:a] *= np.linspace(0, 1, a)
    x[-r:] *= np.linspace(1, 0, r)
    return x


# ---------------------------------------------------------------- instruments
def MusicBox(freq, seconds=1.8, bright=1.0):
    t = T(seconds)
    y = np.sin(2 * np.pi * freq * t) * np.exp(-t * 3.0)
    y += 0.35 * bright * np.sin(2 * np.pi * freq * 3.01 * t) * np.exp(-t * 7)
    y += 0.22 * bright * np.sin(2 * np.pi * freq * 5.4 * t) * np.exp(-t * 16)
    y += 0.05 * Noise(seconds)[:len(t)] * np.exp(-t * 160)
    return Fade(y, 0.001)


def Pluck(freq, seconds=0.6, dark=2200):
    t = T(seconds)
    y = sum(np.sin(2 * np.pi * freq * k * t) / k ** 1.3 * np.exp(-t * (5 + 2.4 * k)) for k in range(1, 9) if freq * k < 9000)
    return Fade(LowPass(y, dark), 0.002)


def Bass(freq, seconds=0.9):
    t = T(seconds)
    y = np.sin(2 * np.pi * freq * t) + 0.4 * np.sin(4 * np.pi * freq * t) + 0.12 * np.sin(6 * np.pi * freq * t)
    return Fade(y * np.exp(-t * 3.2), 0.006, 0.05)


def Pad(freqs, seconds):
    t = T(seconds)
    y = np.zeros(len(t))
    for f in freqs:
        for detune in (-0.6, 0.0, 0.7):
            phase = 2 * np.pi * (f + detune) * t + rng.uniform(0, 6)
            y += np.sin(phase) + 0.25 * np.sin(2 * phase) + 0.1 * np.sin(3 * phase)
    envelope = np.minimum(1, np.minimum(t / 0.5, (seconds - t) / 0.6))
    return y * np.clip(envelope, 0, 1) * (1 + 0.12 * np.sin(2 * np.pi * 0.8 * t))


def String(freq, seconds=0.26):
    t = T(seconds)
    y = sum(np.sin(2 * np.pi * freq * k * t + 0.4 * np.sin(2 * np.pi * 5.5 * t)) / k for k in range(1, 14) if freq * k < 8000)
    return Fade(LowPass(y, 1700) * np.exp(-t * 6), 0.012, 0.05)


# ---------------------------------------------------------------- the lullaby (3/4, A minor, 32 bars)
BPM = 112
EIGHTH = 60 / BPM / 2
BAR = EIGHTH * 6
CHORDS = {
    "Am": ("A2", ("A3", "C4", "E4")), "F": ("F2", ("A3", "C4", "F4")), "C": ("C3", ("G3", "C4", "E4")),
    "G": ("G2", ("G3", "B3", "D4")), "E": ("E2", ("G#3", "B3", "E4")), "Em": ("E2", ("G3", "B3", "E4")),
}
PROGRESSION = ("Am F C G Am F G E Am F C G F G Am Am "
               "F G Em Am F G C E Am F C G F E Am Am").split()
MELODY = """
E5 - - C5 B4 C5|A4 - - - C5 D5|E5 - - G5 E5 D5|D5 - - - - -|E5 - - C5 B4 C5|A4 - - F5 E5 D5|D5 - - B4 C5 D5|E5 - - - - -|
E5 - - C5 B4 C5|A4 - - - C5 D5|E5 - - G5 E5 C5|D5 - - - - -|C5 - - A4 C5 F5|E5 - D5 - B4 -|A4 - - - - -|- - - E5 F5 G5|
A5 - - G5 F5 E5|G5 - - F5 E5 D5|E5 - - B4 - E5|C5 - - - D5 E5|F5 - - E5 D5 C5|D5 - - G5 F5 D5|E5 - - - G5 -|G#5 - - - E5 -|
E5 - - C5 B4 C5|A4 - - - C5 D5|E5 - - G5 E5 C5|D5 - - - - -|F5 - E5 - C5 -|B4 - D5 - G#4 -|A4 - - - - -|- - - - - -"""
MELODY = [bar.split() for bar in MELODY.replace("\n", "").split("|")]


class Track:
    """Notes that ring past the end wrap to the start, so the loop has no seam."""
    def __init__(self, bars=32):
        self.data = np.zeros(int(bars * BAR * RATE))

    def Add(self, sound, seconds, volume):
        start = int(seconds * RATE)
        indexes = (start + np.arange(len(sound))) % len(self.data)
        np.add.at(self.data, indexes, sound * volume)

    def Echo(self, delay, amount, repeats=3):
        dry = self.data.copy()
        for i in range(1, repeats + 1):
            self.data += np.roll(LowPass(dry, 3200 / i), int(delay * i * RATE)) * amount ** i


def Lullaby():
    calm, busy, boss = Track(), Track(), Track()
    kick = np.sin(2 * np.pi * np.cumsum(50 + 70 * np.exp(-T(0.25) * 40)) / RATE) * np.exp(-T(0.25) * 14)
    shaker = HighPass(Noise(0.07), 5000) * np.exp(-T(0.07) * 60)
    drum = np.sin(2 * np.pi * np.cumsum(62 + 50 * np.exp(-T(0.5) * 25)) / RATE) * np.exp(-T(0.5) * 6)
    tick = HighPass(Noise(0.03), 3000) * np.exp(-T(0.03) * 200)
    for bar, (chord, line) in enumerate(zip(PROGRESSION, MELODY)):
        root, voicing = CHORDS[chord]
        start = bar * BAR
        for i, note in enumerate(line):
            if note != "-":
                human = rng.uniform(0, 0.008)
                calm.Add(MusicBox(Freq(note)), start + i * EIGHTH + human, 0.52 * rng.uniform(0.85, 1))
                if bar >= 16:
                    calm.Add(MusicBox(Freq(note) * 2, 1.0), start + i * EIGHTH + human, 0.10)
        calm.Add(Bass(Freq(root), 1.4), start, 0.42)
        for beat in (2, 4):
            for note in voicing:
                calm.Add(Pluck(Freq(note), 0.7, 1500), start + beat * EIGHTH, 0.085)
        calm.Add(Pad([Freq(n) for n in voicing], BAR + 0.5), start, 0.016)

        arpeggio = [voicing[0], voicing[1], voicing[2], voicing[1], voicing[2], voicing[1]]
        for i, note in enumerate(arpeggio):
            busy.Add(Pluck(Freq(note) * (2 if i % 2 else 1), 0.35, 3000), start + i * EIGHTH, 0.3 if i % 2 == 0 else 0.2)
            busy.Add(shaker, start + i * EIGHTH, 0.32 if i % 2 == 0 else 0.16)
        busy.Add(kick, start, 0.75)
        busy.Add(kick, start + 3 * EIGHTH if bar % 4 == 3 else start + 5 * EIGHTH, 0.35)
        for i in (2, 4):
            busy.Add(Bass(Freq(root) * 2, 0.35), start + i * EIGHTH, 0.22)

        low = Freq(root) if Freq(root) < 100 else Freq(root) / 2
        for i in range(12):
            accent = 1.0 if i % 6 == 0 else 0.62 if i % 2 == 0 else 0.4
            step = low * 2 * (1.0 if i % 6 != 5 else 2 ** (1 / 12))
            boss.Add(String(step), start + i * EIGHTH / 2, 0.3 * accent)
        boss.Add(drum, start, 0.9), boss.Add(drum, start + 3 * EIGHTH, 0.5)
        for i in range(3):
            boss.Add(tick, start + i * 2 * EIGHTH, 0.5)
        if bar % 4 == 0:
            boss.Add(Pad([low * 2, low * 2 * 2 ** (6 / 12)], BAR * 2), start, 0.05)
    calm.Echo(EIGHTH * 3, 0.32)
    busy.Echo(EIGHTH * 1.5, 0.2, 2)
    Save("music_calm", calm.data, 0.75), Save("music_busy", busy.data, 0.6), Save("music_boss", boss.data, 0.7)


# ---------------------------------------------------------------- effects
def Mix(*parts):
    """parts: (sound, start seconds, volume)"""
    out = np.zeros(max(int(s * RATE) + len(x) for x, s, v in parts))
    for x, s, v in parts:
        out[int(s * RATE):int(s * RATE) + len(x)] += x * v
    return out


def Meow(start, peak, end, seconds, open_=1.0, rasp=0.0):
    """A buzzy source through two moving formants: m-ee-ow."""
    t = T(seconds)
    k = t / seconds
    pitch = np.interp(k, [0, 0.3, 0.6, 1], [start, peak, peak * 0.92, end]) * (1 + 0.012 * np.sin(2 * np.pi * 7 * t))
    phase = 2 * np.pi * np.cumsum(pitch) / RATE
    f1 = np.interp(k, [0, 0.3, 0.65, 1], [350, 750, 950 * open_, 420])
    f2 = np.interp(k, [0, 0.3, 0.65, 1], [1100, 2300, 1500, 850])
    y = np.zeros(len(t))
    for n in range(1, 22):
        f = pitch * n
        gain = np.exp(-((f - f1) / 260) ** 2) + 0.7 * np.exp(-((f - f2) / 380) ** 2) + 0.05
        y += np.sin(phase * n) * gain * (f < 9000)
    if rasp:
        y *= 1 + rasp * np.sign(np.sin(2 * np.pi * 63 * t))
        y += rasp * 2.2 * HighPass(Noise(seconds)[:len(t)], 2500)
    return Fade(y * np.sin(np.pi * np.clip(k, 0, 1)) ** 0.5, 0.03, 0.08)


def Sweep(a, b, seconds, curve=1.0):
    k = np.linspace(0, 1, int(seconds * RATE)) ** curve
    return np.sin(2 * np.pi * np.cumsum(a + (b - a) * k) / RATE)


def Effects():
    scale = ["A4", "C5", "D5", "E5", "G5", "A5", "C6", "D6", "E6"]
    zip_ = HighPass(Noise(0.16), 1800) * np.linspace(0.1, 1, int(0.16 * RATE)) * (np.sin(2 * np.pi * 70 * T(0.16)) > 0)
    # stitch1 to stitch9: the more you catch in one loop, the longer the run of notes.
    for size in range(1, 10):
        parts = [(zip_, 0, 0.35)]
        for i in range(size):
            parts.append((MusicBox(Freq(scale[i]), 0.9), 0.07 + i * 0.055, 0.6))
        last = 0.07 + (size - 1) * 0.055
        parts.append((Pluck(Freq(scale[size - 1]) / 2, 0.5), last, 0.5))
        Save(f"stitch{size}", Mix(*parts), 0.7)
    empty = Mix((zip_, 0, 0.5), (Pluck(330, 0.25), 0.06, 0.5))
    Save("empty", empty, 0.4)

    Save("snip", Mix((HighPass(Noise(0.04), 3500) * np.exp(-T(0.04) * 90), 0, 1), (HighPass(Noise(0.09), 2500) * np.exp(-T(0.09) * 60), 0.07, 1),
                     (Sweep(3200, 2100, 0.12) * np.exp(-T(0.12) * 40), 0.07, 0.5)), 0.6)
    t = T(0.45)
    Save("snag", Mix((np.sin(2 * np.pi * np.cumsum(180 + 90 * np.sin(2 * np.pi * 17 * t) * np.exp(-t * 6)) / RATE) * np.exp(-t * 7), 0, 1),
                     (LowPass(Noise(0.08), 1200) * np.exp(-T(0.08) * 40), 0, 1.6)), 0.6)
    t = T(0.22)
    Save("dash", LowPass(Noise(0.22), 2600) * np.sin(np.pi * t / 0.22) ** 2 + 0.25 * Sweep(500, 1300, 0.22) * np.sin(np.pi * t / 0.22), 0.45)
    Save("hurt", Mix((Meow(420, 880, 360, 0.5, 1.2, 0.35), 0.03, 1), (LowPass(Noise(0.12), 500) * np.exp(-T(0.12) * 30), 0, 9)), 0.8)
    Save("meow", Meow(480, 760, 430, 0.62), 0.55)
    t = T(1.1)
    purr = LowPass(Noise(1.1), 420) * (0.5 + 0.5 * np.sin(2 * np.pi * 25 * t)) ** 2 * np.sin(np.pi * t / 1.1)
    Save("tuck", Mix((LowPass(Noise(0.25), 700) * np.sin(np.pi * T(0.25) / 0.25), 0, 2.5), (purr, 0.1, 4), (MusicBox(Freq("F5")), 0.05, 0.5), (MusicBox(Freq("C6")), 0.16, 0.5)), 0.6)
    Save("block", Mix((LowPass(Noise(0.2), 600) * np.exp(-T(0.2) * 18), 0, 4), (Pluck(196, 0.4), 0, 0.8)), 0.6)
    Save("heal", Mix(*[(MusicBox(Freq(n), 1.0), i * 0.08, 0.6) for i, n in enumerate(("C5", "E5", "G5", "C6"))], (Meow(520, 700, 560, 0.3), 0.1, 0.12)), 0.6)
    bell = sum(np.sin(2 * np.pi * 196 * r * T(2.6)) * np.exp(-T(2.6) * d) * v for r, d, v in
               ((0.5, 1.2, 0.5), (1, 1.4, 1), (1.19, 1.8, 0.5), (1.5, 2.2, 0.3), (2, 2.6, 0.5), (2.74, 4, 0.3), (4.07, 6, 0.2)))
    Save("bell", Fade(bell, 0.002, 0.2), 0.6)
    Save("select", Mix((Pluck(523, 0.25), 0, 1), (Pluck(784, 0.3), 0.06, 1)), 0.45)
    Save("hover", Pluck(659, 0.12), 0.25)
    t = T(0.3)
    Save("bark", LowPass((np.sign(np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, .06, .3], [240, 420, 130])) / RATE)) + Noise(0.3) * 0.7) * np.exp(-t * 14), 1300), 0.65)
    Save("spray", HighPass(Noise(0.22), 2600) * np.exp(-T(0.22) * 14), 0.4)
    Save("pop", Mix((Sweep(300, 900, 0.07) * np.exp(-T(0.07) * 25), 0, 1), (Noise(0.02) * 0.4, 0, 1)), 0.4)
    Save("quack", LowPass(np.sign(Sweep(420, 300, 0.16)) * np.exp(-T(0.16) * 9) * (1 + 0.6 * np.sin(2 * np.pi * 90 * T(0.16))), 1900), 0.35)
    t = T(1.5)
    motor = sum(np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, 0.5, 1.5], [40, 120, 128]) * k) / RATE) / k for k in range(1, 12))
    Save("vacuum", Fade((LowPass(motor, 1500) + LowPass(Noise(1.5), 2400) * 1.2) * np.interp(t, [0, 0.4, 1.1, 1.5], [0.2, 1, 1, 0]), 0.05, 0.3), 0.55)
    t = T(1.4)
    Save("roar", Fade(LowPass(sum(np.sin(2 * np.pi * (55 + 0.7 * k) * k * t) for k in range(1, 6)) * np.exp(-t * 2) + Noise(1.4) * 2 * np.exp(-t * 3), 700), 0.01, 0.2), 0.75)
    run = ["A4", "C5", "E5", "A5", "C6", "E6", "A6", "C7", "E7"]
    Save("savesnine", Mix(*[(MusicBox(Freq(n), 1.8), i * 0.07, 0.6) for i, n in enumerate(run)],
                          *[(Bass(Freq(n), 1.6), 0.62, 0.5) for n in ("A2", "E3", "A3")],
                          (HighPass(Noise(1.2), 4000) * np.exp(-T(1.2) * 4), 0.62, 0.25)), 0.85)
    win = [("C5", 0), ("E5", 1), ("G5", 2), ("C6", 3), ("B5", 5), ("G5", 6), ("A5", 7), ("C6", 8), ("E6", 9), ("C6", 12)]
    Save("win", Mix(*[(MusicBox(Freq(n), 2.2), i * 0.19, 0.6) for n, i in win],
                    *[(Bass(Freq(n), 1.8), i * 0.19, 0.5) for n, i in (("C3", 0), ("F3", 3), ("G3", 6), ("C3", 9), ("C3", 12))],
                    (Pad([Freq(n) for n in ("C4", "E4", "G4")], 4.2), 0, 0.03)), 0.8)
    lose = [("E5", 0), ("D#5", 2), ("D5", 4), ("C#5", 6)]
    Save("lose", Mix(*[(MusicBox(Freq(n), 1.6), i * 0.16, 0.6) for n, i in lose], (Meow(400, 640, 300, 0.9), 1.5, 0.35)), 0.7)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    Lullaby()
    Effects()
    print(sorted(os.listdir(OUT)))
