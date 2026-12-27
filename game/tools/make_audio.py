"""Composes and renders all music and sounds into game/audio. Needs numpy and scipy.
Run from the repo root: python game/tools/make_audio.py"""
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter

RATE = 22050
OUT = Path("game/audio")
rng = np.random.default_rng(7)
NOTES = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def Freq(note):
    return 440 * 2 ** ((NOTES[note[:-1]] + 12 * (int(note[-1]) + 1) - 69) / 12)


def T(seconds):
    return np.arange(int(RATE * seconds)) / RATE


def Low(x, cutoff, order=2):
    b, a = butter(order, cutoff / (RATE / 2))
    return lfilter(b, a, x)


def High(x, cutoff, order=2):
    b, a = butter(order, cutoff / (RATE / 2), "high")
    return lfilter(b, a, x)


def Noise(seconds):
    return rng.uniform(-1, 1, int(RATE * seconds))


# ---------------------------------------------------------------- Instruments

def Pluck(freq, seconds, bright=0.5):
    """Karplus-Strong string."""
    n = int(RATE * seconds)
    period = max(2, int(RATE / freq - 0.2))
    fraction = min(0.85, RATE / freq - period)     # The filter's two taps make up the fraction of a sample, to stay in tune
    x = np.zeros(n)
    burst = Low(rng.uniform(-1, 1, period * 3), 1500 + 5000 * bright)[-period:]
    x[:period] = burst[:n]
    decay = 0.996
    a = np.zeros(period + 2)
    a[0], a[period], a[period + 1] = 1, -decay * (1 - fraction), -decay * fraction
    out = lfilter([1], a, x)
    out *= np.minimum(1, (n - np.arange(n)) / (RATE * 0.03))
    return out / (np.abs(out).max() + 1e-9)


def Celesta(freq, seconds):
    t = T(seconds)
    out = np.sin(2 * np.pi * freq * t) * np.exp(-t * 3.2)
    out += 0.35 * np.sin(2 * np.pi * freq * 4 * t) * np.exp(-t * 9)
    out += 0.12 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t * 5)
    return out * np.minimum(1, t * 400)


def Clarinet(freq, seconds):
    t = T(seconds)
    vibrato = 1 + 0.004 * np.sin(2 * np.pi * 5 * t) * np.minimum(1, t * 3)
    phase = 2 * np.pi * np.cumsum(freq * vibrato) / RATE
    out = np.sin(phase) + 0.35 * np.sin(3 * phase) + 0.14 * np.sin(5 * phase) + 0.05 * np.sin(2 * phase)
    envelope = np.minimum(1, t / 0.05) * np.minimum(1, (seconds - t) / 0.08)
    return Low(out * envelope, 2600) * 0.6


def Bass(freq, seconds):
    t = T(seconds)
    out = np.sin(2 * np.pi * freq * t) + 0.4 * np.sin(4 * np.pi * freq * t) * np.exp(-t * 6)
    return np.tanh(out * 1.2) * np.exp(-t * 2.6) * np.minimum(1, t * 200) * np.minimum(1, (seconds - t) / 0.03)


def Pad(freq, seconds):
    t = T(seconds)
    out = sum(np.sin(2 * np.pi * freq * d * t + p) for d, p in ((1, 0), (1.004, 1), (0.996, 2), (2.002, 3)))
    envelope = np.minimum(1, t / (seconds * 0.35)) * np.minimum(1, (seconds - t) / (seconds * 0.35))
    return Low(out * envelope, 1200) * 0.25


def Brush(seconds=0.12, cutoff=4500):
    n = Noise(seconds)
    return High(n, cutoff) * np.exp(-T(seconds) * 38)


def Woodblock(freq=900):
    t = T(0.08)
    return (np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(2 * np.pi * freq * 1.5 * t)) * np.exp(-t * 70)


def Kick():
    t = T(0.2)
    return np.sin(2 * np.pi * (52 * t + 3.2 * (1 - np.exp(-t * 32)))) * np.exp(-t * 17)


INSTRUMENTS = {"pluck": Pluck, "celesta": Celesta, "clarinet": Clarinet, "bass": Bass, "pad": Pad}


# ---------------------------------------------------------------- Song building

