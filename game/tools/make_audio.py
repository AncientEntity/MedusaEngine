"""Composes the music and makes the sound effects in game/audio. Run from the repo root: python game/tools/make_audio.py
Needs numpy, which the game itself does not."""
import os
import wave

import numpy as np

RATE = 22050
OUT = "game/audio/"
rng = np.random.default_rng(11)


def Save(name, sound, peak=0.85):
    sound = np.atleast_2d(np.asarray(sound, float))
    if sound.shape[0] <= 2:
        sound = sound.T
    sound = sound / max(np.abs(sound).max(), 1e-9) * peak
    with wave.open(OUT + name + ".wav", "wb") as file:
        file.setnchannels(sound.shape[1])
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((sound * 32767).astype("<i2").tobytes())

def T(seconds):
    return np.arange(int(seconds * RATE)) / RATE

def Hz(note):               # Midi number to frequency
    return 440 * 2 ** ((note - 69) / 12)

def Filter(x, low=None, high=None):     # Gentle filter in the frequency domain
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    s = np.fft.rfft(x)
    if low:
        s *= 1 / (1 + (f / low) ** 4)
    if high:
        s *= 1 - 1 / (1 + (f / high) ** 4)
    return np.fft.irfft(s, len(x))

def Noise(seconds):
    return rng.standard_normal(int(seconds * RATE))


# ---------------------------------------------------------------- Instruments

_cache = {}
def Pluck(note, seconds=1.4, bright=0.5):       # Plucked string (Karplus-Strong)
    key = ("p", note, seconds, bright)
    if key not in _cache:
        period = RATE / Hz(note)
        n = int(period)
        damp = 0.5 * (1 - bright * 0.4)
        string = Filter(np.tile(rng.uniform(-1, 1, n), 3), low=1200 + 5200 * bright)[n:2 * n]
        out = np.zeros(int(seconds * RATE * 1.1) + n + 2)
        out[1:n + 1] = string
        for start in range(n + 1, len(out), n):
            block = np.arange(start, min(start + n, len(out)))
            a, b = out[block - n], out[block - n - 1]
            out[block] = 0.996 * ((1 - damp) * a + damp * b)
        # The loop is a whole number of samples plus the filter's delay, so play it slightly faster or slower to be in tune
        out = np.interp(np.arange(int(seconds * RATE)) * (n + damp) / period, np.arange(len(out)), out)
        _cache[key] = out * np.minimum(1, (len(out) - np.arange(len(out))) / 400) / (np.abs(out).max() + 1e-9)
    return _cache[key]

def Bass(note, seconds=0.5):
    t = T(seconds + 0.1)
    f = Hz(note)
    body = np.sin(math_tau * f * t) + 0.45 * np.sin(math_tau * 2 * f * t) * np.exp(-t * 6) + 0.2 * np.sin(math_tau * 3 * f * t) * np.exp(-t * 9)
    return body * np.minimum(1, t * 160) * np.exp(-t * 2.4 / seconds * 0.7) * np.clip((seconds + 0.1 - t) * 14, 0, 1)

def Reed(note, seconds, vibrato=0.004):         # Small squeezebox
    t = T(seconds + 0.12)
    f = Hz(note)
    wobble = math_tau * f * (t - vibrato * np.cos(math_tau * 5.2 * t) / (math_tau * 5.2) * np.clip(t * 3, 0, 1))
    tone = sum(np.sin(wobble * k + k) * g for k, g in ((1, 1), (2, 0.5), (3, 0.42), (4, 0.16), (5, 0.14), (7, 0.05)))
    tone += 0.5 * np.sin(wobble * 1.006)
    return tone * np.clip(t * 28, 0, 1) * np.clip((seconds + 0.12 - t) * 12, 0, 1) * (0.75 + 0.25 * np.exp(-t * 4))

def Flute(note, seconds):
    t = T(seconds + 0.1)
    f = Hz(note)
    phase = math_tau * f * (t + 0.0012 * np.sin(math_tau * 5 * t) * np.clip(t * 2.5, 0, 1) / 5)
    tone = np.sin(phase) + 0.22 * np.sin(2 * phase) + 0.07 * np.sin(3 * phase)
    breath = Filter(Noise(len(t) / RATE + 0.01)[:len(t)], low=f * 2.2, high=f * 0.9) * 0.09
    return (tone + breath) * np.clip(t * 22, 0, 1) * np.clip((seconds + 0.1 - t) * 13, 0, 1)

