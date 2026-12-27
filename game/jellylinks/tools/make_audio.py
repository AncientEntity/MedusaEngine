"""Synthesizes all of the music and sound effects into game/jellylinks/audio. Needs numpy and soundfile.

    python game/jellylinks/tools/make_audio.py [name ...]
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
import soundfile

AUDIO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "audio")
RATE = 44100
TAU = np.pi * 2
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def Pitch(name):
    semitone = NAMES[name[0]] + name.count("#") - name.count("b")
    return 440.0 * 2 ** ((semitone + 12 * (int(name[-1]) + 1) - 69) / 12)


def Time(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def Envelope(t, length, attack=0.005, release=0.08):
    return np.clip(t / attack, 0, 1) * np.clip((length + release - t) / release, 0, 1)


def LowPass(x, cutoff):
    """Smooths with a window, which is quick and good enough for soft sounds."""
    width = max(1, int(RATE / cutoff / 2))
    if width < 2:
        return x
    kernel = np.hanning(width + 2)[1:-1]
    return np.convolve(x, kernel / kernel.sum(), "same")


def Noise(count, seed=1):
    return np.random.default_rng(seed).uniform(-1, 1, count)


# ---------------------------------------------------------------- Instruments
def Marimba(f, length):
    t = Time(min(length + 0.5, 1.4))
    return (np.sin(TAU * f * t) * np.exp(-t * 5) + 0.35 * np.sin(TAU * f * 3.93 * t) * np.exp(-t * 18)
            + 0.12 * np.sin(TAU * f * 9.2 * t) * np.exp(-t * 40)) * np.clip(t / 0.002, 0, 1)


def Bell(f, length):
    t = Time(length + 1.6)
    return (np.sin(TAU * f * t + 1.6 * np.exp(-t * 4) * np.sin(TAU * f * 3.5 * t)) * np.exp(-t * 2.4)
            + 0.3 * np.sin(TAU * f * 2.003 * t) * np.exp(-t * 3.5)) * np.clip(t / 0.003, 0, 1) * 0.8


def Lead(f, length):
    t = Time(length + 0.1)
    vibrato = 0.006 * np.sin(TAU * 5.4 * t) * np.clip((t - 0.15) * 5, 0, 1)
    phase = TAU * np.cumsum(f * (1 + vibrato)) / RATE
    wave = sum(np.sin(phase * n) / n ** 1.5 for n in (1, 2, 3, 5))
    return wave * Envelope(t, length, 0.015, 0.09) * (0.65 + 0.35 * np.exp(-t * 5)) * 0.62


def Flute(f, length):
    t = Time(length + 0.2)
    phase = TAU * np.cumsum(f * (1 + 0.005 * np.sin(TAU * 4.6 * t))) / RATE
    breath = LowPass(Noise(len(t), 3), 2500) * 0.05
    return (np.sin(phase) + 0.18 * np.sin(phase * 2) + 0.06 * np.sin(phase * 3) + breath) * Envelope(t, length, 0.05, 0.18) * 0.8


def Square(f, length):
    t = Time(length + 0.05)
    phase = TAU * f * t
    wave = sum(np.sin(phase * n) / n for n in (1, 3, 5, 7) if f * n < 12000)
    return wave * Envelope(t, length, 0.004, 0.05) * (0.45 + 0.55 * np.exp(-t * 7)) * 0.6


def Bass(f, length):
    t = Time(length + 0.08)
    wave = np.sin(TAU * f * t) + 0.45 * np.sin(TAU * f * 2 * t) * np.exp(-t * 6) + 0.2 * np.sin(TAU * f * 3 * t) * np.exp(-t * 9)
    return wave * Envelope(t, length, 0.006, 0.07) * (0.6 + 0.4 * np.exp(-t * 4))


def Pad(f, length):
    t = Time(length + 0.5)
    wave = sum(np.sin(TAU * f * detune * t + i) + 0.3 * np.sin(TAU * f * 2 * detune * t) for i, detune in enumerate((0.996, 1.0, 1.005)))
    return wave / 3 * Envelope(t, length, 0.25, 0.5)


def Kick():
    t = Time(0.28)
    return np.sin(TAU * (48 * t + 16 * (1 - np.exp(-t * 30)) / 3)) * np.exp(-t * 13) * 1.1


def Snare():
    t = Time(0.2)
    return (Noise(len(t), 5) * np.exp(-t * 24) * 0.55 + np.sin(TAU * 190 * t) * np.exp(-t * 28) * 0.5) * 0.8


def Hat(openHat=False):
    t = Time(0.18 if openHat else 0.06)
    noise = Noise(len(t), 7)
    return (noise - LowPass(noise, 6000)) * np.exp(-t * (18 if openHat else 70)) * 0.5


def Shaker():
    t = Time(0.09)
    noise = Noise(len(t), 9)
    return (noise - LowPass(noise, 5000)) * np.sin(np.pi * t / 0.09) ** 2 * 0.35


def Wood():
    t = Time(0.09)
    return np.sin(TAU * 830 * t) * np.exp(-t * 60) * 0.7


# ---------------------------------------------------------------- Sequencing
class Song:
    def __init__(self, bpm, beats):
        self.beat = 60 / bpm
        self.length = int(beats * self.beat * RATE)
        self.left, self.right = np.zeros(self.length), np.zeros(self.length)

    def Add(self, sound, beat, volume=1.0, pan=0.0):
        """Anything past the end wraps to the start, so the song loops without a gap."""
        index = (int(beat * self.beat * RATE) + np.arange(len(sound))) % self.length
        self.left[index] += sound * volume * np.sqrt((1 - pan) / 2) * 1.2
        self.right[index] += sound * volume * np.sqrt((1 + pan) / 2) * 1.2

    def Melody(self, notes, instrument, start=0.0, volume=0.3, pan=0.0, step=0.5, transpose=1.0, gate=0.92):
        """notes is "E5.2 G5.1 r.1": a note name, then its length in steps."""
        beat = start
        for token in notes.replace("|", " ").split():
            name, length = token.split(".")
            length = float(length) * step
            if name != "r":
                self.Add(instrument(Pitch(name) * transpose, length * self.beat * gate), beat, volume, pan)
            beat += length
        return beat

    def Drums(self, pattern, sound, start, bars, volume, pan=0.0, beatsPerBar=4):
        """pattern is one bar of steps, where x is a hit and o is a soft one."""
        for bar in range(bars):
            for i, mark in enumerate(pattern):
                if mark != ".":
                    self.Add(sound, start + (bar + i / len(pattern)) * beatsPerBar, volume * (1 if mark == "x" else 0.45), pan)

    def Finish(self, echo=0.22, echoBeats=0.75, level=0.8):
        delay = int(echoBeats * self.beat * RATE)
        left = self.left + echo * np.roll(self.right, delay) + echo * 0.45 * np.roll(self.left, delay * 2)
        right = self.right + echo * np.roll(self.left, delay) + echo * 0.45 * np.roll(self.right, delay * 2)
        mix = np.stack([left, right], 1)
        mix = np.tanh(mix / np.abs(mix).max() * 1.35)
        return mix / np.abs(mix).max() * level


CHORDS = {
    "C": "C3 E4 G4 C5", "Am": "A2 E4 A4 C5", "F": "F2 F4 A4 C5", "G": "G2 D4 G4 B4", "Em": "E2 E4 G4 B4", "Dm": "D3 F4 A4 D5",
    "Bb": "A#2 F4 A#4 D5", "Gm": "G2 G4 A#4 D5", "C7": "C3 E4 G4 A#4", "A7": "A2 E4 G4 C#5", "D": "D3 F#4 A4 D5", "Bm": "B2 D4 F#4 B4",
    "E": "E2 E4 G#4 B4", "Fmaj": "F2 E4 A4 C5", "A": "A2 E4 A4 C#5",
}


def Title():
    song = Song(108, 64)
    chords = "C Am F G C Em F G  F C Dm Am F G C G".split()
    for bar, name in enumerate(chords):
        root, *notes = CHORDS[name].split()
        song.Melody(f"{root}.3 {root}.1 r.2 {root}.2", Bass, bar * 4, 0.42)
        for i, pick in enumerate((0, 1, 2, 1, 0, 2, 1, 2)):
            song.Add(Marimba(Pitch(notes[pick]), 0.3), bar * 4 + i * 0.5, 0.15, 0.4 if i % 2 else -0.4)
        for note in notes:
            song.Add(Pad(Pitch(note) / 2, 4 * song.beat), bar * 4, 0.06)
    song.Melody("E5.2 G5.1 E5.1 C5.2 D5.2 | C5.3 A4.1 C5.4 | A4.2 C5.1 A4.1 F4.2 A4.2 | B4.2 D5.2 G4.4 |"
                "E5.2 G5.1 E5.1 C6.2 B5.2 | G5.3 E5.1 G5.4 | A5.2 G5.1 F5.1 E5.2 D5.2 | G5.2 F5.1 E5.1 D5.4", Bell, 0, 0.27)
    song.Melody("C5.2 F5.2 A5.3 G5.1 | G5.2 E5.2 C5.4 | D5.2 F5.2 A5.2 F5.2 | E5.6 C5.2 |"
                "A5.2 C6.1 A5.1 F5.2 G5.1 A5.1 | B5.2 G5.2 D5.2 G5.2 | C6.3 B5.1 G5.2 E5.2 | D5.4 G5.4", Flute, 32, 0.27)
    song.Drums("x..o..x.", Kick(), 0, 16, 0.42)
    song.Drums("..x...x.", Wood(), 0, 16, 0.16, 0.3)
    song.Drums("oxoxoxox", Shaker(), 0, 16, 0.22, -0.3)
    return song.Finish()


def CoralSong():
    song = Song(124, 64)
    chords = "F F Bb C7 F Dm Gm C7  Bb F Gm Dm Bb C7 F C7".split()
    for bar, name in enumerate(chords):
        root, *notes = CHORDS[name].split()
        song.Melody(f"{root}.3 {root}.3 {root}.2", Bass, bar * 4, 0.44)
        for step in (1, 3, 4, 6, 7):
            for i, note in enumerate(notes):
                song.Add(Marimba(Pitch(note), 0.15), bar * 4 + step * 0.5, 0.085, 0.35 - i * 0.2)
    song.Melody("C5.1 F5.1 A5.2 G5.1 F5.2 A5.1 | r.1 F5.2 C5.1 D5.2 C5.2 | D5.1 F5.1 A#5.2 A5.1 G5.2 F5.1 | G5.3 E5.1 C5.4 |"
                "C5.1 F5.1 A5.2 C6.1 A5.2 F5.1 | r.1 A5.2 F5.1 D5.2 F5.2 | G5.2 A#5.1 G5.1 D5.2 G5.2 | E5.2 G5.2 C5.4", Lead, 0, 0.22, 0.1)
    song.Melody("D6.2 A#5.1 F5.1 A#5.2 D6.2 | C6.3 A5.1 F5.4 | A#5.2 G5.1 D5.1 G5.2 A#5.2 | A5.3 F5.1 D5.4 |"
                "F5.1 A#5.2 F5.1 D6.2 A#5.2 | C6.2 A#5.1 G5.1 E5.2 G5.2 | F5.1 A5.2 C6.1 F6.2 C6.2 | A#5.1 A5.1 G5.1 E5.1 C5.4", Marimba, 32, 0.42, -0.1)
    song.Melody("A5.4 G5.4 | F5.4 r.4 | G5.4 A#5.4 | A5.4 r.4 | D6.4 A#5.4 | G5.4 E5.4 | F5.8 | r.8", Flute, 32, 0.1, 0.4)
    song.Drums("x...x...", Kick(), 0, 16, 0.45)
    song.Drums("...x..x...x.x...", Wood(), 0, 16, 0.2, -0.4)
    song.Drums("o.xoo.xoo.xoo.xo", Shaker(), 0, 16, 0.3, 0.3)
    song.Drums("....x.......x...", Snare(), 32, 8, 0.16)
    return song.Finish(0.18)


def GlacierSong():
    song = Song(96, 64)
    chords = "Am Fmaj C G Am Fmaj Dm E  Fmaj G Em Am Dm Fmaj E E".split()
    for bar, name in enumerate(chords):
        root, *notes = CHORDS[name].split()
        song.Melody(f"{root}.4 r.1 {root}.3", Bass, bar * 4, 0.36)
        for i in range(8):
            song.Add(Bell(Pitch(notes[(i * 2) % 3]) * (2 if i % 4 == 3 else 1), 0.2), bar * 4 + i * 0.5, 0.085, np.sin(i * 1.6) * 0.6)
        for i, note in enumerate(notes):
            song.Add(Pad(Pitch(note), 4 * song.beat), bar * 4, 0.085, -0.5 + i * 0.5)
    song.Melody("E5.4 A5.3 B5.1 | C6.4 A5.4 | G5.3 E5.1 G5.2 C6.2 | B5.6 r.2 | E5.4 A5.3 B5.1 | C6.3 D6.1 E6.4 | D6.2 C6.2 A5.2 F5.2 | G#5.6 r.2", Flute, 0, 0.25)
    song.Melody("A5.2 C6.2 E6.4 | D6.3 B5.1 G5.4 | G5.2 B5.2 E6.2 D6.2 | C6.6 r.2 | F5.2 A5.2 D6.3 C6.1 | A5.2 C6.2 E6.4 | D6.2 B5.2 G#5.2 E5.2 | B5.4 E5.4", Bell, 32, 0.24)
    song.Drums("x.....o.", Kick(), 0, 16, 0.36)
    song.Drums("....x...", Snare(), 16, 12, 0.14)
    song.Drums("..o.x.o.", Hat(), 0, 16, 0.2, 0.3)
    return song.Finish(0.34, 1.5)


def EmberSong():
    song = Song(142, 96)
    chords = "Dm Dm Bb C Dm Dm Gm A7  Dm Bb C Dm Gm Dm A7 A7  Bb C Dm Dm Gm Bb A7 A7".split()
    for bar, name in enumerate(chords):
        root, *notes = CHORDS[name].split()
        song.Melody(f"{root}.1 " * 3 + f"{root}.1 {root}.1 {root}.1 {root}.1 {root}.1", Bass, bar * 4, 0.42, gate=0.6)
        for step in (0, 3, 6):
            for i, note in enumerate(notes):
                song.Add(Square(Pitch(note), 0.12), bar * 4 + step * 0.5, 0.06, -0.4 + i * 0.4)
    first = ("D5.2 F5.1 A5.1 G5.1 F5.1 E5.1 F5.1 | D5.3 A4.1 D5.4 | A#4.2 D5.1 F5.1 A#5.2 A5.1 G5.1 | G5.3 E5.1 C5.4 |"
             "D5.2 F5.1 A5.1 G5.1 F5.1 E5.1 F5.1 | A5.3 D6.1 A5.4 | A#5.1 A5.1 G5.2 D5.2 G5.2 | A5.2 G5.1 E5.1 C#5.4")
    song.Melody(first, Lead, 0, 0.23)
    song.Melody("D6.3 A5.1 F5.2 A5.2 | A#5.3 F5.1 D5.4 | C6.3 G5.1 E5.2 G5.2 | A5.6 r.2 | A#5.2 G5.2 D6.2 A#5.2 | A5.2 F5.2 D5.4 | C#5.1 E5.1 G5.1 A5.1 A#5.2 A5.2 | E5.4 A5.4", Square, 32, 0.24)
    song.Melody("F5.2 A#5.2 D6.4 | E5.2 G5.2 C6.4 | F5.1 A5.1 D6.2 C6.1 A5.1 F5.2 | D5.6 r.2 | G5.2 A#5.2 D6.2 G6.2 | F6.2 D6.2 A#5.4 | A5.1 A#5.1 A5.1 G5.1 E5.2 C#5.2 | A4.2 C#5.2 E5.2 A5.2", Lead, 64, 0.23)
    song.Drums("x.o.x...x.o.x.o.", Kick(), 0, 24, 0.5)
    song.Drums("....x.......x..o", Snare(), 0, 24, 0.3)
    song.Drums("x.o.x.o.x.o.x.ox", Hat(), 0, 24, 0.26, 0.25)
    song.Drums("..............x.", Hat(True), 0, 24, 0.2, -0.25)
    return song.Finish(0.14)


def Jingle(bpm, beats, parts, tail=1.0):
    song = Song(bpm, beats + tail * bpm / 60)
    for notes, instrument, volume in parts:
        song.Melody(notes, instrument, 0, volume)
    return song.Finish(0.18, 0.5)


def ClearJingle():
    return Jingle(150, 8, [("G5.1 C6.1 E6.1 G6.2 E6.1 G6.4", Bell, 0.4), ("C5.1 E5.1 G5.1 C6.2 G5.1 E6.4", Lead, 0.22), ("C3.3 G3.3 C3.4", Bass, 0.5)])


def FanfareJingle():
    return Jingle(132, 16, [("G5.1 G5.1 G5.1 C6.3 r.1 G5.1 | A5.2 F5.2 A5.2 C6.2 | B5.1 G5.1 B5.1 D6.3 G5.2 | C6.8", Lead, 0.27),
                            ("E5.1 E5.1 E5.1 E5.3 r.2 | F5.2 C5.2 F5.2 A5.2 | G5.1 D5.1 G5.1 B5.3 F5.2 | E6.8", Bell, 0.26),
                            ("C3.3 C3.3 G2.2 | F2.4 F2.4 | G2.4 G2.4 | C3.2 G2.2 C3.4", Bass, 0.5)], 1.5)


def GameOverJingle():
    return Jingle(92, 8, [("E5.2 D5.2 C5.2 A4.2 | G4.3 F4.1 E4.4", Flute, 0.4), ("A2.4 F2.4 | G2.4 C3.4", Bass, 0.45), ("C4.4 A3.4 | B3.4 G3.4", Pad, 0.25)], 1.2)


# ---------------------------------------------------------------- Sound effects
def Sweep(start, end, length, decay=6.0, curve=1.0, harmonics=((1, 1.0),)):
    t = Time(length)
    f = start + (end - start) * (t / length) ** curve
    phase = TAU * np.cumsum(f) / RATE
    return sum(np.sin(phase * n) * a for n, a in harmonics) * np.exp(-t * decay) * np.clip(t / 0.003, 0, 1) * np.clip((length - t) / 0.01, 0, 1)


def Whoosh(length, low, high, seed=2, decay=4):
    t = Time(length)
    noise = Noise(len(t), seed)
    return (LowPass(noise, high) - LowPass(noise, low)) * np.sin(np.pi * np.clip(t / length, 0, 1) ** 0.5) * np.exp(-t * decay) * 2.5


def Mix(length, *layers):
    out = np.zeros(int(length * RATE))
    for sound, start, volume in layers:
        index = int(start * RATE)
        sound = sound[:max(0, len(out) - index)]
        out[index:index + len(sound)] += sound * volume
    return out


def Notes(names, gap, instrument=Bell, length=0.15, volume=0.5, tail=0.5):
    names = names.split()
    return Mix(len(names) * gap + tail, *[(instrument(Pitch(n), length), i * gap, volume) for i, n in enumerate(names)])


EFFECTS = {
    "ui_move": lambda: Marimba(Pitch("E5"), 0.05)[:int(0.16 * RATE)] * 0.5,
    "ui_select": lambda: Notes("C6 G6", 0.06, Marimba, 0.1, 0.55, 0.3),
    "ui_back": lambda: Notes("G5 C5", 0.06, Marimba, 0.1, 0.5, 0.3),
    "ui_deny": lambda: Notes("D#4 D4", 0.09, Square, 0.07, 0.4, 0.15),
    "aim": lambda: Wood()[:int(0.05 * RATE)] * 0.35,
    "loft": lambda: Sweep(420, 760, 0.1, 14, harmonics=((1, 1), (2, 0.3))) * 0.5,
    "charge": lambda: Sweep(260, 520, 0.16, 6, harmonics=((1, 1), (3, 0.2))) * 0.5,
    "shot": lambda: Mix(0.4, (Wood(), 0, 0.9), (Whoosh(0.35, 500, 3500), 0, 0.5), (Sweep(300, 700, 0.18, 12), 0, 0.5)),
    "shot_big": lambda: Mix(0.6, (Kick(), 0, 0.7), (Wood(), 0, 0.8), (Whoosh(0.55, 400, 5000), 0, 0.8), (Sweep(260, 980, 0.3, 7), 0, 0.5)),
    "bounce": lambda: Sweep(330, 170, 0.14, 18, harmonics=((1, 1), (2, 0.25))) * 0.8,
    "perfect": lambda: Mix(0.6, (Sweep(300, 900, 0.16, 8), 0, 0.5), (Bell(Pitch("E6"), 0.1), 0.02, 0.4), (Bell(Pitch("B6"), 0.1), 0.08, 0.35)),
    "wall": lambda: Mix(0.16, (Wood(), 0, 0.7), (Sweep(240, 130, 0.12, 24), 0, 0.7)),
    "bumper": lambda: Mix(0.45, (Sweep(220, 640, 0.32, 8, 0.4, ((1, 1), (2, 0.5), (3, 0.2))), 0, 0.6), (Marimba(Pitch("A5"), 0.1), 0.02, 0.4)),
    "defeat": lambda: Mix(0.6, (Sweep(900, 180, 0.18, 9, 0.6), 0, 0.5), (Whoosh(0.2, 900, 7000, 4), 0, 0.5), (Marimba(Pitch("C6"), 0.1), 0.07, 0.4), (Marimba(Pitch("G6"), 0.1), 0.14, 0.4)),
    "holeopen": lambda: Notes("C5 E5 G5 B5 D6 G6", 0.07, Bell, 0.2, 0.38, 1.0),
    "sunk": lambda: Mix(0.9, *[(Sweep(700 - i * 90, 340 - i * 40, 0.1, 10), i * 0.075, 0.55) for i in range(5)], (Bell(Pitch("C6"), 0.3), 0.4, 0.4)),
    "pearl": lambda: Notes("B5 E6", 0.07, Bell, 0.1, 0.45, 0.6),
    "power_get": lambda: Notes("F5 A5 C6 F6", 0.055, Square, 0.06, 0.34, 0.35),
    "spike": lambda: Mix(0.35, (Sweep(1500, 500, 0.08, 20, harmonics=((1, 1), (2.76, 0.6))), 0, 0.5), (Snare(), 0.03, 0.4)),
    "puff": lambda: Mix(0.7, (Whoosh(0.65, 300, 2500, 6, 2), 0, 0.7), (Sweep(280, 760, 0.45, 4, 0.6), 0, 0.35)),
    "dash": lambda: Mix(0.6, (Sweep(180, 1500, 0.35, 5, 1.6, ((1, 0.6), (2, 0.4), (3, 0.3), (5, 0.2))), 0, 0.45), (Whoosh(0.5, 900, 9000, 8), 0, 0.6)),
    "anchor": lambda: Sweep(900, 120, 0.4, 3, 0.7, ((1, 1), (1.5, 0.3))) * 0.6,
    "slam": lambda: Mix(0.6, (Kick(), 0, 1.0), (Snare(), 0, 0.5), (Sweep(120, 45, 0.5, 7), 0, 0.7), (Sweep(640, 600, 0.4, 9, harmonics=((1, 1), (2.7, 0.6))), 0, 0.25)),
    "whirl": lambda: Mix(0.9, *[(Sweep(420 + i * 60, 760 + i * 60, 0.14, 8), i * 0.09, 0.4) for i in range(6)], (Whoosh(0.8, 500, 3500, 12, 1.5), 0, 0.5)),
    "spring": lambda: Mix(0.5, (Sweep(180, 1100, 0.32, 6, 0.7, ((1, 1), (2, 0.4))), 0, 0.6)),
    "boost": lambda: Mix(0.45, (Sweep(300, 1200, 0.25, 7, 1, ((1, 0.7), (2, 0.4), (3, 0.3))), 0, 0.5), (Whoosh(0.4, 700, 6000, 5), 0, 0.6)),
    "portal": lambda: Mix(0.7, (Sweep(900, 220, 0.25, 4), 0, 0.4), (Sweep(220, 1100, 0.3, 4), 0.2, 0.45), (Bell(Pitch("A6"), 0.1), 0.35, 0.2)),
    "switch": lambda: Mix(0.6, (Wood(), 0, 0.8), (Kick(), 0.1, 0.6), (Sweep(420, 210, 0.3, 6, harmonics=((1, 1), (2, 0.5), (3, 0.3))), 0.1, 0.4)),
    "splash": lambda: Mix(0.8, (Whoosh(0.7, 500, 5000, 11, 5), 0, 1.0), *[(Sweep(380 + i * 130, 800 + i * 150, 0.07, 14), 0.12 + i * 0.07, 0.3) for i in range(5)]),
    "sizzle": lambda: Mix(0.9, (Whoosh(0.85, 2500, 12000, 13, 3), 0, 1.0), (Sweep(300, 90, 0.4, 6), 0, 0.5)),
    "fall": lambda: Sweep(1000, 180, 0.75, 1.8, 0.8) * 0.5,
    "life_lost": lambda: Notes("G5 E5 C5 G4", 0.13, Square, 0.1, 0.36, 0.35),
    "extra_life": lambda: Notes("E5 G5 E6 C6 D6 G6", 0.09, Bell, 0.1, 0.42, 0.8),
    "medal": lambda: Notes("C5 E5 G5 C6 E6 G6 C7", 0.07, Bell, 0.2, 0.36, 1.2),
    "tally": lambda: Marimba(Pitch("G5"), 0.05)[:int(0.2 * RATE)] * 0.6,
}
MUSIC = {"title": Title, "coral": CoralSong, "glacier": GlacierSong, "ember": EmberSong}
JINGLES = {"clear": ClearJingle, "fanfare": FanfareJingle, "gameover": GameOverJingle}


def Write(name, data):
    # libsndfile overflows its stack if it's given a long OGG in one go.
    channels = 1 if data.ndim == 1 else 2
    with soundfile.SoundFile(os.path.join(AUDIO, name + ".ogg"), "w", RATE, channels, format="OGG", subtype="VORBIS") as file:
        for start in range(0, len(data), 8192):
            file.write(data[start:start + 8192].astype(np.float32))


def Make(name):
    if name in EFFECTS:
        sound = EFFECTS[name]()
        fade = min(len(sound), int(0.01 * RATE))
        sound[-fade:] *= np.linspace(1, 0, fade)
        peak = np.abs(sound).max()
        Write("sfx_" + name, np.concatenate([sound / peak * min(0.85, peak), np.zeros(600)]))
    else:
        Write("music_" + name, (MUSIC | JINGLES)[name]())
    return name


if __name__ == "__main__":
    os.makedirs(AUDIO, exist_ok=True)
    with Pool(10) as pool:
        print("Made", ", ".join(pool.imap_unordered(Make, sys.argv[1:] or [*MUSIC, *JINGLES, *EFFECTS])))