class Song:
    """A loop. Anything ringing past the end wraps round to the start, so it repeats without a seam."""
    def __init__(self, bpm, beats):
        self.beat = 60 / bpm
        self.length = int(RATE * self.beat * beats)
        self.dry = np.zeros(self.length)
        self.wet = np.zeros(self.length)

    def Add(self, sound, beat, volume, send=0.25):
        start = int(beat * self.beat * RATE) % self.length
        index = (start + np.arange(len(sound))) % self.length
        np.add.at(self.dry, index, sound * volume)
        np.add.at(self.wet, index, sound * volume * send)

    def Note(self, instrument, note, beat, beats, volume, send=0.25, ring=0):
        self.Add(INSTRUMENTS[instrument](Freq(note), beats * self.beat + ring), beat, volume, send)

    def Melody(self, instrument, text, start, volume, send=0.3, ring=0.0, gate=0.92):
        """'E5:1 -:0.5 G5:2' is note:beats, with - for a rest."""
        beat = start
        for token in text.split():
            note, length = token.split(":")
            if note != "-":
                self.Note(instrument, note, beat, float(length) * gate, volume * rng.uniform(0.9, 1.05), send, ring)
            beat += float(length)
        return beat

    def Render(self):
        t = T(1.6)
        impulse = Low(rng.normal(0, 1, len(t)) * np.exp(-t * 4.2), 3200)
        impulse /= np.sqrt((impulse ** 2).sum())
        # Reverberate three copies in a row and keep the middle one: its tail is already in place.
        wet = fftconvolve(np.tile(self.wet, 3), impulse)[self.length:self.length * 2]
        return self.dry + wet * 0.9


CHORDS = {
    "Am": ["A2", "E3", "A3", "C4", "E4"], "Dm": ["D2", "D3", "A3", "D4", "F4"], "E7": ["E2", "E3", "G#3", "D4", "E4"],
    "F": ["F2", "F3", "A3", "C4", "F4"], "C": ["C2", "G3", "C4", "E4", "G4"], "G": ["G2", "D3", "G3", "B3", "D4"],
    "Bdim": ["B2", "F3", "B3", "D4", "F4"], "Em": ["E2", "E3", "G3", "B3", "E4"], "A7": ["A2", "E3", "G3", "C#4", "E4"],
    "Fmaj": ["F2", "C3", "A3", "C4", "E4"], "Bb": ["A#2", "F3", "A#3", "D4", "F4"], "Gm": ["G2", "D3", "G3", "A#3", "D4"],
}


def TitleMusic():
    """Slow waltz on a music box."""
    chords = "Am Am Dm E7 Am F Bdim E7 Am G C F Dm Am E7 Am".split()
    song = Song(96, len(chords) * 3)
    for bar, name in enumerate(chords):
        root, *rest = CHORDS[name]
        song.Note("bass", root, bar * 3, 2.6, 0.32, 0.1)
        for beat in (1, 2):
            for note in rest[1:4]:
                song.Note("pluck", note, bar * 3 + beat, 0.8, 0.10, 0.4)
        song.Note("pad", rest[2], bar * 3, 3.2, 0.10, 0.6)
    song.Melody("celesta", """E5:2 A5:1 G#5:1.5 A5:0.5 B5:1 F5:2 D5:1 E5:3  C5:1 D5:1 E5:1 A5:2 F5:1 D5:1 F5:1 B5:1 G#5:3
        A5:1.5 B5:0.5 C6:1 B5:2 G5:1 E5:2 G5:1 F5:1 A5:1 C6:1  B5:1 A5:1 F5:1 E5:2 C5:1 D5:1 B4:1 G#4:1 A4:3""",
                0, 0.34, 0.5, 0.8)
    return song.Render()