def Wood(pitch=900, seconds=0.09):
    t = T(seconds)
    return np.sin(math_tau * pitch * t) * np.exp(-t * 60) + 0.4 * np.sin(math_tau * pitch * 2.7 * t) * np.exp(-t * 110)

def Drum(pitch=78, seconds=0.28):
    t = T(seconds)
    return np.sin(math_tau * (pitch * t + 30 * (1 - np.exp(-t * 34)) / 34 * 2)) * np.exp(-t * 14) + Filter(Noise(seconds)[:len(t)], low=900) * np.exp(-t * 80) * 0.5

def Shaker(seconds=0.07, tone=5200):
    t = T(seconds)
    return Filter(Noise(seconds)[:len(t)], high=tone) * np.clip(t * 90, 0, 1) * np.exp(-t * 52)

def Snare(seconds=0.16):
    t = T(seconds)
    return Filter(Noise(seconds)[:len(t)], high=1500, low=7000) * np.exp(-t * 26) + 0.5 * np.sin(math_tau * 190 * t) * np.exp(-t * 34)

math_tau = 2 * np.pi


class Song:
    """A loop. Notes that ring past the end wrap round to the start, so there is no seam."""
    def __init__(self, bpm, beats):
        self.beat = 60 / bpm
        self.length = int(round(beats * self.beat * RATE))
        self.dry = np.zeros((2, self.length))
        self.wet = np.zeros((2, self.length))

    def Add(self, beat, sound, volume=1.0, pan=0.0, reverb=0.2):
        start = int(beat * self.beat * RATE)
        index = np.arange(start, start + len(sound)) % self.length
        for channel, gain in enumerate((np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4))):
            np.add.at(self.dry[channel], index, sound * volume * gain)
            np.add.at(self.wet[channel], index, sound * volume * gain * reverb)

    def Mix(self):
        n = int(1.1 * RATE)
        out = np.zeros_like(self.dry)
        for channel in range(2):
            room = np.zeros(self.length)
            room[:n] = Filter(rng.standard_normal(n), low=3600, high=180) * np.exp(-np.arange(n) / RATE * 5.2)
            room /= np.sqrt((room ** 2).sum())
            out[channel] = self.dry[channel] + np.fft.irfft(np.fft.rfft(self.wet[channel]) * np.fft.rfft(room), self.length)
        return np.tanh(out * 0.9 / np.percentile(np.abs(out), 99.7))


NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def N(name):                # "F#4" to midi
    return NAMES[name[0]] + (1 if "#" in name else -1 if "b" in name else 0) + 12 * (int(name[-1]) + 1)

def Tune(song, text, start, play, volume, pan=0.0, reverb=0.3, shift=0):
    """Text such as 'G4:1 A4:.5 -:.5', each a note and its length in beats."""
    beat = start
    for word in text.split():
        name, length = word.split(":")
        length = float(length)
        if name != "-":
            song.Add(beat, play(N(name) + shift, length * song.beat), volume, pan, reverb)
        beat += length
    return beat

CHORDS = {"G": "G2 B3 D4 G4", "C": "C3 C4 E4 G4", "D": "D3 A3 D4 F#4", "Em": "E3 B3 E4 G4", "Am": "A2 A3 C4 E4", "Bm": "B2 B3 D4 F#4",
          "F": "F2 A3 C4 F4", "Dm": "D3 A3 D4 F4", "E": "E3 B3 E4 G#4", "Bb": "Bb2 Bb3 D4 F4", "Gm": "G2 Bb3 D4 G4", "A": "A2 A3 C#4 E4"}


