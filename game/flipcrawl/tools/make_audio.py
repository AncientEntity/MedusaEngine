"""Synthesises every sound in game/flipcrawl/audio. Run from the repo root with a Python that has numpy:
    python game/flipcrawl/tools/make_audio.py [name ...]
Music is rendered onto a circular buffer, so notes ringing past the end land at the start and loops have no seam."""
import os
import sys
import wave

import numpy as np

RATE = 22050
OUT = "game/flipcrawl/audio/"
rng = np.random.default_rng(7)


def Save(name, data, peak):
    data = np.asarray(data, float)
    data = data - data.mean()
    data = data / max(1e-9, np.abs(data).max()) * peak
    with wave.open(OUT + name + ".wav", "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((np.clip(data, -1, 1) * 32767).astype("<i2").tobytes())


# ------------------------------------------------------------------ building blocks
def T(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def Env(n, attack=0.003, decay=None, curve=3.0):
    """Quick attack, exponential fall to silence at the end."""
    t = np.linspace(0, 1, n)
    env = np.exp(-t * curve) * (1 - t) ** 0.6
    a = max(1, int(attack * RATE))
    env[:a] *= np.linspace(0, 1, a)[:n]
    return env


def Sweep(start, end, seconds, shape="square", duty=0.5, curve=1.0):
    t = np.linspace(0, 1, int(seconds * RATE))
    freq = start * (end / start) ** (t ** curve)
    phase = np.cumsum(freq) / RATE
    return Shape(phase, shape, duty)


def Shape(phase, shape, duty=0.5):
    p = phase % 1
    if shape == "square":
        return np.where(p < duty, 1.0, -1.0) * 0.7
    if shape == "tri":
        return 4 * np.abs(p - 0.5) - 1
    if shape == "saw":
        return (2 * p - 1) * 0.7
    return np.sin(phase * 2 * np.pi)


def Low(x, cutoff):
    """One-pole low pass, twice. cutoff may be an array."""
    k = 1 - np.exp(-2 * np.pi * np.broadcast_to(cutoff, x.shape) / RATE)
    for _ in range(2):
        y = np.empty_like(x)
        s = 0.0
        for i in range(len(x)):
            s += (x[i] - s) * k[i]
            y[i] = s
        x = y
    return x


def Noise(seconds, cutoff=8000, high=0):
    x = rng.uniform(-1, 1, int(seconds * RATE))
    y = Low(x, cutoff)
    return y - Low(y, high) if high else y


def Mix(*parts):
    """parts are (start seconds, samples, gain)."""
    n = max(int(s * RATE) + len(x) for s, x, g in parts)
    out = np.zeros(n)
    for s, x, g in parts:
        i = int(s * RATE)
        out[i:i + len(x)] += x * g
    return out


def E(x, curve=3.0, attack=0.003):
    return x * Env(len(x), attack, curve=curve)


def Notes(freqs, step, length, shape="square", duty=0.25, curve=3.0):
    return Mix(*[(i * step, E(Sweep(f, f, length, shape, duty), curve), 1) for i, f in enumerate(freqs)])


def Hz(note):
    """'A4' style names, or midi numbers."""
    if isinstance(note, str):
        names = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
        value = names[note[0]] + 12 * (int(note[-1]) + 1) + note.count("#") - note[1:].count("b")
    else:
        value = note
    return 440 * 2 ** ((value - 69) / 12)


# ------------------------------------------------------------------ sound effects
def Effects():
    fx = {}
    fx["flip"] = (Mix((0, E(Noise(0.07, 5000, 700), 6), 1), (0, E(Sweep(190, 90, 0.07, "tri"), 4), 1.0),
                      (0.004, E(Sweep(2600, 1500, 0.05, "sine"), 6), 0.25)), 0.5)
    fx["turn"] = (Mix((0, E(Sweep(520, 500, 0.05, "tri"), 6), 1), (0.045, E(Sweep(390, 380, 0.07, "tri"), 5), 1)), 0.3)
    fx["launch"] = (Mix((0, E(Sweep(160, 900, 0.28, "square", 0.3), 2), 0.6), (0, E(Noise(0.3, 4000, 300), 3), 0.8)), 0.55)
    fx["wall"] = (Mix((0, E(Sweep(330, 210, 0.05, "tri"), 6), 1), (0, E(Noise(0.02, 6000), 5), 0.3)), 0.32)
    fx["sling"] = (Mix((0, E(Sweep(300, 760, 0.09, "square", 0.25), 4), 0.7), (0, E(Noise(0.05, 7000, 900), 5), 0.6)), 0.42)
    for i, base in enumerate((523, 659, 784, 1047)):
        fx[f"bumper{i}"] = (Mix((0, E(Sweep(base * 1.02, base, 0.22, "sine"), 5), 1),
                                (0, E(Sweep(base * 2.76, base * 2.7, 0.12, "sine"), 6), 0.4),
                                (0, E(Sweep(200, 90, 0.06, "tri"), 5), 0.9)), 0.5)
    fx["hit"] = (Mix((0, E(Noise(0.09, 3500, 200), 5), 1), (0, E(Sweep(240, 90, 0.1, "square", 0.4), 4), 0.7)), 0.55)
    fx["crit"] = (Mix((0, E(Noise(0.14, 6000, 200), 4), 1), (0, E(Sweep(420, 80, 0.18, "square", 0.4), 4), 0.8),
                      (0, E(Sweep(1400, 700, 0.1, "sine"), 5), 0.4)), 0.65)
    for i in range(1, 5):
        k = 2 ** ((i - 1) * 3 / 12)
        fx[f"kill{i}"] = (Mix((0, E(Noise(0.16, 4500, 150), 4), 0.9), (0, E(Sweep(300 * k, 60, 0.16, "square", 0.5), 4), 0.7),
                              (0.03, Notes([440 * k, 660 * k, 880 * k], 0.045, 0.12), 0.35)), 0.6)
    fx["clang"] = (Mix(*[(0, E(Sweep(f, f * 0.99, 0.35, "sine"), 6), g) for f, g in
                         ((830, 1), (1370, 0.7), (2210, 0.6), (3170, 0.3))], (0, E(Noise(0.03, 9000, 2000), 4), 0.8)), 0.5)
    fx["break"] = (Mix((0, E(Noise(0.3, 7000, 900), 4), 1), *[(i * 0.03, E(Sweep(f, f * 0.8, 0.12, "sine"), 5), 0.5)
                                                             for i, f in enumerate((1900, 1400, 2300, 1100))]), 0.55)
    boom = Low(rng.uniform(-1, 1, int(0.7 * RATE)), np.geomspace(5000, 120, int(0.7 * RATE)))
    fx["explode"] = (Mix((0, E(boom, 3), 1.6), (0, E(Sweep(130, 32, 0.6, "sine"), 3), 0.9)), 0.8)
    fx["drain"] = (Mix((0, E(Sweep(420, 70, 0.6, "tri", curve=0.8), 1.5), 1), (0.05, E(Sweep(300, 50, 0.6, "square", 0.2), 2), 0.25)), 0.5)
    fx["hurt"] = (Mix((0, E(Sweep(260, 70, 0.35, "saw"), 3), 0.8), (0, E(Noise(0.2, 2500), 4), 1.0),
                      (0, E(Sweep(90, 40, 0.35, "sine"), 2), 0.8)), 0.75)
    fx["coin"] = (Mix((0, E(Sweep(988, 988, 0.08, "square", 0.25), 2), 0.6), (0.06, E(Sweep(1319, 1319, 0.3, "square", 0.25), 4), 0.6)), 0.35)
    fx["relic"] = (Notes([523, 659, 784, 1047, 1319, 1568], 0.06, 0.4, "square", 0.25, 4), 0.5)
    fx["reveal"] = (Notes([392, 494, 587, 784], 0.08, 0.45, "tri", curve=3), 0.5)
    fx["clear"] = (Notes([392, 523, 659, 784], 0.09, 0.3, "square", 0.25, 3), 0.45)
    fx["heal"] = (Mix((0, Notes([440, 554, 659, 880], 0.07, 0.4, "sine", curve=3), 1), (0.02, Notes([882, 1110, 1320, 1762], 0.07, 0.3, "sine"), 0.3)), 0.5)
    fx["door"] = (Mix((0, E(Noise(0.5, 900, 80), 1.5) * (1 + 0.6 * np.sign(np.sin(T(0.5) * 2 * np.pi * 22))), 1), (0.45, E(Sweep(120, 50, 0.2, "tri"), 4), 0.9)), 0.5)
    fx["enter"] = (Mix((0, E(Sweep(300, 1200, 0.45, "tri", curve=0.7), 1.5), 0.7), (0, E(Noise(0.6, 3000, 400), 2, 0.1), 0.8)), 0.5)
    fx["deny"] = (Notes([196, 156], 0.1, 0.16, "square", 0.5, 2), 0.35)
    fx["nudge"] = (Mix((0, E(Sweep(110, 45, 0.25, "sine"), 3), 1), (0, E(Noise(0.12, 1200), 4), 1.2)), 0.7)
    fx["kickback"] = (Mix((0, E(Sweep(120, 700, 0.2, "square", 0.4), 2), 0.7), (0, E(Noise(0.25, 2500), 3), 1), (0.12, Notes([784, 1047], 0.07, 0.2), 0.5)), 0.6)
    fx["web"] = (Mix((0, E(Noise(0.25, 7000, 1800), 2, 0.05), 0.8), (0, E(Sweep(900, 300, 0.2, "tri"), 3), 0.5)), 0.4)
    fx["tear"] = (E(Noise(0.18, 8000, 1200), 3) * (0.5 + 0.5 * np.abs(np.sin(T(0.18) * 2 * np.pi * 45))), 0.45)
    fx["shoot"] = (Mix((0, E(Sweep(700, 220, 0.12, "tri"), 3), 1), (0, E(Noise(0.1, 6000, 1000), 4), 0.6)), 0.4)
    fx["summon"] = (Mix((0, E(Sweep(110, 220, 0.4, "saw"), 1.5, 0.05), 0.5), (0.05, E(Sweep(165, 330, 0.4, "square", 0.3), 2, 0.05), 0.35), (0, E(Noise(0.4, 1500, 200), 2, 0.1), 0.6)), 0.42)
    fx["hatch"] = (Mix((0, E(Noise(0.06, 5000), 4), 1), (0.09, E(Noise(0.08, 6000), 4), 1), (0.1, E(Sweep(300, 900, 0.15, "square", 0.3), 3), 0.5)), 0.45)
    fx["blink"] = (E(Sweep(1200, 200, 0.3, "sine", curve=0.5), 2) * (0.6 + 0.4 * np.sin(T(0.3) * 2 * np.pi * 30)), 0.45)
    fx["tilt"] = (Mix(*[(i * 0.16, E(Sweep(190, 150, 0.15, "square", 0.5), 1), 0.7) for i in range(4)], (0, E(Sweep(70, 40, 0.8, "sine"), 1), 0.8)), 0.6)
    growl = Shape(np.cumsum(np.linspace(95, 48, int(0.9 * RATE)) * (1 + 0.12 * np.sin(T(0.9) * 2 * np.pi * 27))) / RATE, "saw")
    fx["roar"] = (Mix((0, E(Low(growl, 1400), 1.2, 0.05), 1.5), (0, E(Noise(0.9, 1100, 100), 1.5, 0.05), 1.0)), 0.75)
    fx["bossdie"] = (Mix((0, E(np.resize(boom, int(0.7 * RATE)), 2), 1.4), (0.3, E(boom, 2), 1.2), (0.6, E(boom, 2), 1.6),
                         (0.6, E(Sweep(200, 28, 1.2, "sine"), 1.5), 1), (0.9, Notes([523, 659, 784, 1047, 1319], 0.08, 0.6, "tri"), 0.6)), 0.85)
    fx["zap"] = (E(Noise(0.16, 9000, 1500), 3) * np.sign(np.sin(T(0.16) * 2 * np.pi * 90)), 0.35)
    fx["frost"] = (Notes([1568, 2093, 2637], 0.05, 0.25, "sine", curve=4), 0.35)
    fx["lose"] = (Mix((0, Notes([392, 370, 349, 311], 0.28, 0.6, "tri", curve=2), 1), (1.1, E(Sweep(156, 74, 1.4, "tri"), 1.5), 1), (1.1, E(Sweep(98, 49, 1.4, "square", 0.3), 2), 0.3)), 0.6)
    fx["move"] = (E(Sweep(660, 700, 0.045, "square", 0.25), 4), 0.22)
    fx["select"] = (Notes([660, 990], 0.05, 0.12, "square", 0.25), 0.32)
    fx["back"] = (Notes([660, 440], 0.05, 0.12, "square", 0.25), 0.3)
    fx["pause"] = (Notes([523, 392], 0.08, 0.18, "tri"), 0.4)
    return fx


# ------------------------------------------------------------------ music
class Song:
    def __init__(self, bpm, bars):
        self.step = 60 / bpm / 4                       # A sixteenth
        self.n = int(round(self.step * 16 * bars * RATE))
        self.data = np.zeros(self.n)

    def Add(self, step, samples, gain):
        start = int(round(step * self.step * RATE)) % self.n
        index = (start + np.arange(len(samples))) % self.n
        np.add.at(self.data, index, samples * gain)

    def Note(self, step, note, length, gain, shape="square", duty=0.25, curve=2.0, attack=0.004, vibrato=0, cutoff=None):
        seconds = length * self.step
        t = T(seconds)
        freq = Hz(note) * (1 + vibrato * np.sin(2 * np.pi * 5.2 * t) * np.clip(t * 4 - 0.6, 0, 1))
        x = Shape(np.cumsum(freq) / RATE, shape, duty)
        if cutoff:
            x = Low(x, cutoff)
        self.Add(step, E(x, curve, attack), gain)

    def Pad(self, step, notes, length, gain, cutoff=900):
        t = T(length * self.step)
        n = len(t)
        x = sum(Shape(t * Hz(note) * d, "saw") for note in notes for d in (0.996, 1.004))
        env = np.minimum(1, np.minimum(np.linspace(0, 5, n), np.linspace(5, 0, n)))
        self.Add(step, Low(x, cutoff) * env, gain / len(notes))

    def Echo(self, steps, gain, times=3):
        delay = int(round(steps * self.step * RATE))
        dry = self.data.copy()
        for i in range(1, times + 1):
            self.data += np.roll(dry, delay * i) * gain ** i


_drums = {}


def Drum(kind):
    if not _drums:
        _drums["kick"] = E(Sweep(150, 42, 0.2, "sine", curve=0.5), 3)
        _drums["snare"] = Mix((0, E(Noise(0.15, 7000, 700), 4), 1), (0, E(Sweep(220, 150, 0.08, "tri"), 4), 0.6))
        _drums["hat"] = E(Noise(0.05, 10000, 5000), 5)
        _drums["open"] = E(Noise(0.16, 10000, 5000), 3)
        _drums["tom"] = E(Sweep(170, 80, 0.2, "sine"), 3)
        _drums["clap"] = E(Noise(0.12, 4000, 1100), 4)
    return _drums[kind]


def Pattern(song, bar, text, kind, gain):
    for i, char in enumerate(text):
        if char != ".":
            song.Add(bar * 16 + i, Drum(kind), gain * (1 if char == "x" else 0.55))


def Melody(song, bar, text, gain, **kw):
    """Tokens are note:length in sixteenths, or -:length for a rest."""
    step = bar * 16
    for token in text.split():
        note, length = token.split(":")
        length = float(length)
        if note != "-":
            song.Note(step, note, length * 1.05, gain, **kw)
        step += length


def Dungeon(bpm, chords, bass, tune, arpShape, beat, full, tuneShape="square", bassShape="tri", padCut=700):
    """Shared by all three acts: the calm mix has pad, arpeggio and soft bass, and the full mix adds drums and tune."""
    bars = 16
    main = Song(bpm, bars)
    drums = Song(bpm, bars)
    for bar in range(bars):
        chord = chords[bar % len(chords)]
        main.Pad(bar * 16, chord, 16.5, 0.34 if not full else 0.22, padCut)
        for i, index in enumerate(arpShape):
            if index is not None and (full or i % 2 == 0):
                note = chord[index % len(chord)] + 12 * (index // len(chord)) + 12
                main.Note(bar * 16 + i, note, 2.4, 0.085 if full else 0.075, "square", 0.125, 4)
        root = chord[0] - 12 if chord[0] > 47 else chord[0]
        for i, offset in bass if full else ((0, 0), (10, 0)):
            main.Note(bar * 16 + i, root + offset, 2.6 if full else 5, 0.34, bassShape, 0.5, 1.5)
        if full:
            fill = bar % 8 == 7
            Pattern(drums, bar, beat["kick"], "kick", 0.62)
            Pattern(drums, bar, beat["snare"] if not fill else "....x..x..x.xxxx", "snare", 0.3)
            Pattern(drums, bar, beat["hat"], "hat", 0.2)
            if "tom" in beat:
                Pattern(drums, bar, beat["tom"], "tom", 0.35)
    if full:
        lead = Song(bpm, bars)
        for bar, line in tune:
            Melody(lead, bar, line, 0.17, shape=tuneShape, duty=0.3, curve=1.4, vibrato=0.006)
        lead.Echo(3, 0.35, 2)
        main.data += lead.data
    main.Echo(6, 0.22, 2)
    return main.data + drums.data


def Music():
    # Act 1, D minor: a sneaking march
    a1 = dict(bpm=112, chords=[[50, 53, 57], [50, 53, 57], [46, 50, 53], [48, 52, 55], [50, 53, 57], [43, 46, 50], [45, 49, 52], [45, 49, 52]],
              bass=((0, 0), (3, 0), (6, 12), (8, 0), (11, 0), (14, 7)),
              tune=[(0, "D5:3 F5:3 A5:4 G5:2 F5:2 E5:2"), (1, "F5:6 D5:6 -:4"), (2, "D5:3 F5:3 Bb5:4 A5:2 G5:2 F5:2"), (3, "G5:6 E5:6 -:4"),
                    (4, "A5:3 G5:3 F5:4 E5:2 F5:2 G5:2"), (5, "G5:3 F5:3 D5:6 -:4"), (6, "E5:4 C#5:4 E5:4 G5:4"), (7, "A5:10 -:6"),
                    (8, "D6:3 C6:3 A5:4 F5:6"), (9, "A5:3 G5:3 F5:6 -:4"), (10, "Bb5:3 A5:3 F5:4 D5:6"), (11, "C6:3 Bb5:3 G5:6 -:4"),
                    (12, "A5:2 F5:2 D5:2 F5:2 A5:4 D6:4"), (13, "Bb5:4 G5:4 D5:8"), (14, "C#5:4 E5:4 A5:4 G5:4"), (15, "E5:12 -:4")],
              arpShape=[0, None, 1, 2, None, 1, 0, None, 2, None, 1, 0, None, 2, 1, None],
              beat=dict(kick="x.....x.x.....o.", snare="....x.......x...", hat="x.o.x.o.x.o.x.oo"))
    # Act 2, E phrygian-ish: a swampy groove in the low register
    a2 = dict(bpm=120, chords=[[40, 47, 52, 55], [41, 48, 53, 57], [40, 47, 52, 55], [38, 45, 50, 53], [40, 47, 52, 55], [41, 48, 53, 57], [43, 50, 55, 59], [47, 51, 54, 57]],
              bass=((0, 0), (2, 0), (5, 0), (7, 12), (8, 0), (10, 0), (13, 7), (15, 0)),
              tune=[(0, "E5:2 -:2 B4:2 E5:2 F5:4 E5:4"), (1, "C5:6 A4:6 -:4"), (2, "E5:2 -:2 B4:2 E5:2 G5:4 F5:4"), (3, "D5:10 -:6"),
                    (4, "B5:2 -:2 G5:2 E5:2 B5:4 A5:4"), (5, "A5:3 F5:3 C5:6 -:4"), (6, "D5:4 G5:4 B5:4 G5:4"), (7, "F#5:4 D#5:4 B4:8"),
                    (8, "E5:1 F5:1 E5:2 B4:4 -:8"), (9, "F5:1 G5:1 F5:2 C5:4 -:8"), (10, "E5:1 F5:1 E5:2 G5:4 B5:8"), (11, "A5:4 F5:4 D5:8"),
                    (12, "E5:3 G5:3 B5:4 E6:6"), (13, "C6:3 A5:3 F5:10"), (14, "D6:4 B5:4 G5:4 D5:4"), (15, "D#5:6 F#5:6 A5:4")],
              arpShape=[0, 2, None, 3, 1, None, 2, None, 0, 3, None, 2, 1, None, 3, 2],
              beat=dict(kick="x..x..x...x..x..", snare="....x.......x..o", hat="..x...x...x...x.", tom="..........o..o.."), tuneShape="tri", padCut=600)
    # Act 3, B minor: quick, starry and tense
    a3 = dict(bpm=132, chords=[[47, 50, 54], [43, 47, 50], [50, 54, 57], [45, 49, 52], [47, 50, 54], [43, 47, 50], [40, 43, 47], [42, 46, 49]],
              bass=((0, 0), (2, 0), (4, 12), (6, 0), (8, 0), (10, 0), (12, 12), (14, 7)),
              tune=[(0, "B5:4 F#5:4 D5:4 F#5:4"), (1, "G5:6 B5:6 A5:4"), (2, "F#5:4 A5:4 D6:4 C#6:4"), (3, "C#6:6 A5:6 E5:4"),
                    (4, "B5:4 F#5:4 D6:4 B5:4"), (5, "G5:6 D6:6 B5:4"), (6, "E6:4 B5:4 G5:4 E5:4"), (7, "F#5:6 A#5:6 C#6:4"),
                    (8, "D6:2 C#6:2 B5:4 F#5:8"), (9, "D6:2 B5:2 G5:4 D5:8"), (10, "F#6:2 E6:2 D6:4 A5:8"), (11, "E6:2 C#6:2 A5:4 E5:8"),
                    (12, "B5:2 D6:2 F#6:4 E6:4 D6:4"), (13, "D6:2 B5:2 G5:2 B5:2 D6:8"), (14, "G6:4 E6:4 B5:4 G5:4"), (15, "F#6:8 E6:4 C#6:4")],
              arpShape=[0, 1, 2, 3, 2, 1, 0, 1, 2, 3, 4, 3, 2, 1, 2, 1],
              beat=dict(kick="x...x...x...x...", snare="....x.......x...", hat="x.xxx.xxx.xxx.xx"), padCut=1000)
    for i, act in enumerate((a1, a2, a3), 1):
        yield f"music_act{i}", lambda act=act: Dungeon(full=True, **act), 0.62
        yield f"music_act{i}_calm", lambda act=act: Dungeon(full=False, **act), 0.42

    def Boss():
        # C minor, fast and stamping
        s = Song(150, 16)
        roots = [36, 36, 44, 43, 36, 36, 41, 43]
        thirds = {36: [48, 51, 55], 44: [44, 48, 51], 43: [43, 47, 50], 41: [41, 44, 48]}
        for bar in range(16):
            root = roots[bar % 8]
            for i, offset in enumerate((0, 0, 12, 0, 0, 3, 0, 12, 0, 0, 12, 0, 6, 5, 3, 2)):
                s.Note(bar * 16 + i, root + offset, 1.1, 0.27, "saw", curve=2, cutoff=1500)
            s.Pad(bar * 16, thirds[root], 16.5, 0.25, 1200)
            Pattern(s, bar, "x..xx.x.x..xx.x.", "kick", 0.55)
            Pattern(s, bar, "....x.......x..." if bar % 4 != 3 else "....x..x.x..xxxx", "snare", 0.36)
            Pattern(s, bar, "x.x.x.x.x.x.x.x.", "hat", 0.2)
        lead = Song(150, 16)
        for bar, line in enumerate(("C6:6 G5:2 Eb5:4 G5:4", "C6:2 D6:2 Eb6:4 D6:4 C6:4", "Ab5:6 C6:2 Eb6:8", "D6:4 B5:4 G5:8",
                                    "C6:6 G5:2 Eb5:4 G5:4", "Eb6:2 F6:2 G6:4 F6:4 Eb6:4", "F6:6 C6:2 Ab5:8", "G5:4 B5:4 D6:4 G6:4",
                                    "G6:3 Eb6:3 C6:2 G6:3 Eb6:3 C6:2", "G6:3 Eb6:3 C6:2 F#6:4 G6:4", "Ab6:3 Eb6:3 C6:2 Ab5:8", "G5:2 Ab5:2 B5:2 D6:2 F6:8",
                                    "Eb6:3 C6:3 G5:2 Eb6:3 C6:3 G5:2", "C6:1 D6:1 Eb6:2 G6:4 C7:8", "Ab6:4 F6:4 C6:4 F6:4", "G6:4 F6:4 D6:4 B5:4")):
            Melody(lead, bar, line, 0.17, shape="square", duty=0.4, curve=1.3, vibrato=0.006)
        lead.Echo(3, 0.3, 2)
        return s.data + lead.data
    yield "music_boss", Boss, 0.66

    def Title():
        # F major to D minor music box over a slow pad
        s = Song(92, 16)
        chords = [[50, 53, 57, 60], [46, 50, 53, 57], [53, 57, 60, 64], [48, 52, 55, 59], [50, 53, 57, 60], [43, 46, 50, 53], [45, 49, 52, 55], [45, 49, 52, 55]]
        for bar in range(16):
            chord = chords[bar % 8]
            s.Pad(bar * 16, chord, 16.8, 0.3, 700)
            s.Note(bar * 16, chord[0] - 12, 10, 0.3, "tri", curve=1.5)
            s.Note(bar * 16 + 10, chord[0] - 5, 6, 0.22, "tri", curve=1.5)
            for i, k in enumerate((0, 1, 2, 3, 2, 3, 1, 2)):
                s.Note(bar * 16 + i * 2, chord[k] + 12, 5, 0.09, "sine", curve=4)
            if bar >= 8:
                Pattern(s, bar, "x.......x.....o.", "kick", 0.35)
                Pattern(s, bar, "....o.......o...", "clap", 0.18)
                Pattern(s, bar, "..o...o...o...o.", "hat", 0.12)
        lead = Song(92, 16)
        for bar, line in enumerate(("A5:6 F5:2 D5:8", "F5:4 D5:4 Bb4:8", "C5:4 F5:4 A5:6 G5:2", "G5:8 E5:8", "A5:6 F5:2 D6:8", "Bb5:4 G5:4 D5:8", "C#5:4 E5:4 G5:4 Bb5:4", "A5:12 -:4",
                                    "D6:4 A5:4 F5:4 A5:4", "Bb5:4 F5:4 D5:8", "C6:4 A5:4 F5:4 C5:4", "E5:4 G5:4 C6:8", "D6:4 A5:4 F6:8", "D6:4 Bb5:4 G5:8", "E5:4 A5:4 C#6:4 E6:4", "D6:4 C#6:4 A5:8")):
            Melody(lead, bar, line, 0.2, shape="tri", curve=1.8, vibrato=0.005)
        lead.Echo(3, 0.4, 3)
        return s.data + lead.data
    yield "music_title", Title, 0.6

    def Win():
        # Plays once: a fanfare that settles
        s = Song(120, 10)
        for i, (note, length) in enumerate((("G4", 2), ("C5", 2), ("E5", 2), ("G5", 6), ("E5", 2), ("G5", 10))):
            step = (0, 2, 4, 6, 12, 14)[i]
            for d, g in ((0, 0.25), (-12, 0.15)):
                s.Note(step, 69 + d + round(12 * np.log2(Hz(note) / 440)), length * 1.2, g, "square", 0.4, 1.2, vibrato=0.005)
        for bar, chord in ((0, [48, 52, 55]), (1, [48, 52, 55]), (2, [53, 57, 60]), (3, [55, 59, 62]), (4, [57, 60, 64]), (5, [53, 57, 60]), (6, [55, 59, 62]), (7, [48, 52, 55])):
            s.Pad(bar * 16, chord, 17 if bar < 7 else 28, 0.4, 1300)
            s.Note(bar * 16, chord[0] - 12, 12, 0.35, "tri", curve=1.5)
            if bar < 7:
                Pattern(s, bar, "x..x..x.x..x..x.", "kick", 0.4)
                Pattern(s, bar, "....x.......x.xx", "snare", 0.22)
        for bar, line in ((2, "A5:4 C6:4 F6:4 E6:4"), (3, "D6:6 B5:2 G5:8"), (4, "C6:4 E6:4 A6:4 G6:4"), (5, "F6:6 A5:2 C6:8"), (6, "D6:4 G5:4 B5:4 D6:4"), (7, "C6:20")):
            Melody(s, bar, line, 0.2, shape="square", duty=0.3, curve=1.3, vibrato=0.006)
        n = int(s.n * 0.9)
        return s.data[:n] * np.clip(np.linspace(8, 0, n), 0, 1)
    yield "music_win", Win, 0.62


def Main():
    os.makedirs(OUT, exist_ok=True)
    wanted = sys.argv[1:]
    for name, (data, peak) in Effects().items():
        if not wanted or name in wanted:
            Save(name, data, peak)
    for name, make, peak in Music():
        if not wanted or name in wanted:
            Save(name, make(), peak)
            print(name)


if __name__ == "__main__":
    Main()