def ShiftMusic():
    """Sneaking swing, with the clatter of type for drums. A A B A."""
    a = "Am Am Dm E7 Am F Bdim E7".split()
    b = "Dm Dm Am Am Bdim E7 Am A7".split()
    chords = a + a + b + a
    song = Song(118, len(chords) * 4)
    swing = 0.62
    for bar, name in enumerate(chords):
        root, *rest = CHORDS[name]
        at = bar * 4
        following = CHORDS[chords[(bar + 1) % len(chords)]][0]
        for beat, note in enumerate((root, rest[0], root[:-1] + "3", rest[0] if following == root else following)):
            song.Note("bass", note, at + beat, 0.85, 0.34, 0.06)
        for beat in (0 + swing, 2 + swing) if bar % 2 else (1, 3):
            for note in rest[1:4]:
                song.Note("pluck", note, at + beat, 0.28, 0.12, 0.25)
        song.Add(Kick(), at, 0.4, 0.05); song.Add(Kick(), at + 2, 0.28, 0.05)
        for beat in range(4):
            song.Add(Brush(), at + beat, 0.10 if beat % 2 else 0.05, 0.1)
            song.Add(Brush(0.05, 6000), at + beat + swing, 0.045, 0.1)
        song.Add(Woodblock(1250), at + 1, 0.09, 0.3); song.Add(Woodblock(980), at + 3, 0.09, 0.3)
        if bar % 4 == 3:
            for i in range(4):
                song.Add(Woodblock(1500 - i * 130), at + 3 + i * 0.25, 0.08, 0.3)
    melodyA = """-:0.62 A4:0.38 C5:0.62 E5:0.38 D#5:0.62 E5:1.38  -:0.62 C5:0.38 E5:0.62 A5:1.38 G5:1
        F5:0.62 E5:0.38 D5:1 A4:0.62 D5:1.38  G#4:0.62 B4:0.38 E5:1 D5:2
        -:0.62 A4:0.38 C5:0.62 E5:0.38 D#5:0.62 E5:1.38  F5:0.62 A5:0.38 C6:1 A5:2
        F5:0.62 D5:0.38 B4:0.62 D5:0.38 F5:1 E5:1"""
    song.Melody("clarinet", melodyA + " G#4:0.62 B4:0.38 D5:1 E4:2", 0, 0.17, 0.35)
    song.Melody("clarinet", melodyA + " E5:0.62 G#4:0.38 B4:1 A4:2", 32, 0.17, 0.35)
    song.Melody("celesta", melodyA + " E5:0.62 G#4:0.38 B4:1 A4:2", 32, 0.09, 0.5, 0.3)
    song.Melody("celesta", """A5:1 F5:1 D5:1 F5:1 A5:1.62 G5:0.38 F5:2 E5:1 C5:1 A4:1 C5:1 E5:3 -:1
        D5:1 F5:1 B5:1 A5:1 G#5:1.62 F5:0.38 E5:2 A5:1 E5:1 C5:1 A4:1 C#5:1 E5:1 G5:2""", 64, 0.24, 0.5, 0.5)
    song.Melody("clarinet", melodyA + " E5:0.62 G#4:0.38 B4:1 A4:2", 96, 0.17, 0.35)
    return song.Render()


def FoundryMusic():
    """Morning: unhurried, in C."""
    chords = "C Am F G C Em F G Am Em F C Dm Am F G".split()
    song = Song(84, len(chords) * 4)
    for bar, name in enumerate(chords):
        root, *rest = CHORDS[name]
        at = bar * 4
        song.Note("bass", root, at, 1.8, 0.28, 0.1); song.Note("bass", rest[0], at + 2.5, 1.2, 0.18, 0.1)
        pattern = [rest[0], rest[1], rest[3], rest[2], rest[1], rest[3], rest[2], rest[1]]
        for i, note in enumerate(pattern):
            song.Note("pluck", note, at + i * 0.5 + (0.06 if i % 2 else 0), 0.9, 0.13, 0.35)
        song.Add(Brush(0.1, 5500), at + 1, 0.035, 0.2); song.Add(Brush(0.1, 5500), at + 3, 0.035, 0.2)
        song.Note("pad", rest[2], at, 4.4, 0.10, 0.6)
    song.Melody("celesta", """G5:1.5 E5:0.5 C5:2 -:1 E5:1 A5:1 G5:1 F5:1.5 A5:0.5 C6:2 B5:1 A5:1 G5:2
        G5:1.5 E5:0.5 C5:2 -:1 B4:1 E5:1 G5:1 A5:2 F5:2 D5:1 E5:1 G5:2""", 0, 0.24, 0.5, 0.6)
    song.Melody("clarinet", """C5:3 E5:1 B4:3 G4:1 A4:2 C5:2 G4:4 D5:2 F5:2 E5:2 C5:2 A4:1 C5:1 F5:2 D5:2 B4:2""", 32, 0.13, 0.5)
    song.Melody("celesta", "-:2 E5:1 C6:1 -:2 G5:2 -:2 A5:1 C6:1 E5:2 -:2 -:2 F5:2 -:2 A5:2 -:2 A5:2 -:2 G5:2", 32, 0.12, 0.6, 0.6)
    return song.Render()