def MenuTheme():            # A slow waltz at dusk
    song = Song(104, 96)
    chords = "G Em C D G Bm C D Em Bm C G Am C D D G Em C D G Bm C G C G Am Em C D G G".split()
    for bar, name in enumerate(chords):
        root, *rest = [N(x) for x in CHORDS[name].split()]
        b = bar * 3
        song.Add(b, Bass(root, 1.2), 0.42, 0, 0.1)
        for i, offset in enumerate((0, 1, 1.5, 2, 2.5)):
            note = (rest + [rest[0] + 12, rest[1] + 12])[(i * 2 + bar) % 5]
            song.Add(b + offset, Pluck(note, 1.6, 0.35), 0.22 - 0.03 * (i % 2), -0.45, 0.4)
        song.Add(b + 1, Shaker(), 0.05, 0.4); song.Add(b + 2, Shaker(), 0.07, 0.4)
    tune = ("D5:2 B4:1 G4:2 A4:1 B4:1.5 C5:.5 B4:1 A4:3 D5:2 G5:1 F#5:2 D5:1 E5:1.5 D5:.5 C5:1 A4:3 "
            "G4:1 B4:1 E5:1 D5:2 B4:1 C5:1 B4:1 A4:1 B4:3 A4:1 C5:1 E5:1 G5:2 E5:1 F#5:2 E5:1 D5:3 ")
    Tune(song, tune, 0, Flute, 0.24, 0.15, 0.5)
    tune = ("D5:2 B4:1 G4:2 A4:1 B4:1.5 C5:.5 B4:1 A4:3 D5:2 G5:1 F#5:2 D5:1 E5:1.5 D5:.5 C5:1 B4:3 "
            "E5:1.5 D5:.5 E5:1 D5:2 B4:1 C5:1.5 B4:.5 C5:1 B4:3 A4:1 G4:1 E5:1 D5:2 F#4:1 G4:3 -:3 ")
    Tune(song, tune, 48, lambda n, s: Reed(n, s), 0.12, 0.2, 0.45)
    Tune(song, tune, 48, lambda n, s: Pluck(n, min(s + 0.7, 1.8), 0.6), 0.16, 0.1, 0.4)
    Save("menu", song.Mix(), 0.7)


def SkirmishTheme():        # A cheeky march for the first three holes
    song = Song(118, 96)
    chords = "G G C G Em C D D G G C G Am D G D Em Em C C G G D D Em Em Am C D D G D".split()[:24]
    for bar, name in enumerate(chords):
        root, *rest = [N(x) for x in CHORDS[name].split()]
        b = bar * 4
        for offset, note in ((0, root), (2, root + (7 if root < 50 else -5)), (3.5, root)):
            song.Add(b + offset, Bass(note, 0.34), 0.42, 0, 0.08)
        for offset in (1, 3, 3.5):
            for i, note in enumerate(rest):
                song.Add(b + offset + i * 0.02, Pluck(note, 0.5, 0.55), 0.13, -0.4, 0.2)
        song.Add(b, Drum(), 0.4); song.Add(b + 2, Drum(), 0.34); song.Add(b + 2.5, Drum(), 0.18)
        song.Add(b + 1, Snare(), 0.13, 0.15); song.Add(b + 3, Snare(), 0.14, 0.15)
        if bar % 4 == 3:
            for i in range(4):
                song.Add(b + 3 + i * 0.25, Snare(), 0.06 + i * 0.03, 0.15)
        for i in range(8):
            song.Add(b + i * 0.5, Shaker(0.05), 0.07 if i % 2 else 0.04, 0.45, 0.05)
        song.Add(b + 1.5, Wood(1050), 0.12, 0.5); song.Add(b + 2.75, Wood(780), 0.09, 0.5)
    first = ("D4:.5 G4:.5 B4:.5 D5:.5 B4:1 G4:1 A4:.5 B4:.5 A4:.5 G4:.5 D4:2 E4:.5 G4:.5 C5:.5 E5:.5 D5:1 C5:1 B4:1.5 A4:.5 B4:2 "
             "G4:.5 B4:.5 E5:1 D5:.5 B4:.5 G4:1 C5:.5 B4:.5 A4:.5 G4:.5 E4:2 F#4:.5 G4:.5 A4:.5 B4:.5 C5:1 A4:1 D5:1 A4:.5 F#4:.5 D4:2 ")
    second = ("D4:.5 G4:.5 B4:.5 D5:.5 G5:1 D5:1 E5:.5 D5:.5 B4:.5 A4:.5 G4:2 E4:.5 G4:.5 C5:.5 E5:.5 G5:1 E5:1 D5:1.5 C5:.5 B4:2 "
              "A4:.5 C5:.5 E5:1 D5:.5 C5:.5 A4:1 F#4:.5 A4:.5 D5:1 C5:1 A4:1 G4:1 B4:.5 A4:.5 G4:2 -:4 ")
    third = ("B4:1.5 G4:.5 E4:2 B4:.5 C5:.5 B4:.5 A4:.5 G4:2 E4:1 G4:1 C5:1.5 B4:.5 A4:.5 G4:.5 A4:1 G4:2 "
             "D5:1.5 B4:.5 G4:2 D5:.5 E5:.5 D5:.5 C5:.5 B4:2 A4:1 F#4:1 A4:1 D5:1 F#5:1 E5:.5 D5:.5 A4:2 ")
    Tune(song, first, 0, lambda n, s: Pluck(n, 0.9, 0.8), 0.3, 0.15, 0.25)
    Tune(song, second, 32, lambda n, s: Reed(n, s * 0.8), 0.13, 0.15, 0.3)
    Tune(song, second, 32, lambda n, s: Pluck(n, 0.9, 0.8), 0.18, 0.0, 0.25)
    Tune(song, third, 64, lambda n, s: Flute(n, s * 0.9), 0.22, 0.2, 0.4)
    Save("skirmish", song.Mix(), 0.7)


def WarTheme():             # Faster and darker, for the last three
    song = Song(138, 112)
    chords = ("Em Em C D Em Em Am Bm Em Em C D C D Em Em " "C C D D Em Em Bm Bm Am C D Bm").split()
    for bar, name in enumerate(chords):
        root, *rest = [N(x) for x in CHORDS[name].split()]
        b = bar * 4
        for i, offset in enumerate((0, 0.75, 1.5, 2, 2.75, 3.5)):
            song.Add(b + offset, Bass(root + (12 if i in (2, 5) and root < 48 else 0), 0.24), 0.4, 0, 0.06)
        for i in range(8):
            note = (rest + [rest[1]])[i % 4]
            song.Add(b + i * 0.5, Pluck(note, 0.45, 0.6), 0.15 if i % 2 else 0.1, -0.45, 0.2)
        for offset, power in ((0, 0.45), (1.5, 0.25), (2, 0.4), (3.25, 0.2)):
            song.Add(b + offset, Drum(70), power)
        for offset in (1, 3):
            song.Add(b + offset, Snare(), 0.18, 0.1)
        for i in range(16):
            song.Add(b + i * 0.25, Shaker(0.04), 0.075 if i % 4 == 2 else 0.035, 0.45, 0.05)
        for i, offset in enumerate((0.5, 1.25, 2.5, 3.75)):
            song.Add(b + offset, Wood((820, 1100, 980, 700)[i]), 0.08, 0.55)
        if bar >= 16:
            song.Add(b, Reed(root + 12, 3.6 * song.beat), 0.045, -0.3, 0.5)
            song.Add(b, Reed(rest[1], 3.6 * song.beat), 0.04, 0.3, 0.5)
    first = ("E4:.5 G4:.5 B4:1 A4:.5 G4:.5 F#4:1 E4:1.5 F#4:.5 G4:2 E4:.5 G4:.5 C5:1 B4:.5 A4:.5 G4:1 F#4:1 A4:1 D5:2 "
             "B4:.5 E5:.5 D5:.5 B4:.5 A4:.5 G4:.5 F#4:1 E4:1.5 G4:.5 B4:2 A4:.5 C5:.5 E5:1 D5:.5 C5:.5 A4:1 B4:1 F#4:1 D5:1 B4:1 ")
    second = ("E5:1 D5:.5 B4:.5 G4:1 B4:1 E5:.5 F#5:.5 E5:.5 D5:.5 B4:2 C5:.5 B4:.5 G4:1 E4:.5 G4:.5 C5:1 D5:1 C5:.5 A4:.5 F#4:2 "
              "E4:.5 G4:.5 C5:1 E5:1 D5:.5 C5:.5 D5:1 F#5:1 A5:1 F#5:1 G5:1.5 F#5:.5 E5:2 -:4 ")
    third = ("G5:3 E5:1 C5:2 G4:2 A5:3 F#5:1 D5:2 A4:2 B4:1 E5:1 G5:2 F#5:1 E5:1 B4:2 D5:3 B4:1 F#4:4 "
             "A4:1 C5:1 E5:1 A5:1 G5:2 E5:2 F#5:1 E5:1 D5:1 A4:1 B4:4 ")
    Tune(song, first, 0, lambda n, s: Pluck(n, 0.8, 0.9), 0.32, 0.15, 0.25)
    Tune(song, second, 32, lambda n, s: Reed(n, s * 0.8), 0.15, 0.15, 0.3)
    Tune(song, second, 32, lambda n, s: Pluck(n, 0.8, 0.9), 0.2, 0.0, 0.25)
    Tune(song, third, 64, lambda n, s: Flute(n, s * 0.92), 0.24, 0.1, 0.45)
    Save("war", song.Mix(), 0.7)