def EndingMusic():
    """The title waltz, turned to major."""
    chords = "C G Am F C F Dm G C G Am Em F C G C".split()
    song = Song(88, len(chords) * 3)
    for bar, name in enumerate(chords):
        root, *rest = CHORDS[name]
        song.Note("bass", root, bar * 3, 2.6, 0.26, 0.1)
        for i, note in enumerate((rest[1], rest[2], rest[3], rest[2])):
            song.Note("pluck", note, bar * 3 + 0.5 + i * 0.5, 1.2, 0.12, 0.5)
        for note in rest[1:3]:
            song.Note("pad", note, bar * 3, 3.4, 0.10, 0.6)
    song.Melody("celesta", """E5:2 G5:1 D5:2 B4:1 C5:2 E5:1 F5:3 G5:1 E5:1 C5:1 A5:2 F5:1 F5:1 E5:1 D5:1 G5:3
        E5:2 G5:1 B5:2 G5:1 C6:2 A5:1 G5:3 A5:1 G5:1 F5:1 E5:2 G5:1 F5:1 D5:1 B4:1 C5:3""", 0, 0.32, 0.55, 0.9)
    return song.Render()


# ---------------------------------------------------------------- Sounds

def Pad0(x, seconds):
    return np.concatenate([x, np.zeros(max(0, int(RATE * seconds) - len(x)))])


def Mix(*parts):
    """(delay, sound, volume)"""
    n = max(int(d * RATE) + len(s) for d, s, _ in parts)
    out = np.zeros(n)
    for delay, sound, volume in parts:
        i = int(delay * RATE)
        out[i:i + len(sound)] += sound * volume
    return out


def Metal(freqs, seconds, decay):
    t = T(seconds)
    return sum(np.sin(2 * np.pi * f * t + i) * np.exp(-t * decay * (1 + i * 0.4)) / (1 + i * 0.5) for i, f in enumerate(freqs))


def Clack(i):
    base = [2100, 2350, 1950, 2550][i]
    click = High(Noise(0.03), 2500) * np.exp(-T(0.03) * 180)
    body = np.sin(2 * np.pi * 240 * T(0.05)) * np.exp(-T(0.05) * 90)
    return Mix((0, click, 0.7), (0.004, Metal([base, base * 1.52, base * 2.3], 0.09, 60), 0.35), (0.002, body, 0.6))


def Chime(notes, gap, length=0.8):
    return Mix(*[(i * gap, Celesta(Freq(n), length), 0.6) for i, n in enumerate(notes)])


def Sweep(a, b, seconds, noise=0.0):
    t = T(seconds)
    f = a * (b / a) ** (t / seconds)
    out = np.sin(2 * np.pi * np.cumsum(f) / RATE)
    return (out + noise * Low(Noise(seconds), 2500)) * np.sin(np.pi * t / seconds) ** 0.7