def Jingles():
    def Short(name, seconds, notes):
        song = Song(120, seconds * 2)
        for beat, note, length, volume in notes:
            song.Add(beat, Pluck(N(note), 1.3, 0.8), volume, 0, 0.35)
            song.Add(beat, Reed(N(note), length * 0.5), volume * 0.35, 0.1, 0.35)
        Save(name, song.Mix(), 0.8)
    Short("win", 4, [(0, "G4", .4, 1), (0.5, "B4", .4, 1), (1, "D5", .4, 1), (1.5, "G5", 1, 1), (2.5, "E5", .4, 1), (3, "F#5", .4, 1),
                     (3.5, "G5", 2.4, 1), (3.5, "D5", 2.4, .7), (3.5, "B4", 2.4, .7), (0, "G3", 1, .6), (1.5, "C4", 1, .6), (3.5, "G3", 2, .8)])
    Short("lose", 4, [(0, "E5", .8, 1), (1, "D5", .8, 1), (2, "B4", .8, 1), (3, "G4", .4, 1), (3.5, "F#4", .4, 1), (4, "E4", 2, 1),
                      (0, "E3", 2, .6), (2, "B3", 1, .5), (4, "E3", 2, .8), (4, "B3", 2, .5)])


def Effects():
    def Env(t, attack, decay):
        return np.clip(t / attack, 0, 1) * np.exp(-t * decay)
    def Sweep(start, end, seconds, decay=8, bend=1.0):
        t = T(seconds)
        f = start + (end - start) * (t / seconds) ** bend
        return np.sin(math_tau * np.cumsum(f) / RATE) * Env(t, 0.004, decay)
    def Lay(seconds, *parts):
        out = np.zeros(int(seconds * RATE))
        for at, sound, volume in parts:
            i = int(at * RATE)
            sound = sound[:len(out) - i]
            out[i:i + len(sound)] += sound * volume
        return out * np.clip((len(out) - np.arange(len(out))) / 300, 0, 1)
    def Hiss(seconds, low, high, attack, decay):
        t = T(seconds)
        return Filter(Noise(seconds)[:len(t)], low, high) * Env(t, attack, decay)
    def Chime(note, seconds=0.7):
        t = T(seconds)
        f = Hz(note)
        return sum(np.sin(math_tau * f * k * t) * g * np.exp(-t * d) for k, g, d in ((1, 1, 6), (2.76, 0.35, 12), (5.4, 0.15, 20)))

    Save("swing", Lay(0.3, (0, Hiss(0.03, 7000, 1500, 0.0005, 150), 0.8), (0, Wood(1250, 0.15), 1), (0, Drum(130, 0.15), 0.6), (0.02, Hiss(0.25, 3000, 700, 0.03, 16), 0.35)))
    Save("chip", Lay(0.4, (0, Hiss(0.03, 7000, 1500, 0.0005, 150), 0.6), (0, Wood(1700, 0.12), 0.8), (0.02, Hiss(0.35, 5000, 1300, 0.09, 11), 0.8)))
    Save("bounce", Lay(0.16, (0, Wood(760, 0.15), 1), (0, Wood(1900, 0.1), 0.4), (0, Hiss(0.03, 6000, 900, 0.0005, 130), 0.4)))
    t = T(0.42)
    Save("boing", np.sin(math_tau * np.cumsum(230 + 300 * t + 70 * np.sin(math_tau * 15 * t) * np.exp(-t * 5)) / RATE) * Env(t, 0.004, 8) + 0.3 * np.sin(math_tau * np.cumsum(460 + 600 * t) / RATE) * Env(t, 0.004, 14))
    Save("splash", Lay(0.7, (0, Hiss(0.6, 2600, 300, 0.004, 9), 1), (0.03, Sweep(300, 900, 0.12, 16), 0.5), (0.14, Sweep(500, 1300, 0.09, 24), 0.35), (0.24, Sweep(420, 1000, 0.08, 24), 0.25)))
    Save("land", Lay(0.18, (0, Drum(110, 0.17), 1), (0, Hiss(0.1, 2600, 200, 0.002, 40), 0.6)))
    Save("sink", Lay(1.2, *[(i * i * 0.004 + i * 0.045, Wood(520 - i * 30, 0.1), 0.8 - i * 0.12) for i in range(5)], *[(0.2 + i * 0.075, Chime(n, 0.75), 0.42) for i, n in enumerate((79, 83, 86, 91))]))
    Save("lose_cup", Lay(0.9, *[(i * 0.13, Chime(n, 0.6), 0.6) for i, n in enumerate((74, 70, 65))], (0, Drum(80, 0.3), 0.6)))
    Save("lip", Lay(0.25, (0, Wood(600, 0.1), 0.8), (0.07, Wood(820, 0.1), 0.6), (0.13, Wood(1000, 0.1), 0.35)))
    Save("hatch", Lay(0.42, (0, Hiss(0.05, 6000, 1300, 0.0005, 90), 0.7), (0.03, Sweep(280, 760, 0.09, 14), 1), (0.12, Sweep(340, 900, 0.09, 14), 0.8), (0.21, Sweep(420, 1050, 0.1, 14), 0.7)))
    Save("grow", Lay(0.5, (0, Sweep(150, 520, 0.42, 5, 1.6), 1), (0, Hiss(0.4, 2400, 500, 0.12, 9), 0.4), (0.34, Wood(700), 0.6)))
    Save("tee", Lay(0.3, (0, Wood(420, 0.15), 1), (0.09, Wood(560, 0.15), 1), (0, Drum(100, 0.1), 0.5)))
    Save("spit", Lay(0.2, (0, Sweep(900, 260, 0.13, 20), 1), (0, Hiss(0.09, 5000, 900, 0.002, 45), 0.7)))
    for i in range(3):
        Save(f"bite{i}", Lay(0.1, (0, Hiss(0.04, 5200 + i * 900, 1400, 0.0008, 100), 1), (0.03, Hiss(0.05, 4200 + i * 700, 1100, 0.0008, 90), 0.8), (0, Wood(1500 + i * 260, 0.04), 0.3)))
    Save("squish", Lay(0.26, (0, Hiss(0.16, 1800, 250, 0.003, 26), 1), (0, Sweep(420, 90, 0.2, 14), 0.8)))
    Save("blast", Lay(1.1, (0, Drum(52, 0.7), 1), (0, Hiss(1.0, 1500, None, 0.002, 6), 1), (0, Hiss(0.12, 7000, 1500, 0.0005, 40), 0.6), (0.01, Sweep(190, 34, 0.5, 6), 0.8)))
    Save("order", Lay(0.16, (0, Chime(76, 0.15), 0.6), (0.05, Chime(83, 0.11), 0.6)))
    Save("select", Lay(0.08, (0, Chime(81, 0.08), 1)))
    Save("hover", Wood(1300, 0.05))
    Save("click", Lay(0.14, (0, Wood(850, 0.1), 1), (0.035, Wood(1270, 0.1), 0.8)))
    Save("deny", Lay(0.22, (0, Reed(50, 0.05), 0.5), (0.09, Reed(47, 0.08), 0.5)))
    Save("alarm", Lay(0.62, (0, Reed(69, 0.1), 0.5), (0.16, Reed(74, 0.1), 0.5), (0.32, Reed(69, 0.16), 0.5)))
    Save("queenhit", Lay(0.6, (0, Drum(60, 0.5), 1), (0, Hiss(0.3, 2200, 300, 0.002, 14), 0.6), (0.05, Sweep(700, 300, 0.3, 8), 0.5)))
    Save("bell", Lay(1.6, *[(i * 0.36, Chime(72, 0.9), 0.8) for i in range(3)]))
    t = T(3.4)
    chug = np.sign(np.sin(math_tau * 27 * t)) * 0.5 + np.sin(math_tau * 54 * t + np.sin(math_tau * 13.5 * t))
    Save("mower", Filter(chug + Noise(3.41)[:len(t)] * 0.5 * (np.sin(math_tau * 27 * t) > 0), low=900) * np.clip(np.minimum(t * 1.4, (3.4 - t) * 1.2), 0, 1), 0.8)
    Save("star", Lay(0.8, (0, Chime(84, 0.7), 1), (0.07, Chime(91, 0.7), 0.8)))
    Save("rush", Lay(1.0, *[(i * 0.08, Chime(n, 0.7), 0.5) for i, n in enumerate((67, 71, 74, 79, 83, 86))]))


os.makedirs(OUT, exist_ok=True)
MenuTheme()
SkirmishTheme()
WarTheme()
Jingles()
Effects()