def Sounds():
    t = T
    sounds = {f"clack{i}": Clack(i) for i in range(4)}
    thud = np.sin(2 * np.pi * (70 * t(0.25) + 4 * (1 - np.exp(-t(0.25) * 30)))) * np.exp(-t(0.25) * 16)
    sounds["stamp"] = Mix((0, Low(Noise(0.1), 900) * np.exp(-t(0.1) * 40), 1.6), (0.01, thud, 1.2),
                          (0.12, Metal([620, 940], 0.2, 25), 0.18), (0.16, Clack(0), 0.3))
    sounds["true"] = Chime(["C5", "E5", "G5", "C6"], 0.07)
    sounds["near"] = Chime(["C5", "E5"], 0.09, 0.5)
    sounds["coin"] = Mix((0, Metal([1760, 3520], 0.12, 20), 0.4), (0.06, Metal([2637, 5274], 0.3, 12), 0.4))
    sounds["typo"] = Mix((0, Clarinet(Freq("D#3"), 0.13), 0.8), (0.05, Metal([1500, 2210, 3170], 0.16, 26), 0.4),
                         (0.17, Metal([1300, 1970], 0.12, 34), 0.3))
    sounds["empty"] = Mix((0, Woodblock(420), 0.9), (0.09, Woodblock(340), 0.9))
    sounds["arrive"] = Mix((0, Sweep(300, 620, 0.35, 0.25), 0.3), (0.2, Metal([2093, 4186], 0.5, 7), 0.35),
                           (0.32, Metal([2637, 5274], 0.5, 7), 0.25))
    sounds["ascend"] = Mix((0, Sweep(420, 1500, 0.8, 0.12), 0.3), *[(0.1 * i, Celesta(Freq(n), 0.5), 0.2)
                                                                    for i, n in enumerate(["G5", "A5", "C6", "E6", "G6"])])
    sounds["angry"] = Mix((0, Sweep(520, 130, 0.55, 0.5), 0.6), (0.1, Clarinet(Freq("C3"), 0.4), 0.4))
    sounds["candleout"] = Mix((0, Low(Noise(0.4), 1800) * np.exp(-t(0.4) * 9), 0.9), (0.05, Clarinet(Freq("A3"), 0.3), 0.4),
                              (0.3, Clarinet(Freq("F3"), 0.5), 0.4))
    sounds["candlelit"] = Mix((0, High(Noise(0.25), 3000) * np.exp(-t(0.25) * 16), 0.4), (0.1, Chime(["E5", "G5", "B5", "E6"], 0.08), 0.8))
    sounds["cast"] = Mix((0, High(Noise(0.5), 2500) * np.sin(np.pi * t(0.5) / 0.5) ** 2, 0.35), (0.35, Clack(1), 0.6),
                         (0.43, Clack(2), 0.6), (0.51, Clack(3), 0.6))
    sounds["buy"] = Mix((0, Clack(2), 0.5), (0.04, Clack(3), 0.5), (0.08, Clack(1), 0.5), (0.05, Metal([2093], 0.15, 20), 0.2))
    sounds["upgrade"] = Mix((0, sounds["stamp"], 0.4), (0.05, Chime(["G4", "C5", "E5", "G5", "C6"], 0.06), 0.8))
    sounds["denied"] = Mix((0, Clarinet(Freq("A3"), 0.1), 0.7), (0.11, Clarinet(Freq("G#3"), 0.16), 0.7))
    sounds["hover"] = Woodblock(1500) * 0.5
    sounds["click"] = Mix((0, Woodblock(900), 0.6), (0, Clack(0), 0.5))
    sounds["knock"] = Mix((0, thud, 0.8), (0, Woodblock(260), 0.8), (0.12, thud, 0.8), (0.12, Woodblock(230), 0.8))
    sounds["hurry"] = Mix((0, Woodblock(1100), 0.5), (0.14, Woodblock(1100), 0.5))
    sounds["bell"] = Mix((0, Metal([523, 1100, 1570, 2180, 2900], 2.2, 2), 0.5))
    sounds["meow"] = Low(Mix((0, Sweep(520, 760, 0.18) , 0.5), (0.14, Sweep(760, 430, 0.3), 0.5)) ** 3, 3000)
    sounds["print"] = Mix(*[(i * 0.035, Clack(i % 4), 0.35) for i in range(4)])
    sounds["win"] = Mix((0, Chime(["C5", "E5", "G5", "C6", "E6", "G6"], 0.13, 1.4), 0.7), (0, Metal([262, 524, 786], 1.8, 2), 0.3))
    sounds["lose"] = Mix(*[(i * 0.28, Clarinet(Freq(n), 0.34 if i < 3 else 1.0), 0.6) for i, n in enumerate(["E4", "D#4", "D4", "A3"])])
    return sounds


def Write(name, data, peak):
    data = data / np.abs(data).max() * peak
    with wave.open(str(OUT / f"{name}.wav"), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((data * 32767).astype("<i2").tobytes())
    print(f"{name}: {len(data) / RATE:.1f}s, rms {np.sqrt((data ** 2).mean()):.3f}")


LEVELS = {"hover": 0.15, "clack0": 0.4, "clack1": 0.4, "clack2": 0.4, "clack3": 0.4, "stamp": 0.8, "hurry": 0.3, "buy": 0.4,
          "bell": 0.4, "print": 0.35, "meow": 0.3, "click": 0.4, "arrive": 0.35}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, make in (("music_title", TitleMusic), ("music_shift", ShiftMusic), ("music_foundry", FoundryMusic),
                       ("music_ending", EndingMusic)):
        Write(name, np.tanh(make() * 1.4), 0.75)
    for name, data in Sounds().items():
        fade = np.minimum(1, (len(data) - np.arange(len(data))) / (RATE * 0.01))
        Write(name, data * fade, LEVELS.get(name, 0.5))
