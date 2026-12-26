"""Synthesises every sound in game/tilldeath/audio. Run from the repo root: python game/tilldeath/tools/make_audio.py (needs numpy).

Music is written as stems of exactly equal length, so the game can fade layers in and out while they stay in time.
Anything ringing past the end of a loop is folded back onto its start, which makes the loop seamless."""
import os
import wave

import numpy as np

RATE = 22050
OUT = "game/tilldeath/audio"
rng = np.random.default_rng(5)
NOTES = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "Bb": 10, "B": 11}


def Freq(note):
    if isinstance(note, str):
        note = NOTES[note[:-1]] + 12 * (int(note[-1]) + 1)
    return 440 * 2 ** ((note - 69) / 12)


def Midi(note):
    return NOTES[note[:-1]] + 12 * (int(note[-1]) + 1)


def T(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def Save(data, name, peak):
    data = np.asarray(data, float)
    data = data / max(1e-9, np.abs(data).max()) * peak
    with wave.open(f"{OUT}/{name}.wav", "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((data * 32767).astype("<i2").tobytes())


def Lowpass(x, cutoff):
    spectrum = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    return np.fft.irfft(spectrum / (1 + (f / cutoff) ** 4) ** 0.5, len(x))


def Highpass(x, cutoff):
    return x - Lowpass(x, cutoff)


# ------------------------------------------------------------------------------------------------- instruments
_cache = {}


def Pluck(note, length=0.9, bright=0.5, decay=0.994):
    """Karplus-Strong string, for banjo and bass."""
    key = ("p", note, length, bright, decay)
    if key in _cache:
        return _cache[key]
    period = int(RATE / Freq(note))
    buffer = np.random.default_rng(int(period)).uniform(-1, 1, period)
    for _ in range(int((1 - bright) * 6)):
        buffer = 0.5 * (buffer + np.roll(buffer, 1))
    out = np.zeros(int(length * RATE))
    for start in range(0, len(out), period):
        chunk = out[start:start + period]
        chunk[:] = buffer[:len(chunk)]
        buffer = decay * 0.5 * (buffer + np.roll(buffer, 1))
    out -= out.mean()
    fade = min(len(out), int(0.05 * RATE))
    out[-fade:] *= np.linspace(1, 0, fade)
    out /= np.abs(out).max()
    _cache[key] = out
    return out


def Bone(note, length=0.5):
    """A xylophone made of ribs: a sine, its 4th partial, and a knock."""
    t = T(length)
    f = Freq(note)
    out = np.sin(2 * np.pi * f * t) * np.exp(-t * 9) + 0.35 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 26)
    out += 0.25 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t * 60)
    return out


def Fiddle(note, length):
    t = T(length)
    f = Freq(note) * (1 + 0.006 * np.sin(2 * np.pi * 5.4 * t) * np.minimum(1, t * 4))
    phase = 2 * np.pi * np.cumsum(f) / RATE
    out = sum(np.sin(phase * k) / k ** 1.25 for k in range(1, 9))
    return out * np.minimum(1, t / 0.05) * np.minimum(1, (length - t) / 0.09)


def Kick():
    t = T(0.22)
    return np.sin(2 * np.pi * (46 * t + 34 * (1 - np.exp(-t * 34)) / 34 * 2.2)) * np.exp(-t * 17)


def Brush(length=0.12, cutoff=2600):
    t = T(length)
    return Highpass(rng.uniform(-1, 1, len(t)), cutoff) * np.exp(-t * 32) * np.minimum(1, t / 0.004)


def Clack(pitch=1500):
    t = T(0.07)
    return (np.sin(2 * np.pi * pitch * t) + 0.6 * np.sin(2 * np.pi * pitch * 1.71 * t)) * np.exp(-t * 85)


class Track:
    def __init__(self, beats, bpm):
        self.beat = 60 / bpm
        self.data = np.zeros(int(round(beats * self.beat * RATE)))

    def Add(self, beat, sound, volume=1.0):
        start = int(round(beat * self.beat * RATE))
        index = (start + np.arange(len(sound))) % len(self.data)     # Tails wrap round to the start.
        np.add.at(self.data, index, sound * volume)


CHORDS = {"Dm": ("D", "F", "A"), "C": ("C", "E", "G"), "Bb": ("Bb", "D", "F"), "Gm": ("G", "Bb", "D"), "A": ("A", "C#", "E"),
          "F": ("F", "A", "C"), "Em": ("E", "G", "B"), "B": ("B", "Eb", "F#"), "Am": ("A", "C", "E"), "G": ("G", "B", "D"),
          "D": ("D", "F#", "A"), "E": ("E", "G#", "B")}


def ChordNotes(chord, low):
    """Chord tones as midi notes, rising from `low`."""
    pitches = [NOTES[n] for n in CHORDS[chord]]
    return [m for m in range(low, low + 30) if m % 12 in pitches]


def FieldSong(name, bpm, bars, melody, swing):
    beats = len(bars) * 4
    base, tune, drums = Track(beats, bpm), Track(beats, bpm), Track(beats, bpm)
    rolls = [(0, 2, 1, 3, 0, 2, 1, 4), (0, 1, 2, 3, 4, 3, 2, 1), (0, 3, 1, 2, 0, 4, 2, 3)]
    for bar, chord in enumerate(bars):
        at = bar * 4
        high = ChordNotes(chord, 55)
        low = ChordNotes(chord, 36)
        root = min(m for m in low if m % 12 == NOTES[CHORDS[chord][0]])
        fifth = min(m for m in low if m % 12 == NOTES[CHORDS[chord][2]])
        for i, step in enumerate(rolls[bar % 3]):
            off = i / 2 + (swing if i % 2 else 0)
            base.Add(at + off, Pluck(high[step], 0.7, 0.75, 0.988), 0.42 if i % 4 else 0.6)
        base.Add(at, Pluck(root, 1.0, 0.1, 0.996), 1.0)
        base.Add(at + 2, Pluck(fifth, 0.9, 0.1, 0.996), 0.85)
        if bar % 4 == 3:
            base.Add(at + 3, Pluck(root + 2, 0.4, 0.1), 0.6)
        for beat in range(4):
            drums.Add(at + beat, Brush(0.1), 0.35)
            drums.Add(at + beat + 0.5 + swing, Brush(0.07, 4000), 0.28)
            if beat % 2 == 0:
                drums.Add(at + beat, Kick(), 0.95)
            else:
                drums.Add(at + beat, Brush(0.2, 1200), 0.8)
        drums.Add(at + 1.5 + swing, Clack(1350), 0.28)
        drums.Add(at + 3.5 + swing, Clack(1700), 0.24)
        if bar % 8 == 7:
            for i in range(4):
                drums.Add(at + 3 + i / 4, Clack(1100 + i * 200), 0.32)
    beat = 0
    for token in melody.split():
        note, length = token.split(":")
        length = float(length)
        if note != "-":
            tune.Add(beat + (swing if beat % 1 else 0), Bone(Midi(note) + 12, 0.6), 0.8)
            tune.Add(beat + (swing if beat % 1 else 0), Bone(Midi(note), 0.6), 0.45)
            if length >= 1:
                tune.Add(beat, Lowpass(Fiddle(Midi(note), length * tune.beat), 3000), 0.17)
        beat += length
    assert abs(beat - beats) < 1e-6, (name, beat, beats)
    Save(base.data, f"{name}_base", 0.62)
    Save(tune.data, f"{name}_tune", 0.5)
    Save(drums.data, f"{name}_drums", 0.45)


def Music():
    a = "D4:1 F4:.5 G4:.5 A4:1 F4:1 A4:.5 G4:.5 F4:.5 G4:.5 D4:2 E4:1 G4:.5 A4:.5 C5:1 G4:1 E4:.5 F4:.5 E4:.5 C4:.5 E4:2 "
    a1 = "F4:1 D4:.5 F4:.5 Bb4:1 A4:1 G4:.5 A4:.5 Bb4:.5 G4:.5 D4:2 C#4:1 E4:.5 G4:.5 A4:1 E4:1 A4:.5 G4:.5 E4:.5 C#4:.5 A3:2 "
    a2 = "F4:1 D4:.5 F4:.5 Bb4:1 D5:1 C5:.5 Bb4:.5 A4:.5 G4:.5 Bb4:2 A4:1 C#5:.5 E5:.5 C#5:1 A4:1 G4:.5 F4:.5 E4:.5 C#4:.5 D4:2 "
    b = "A4:1.5 C5:.5 A4:1 F4:1 G4:1.5 E4:.5 C4:2 Bb4:1.5 D5:.5 Bb4:1 G4:1 A4:1.5 F4:.5 D4:2 "
    b1 = "Bb4:1 A4:.5 G4:.5 F4:1 D4:1 E4:1 G4:.5 C5:.5 E5:2 A4:.5 E5:.5 C#5:.5 A4:.5 G4:.5 E4:.5 C#4:.5 E4:.5 A4:2 -:2 "
    chordsA = "Dm Dm C C Bb Gm A A".split()
    FieldSong("field1", 122, chordsA * 2 + "F C Gm Dm Bb C A A".split(), a + a1 + a + a2 + b + b1, 0.1)

    c = "E4:.5 E4:.5 G4:.5 B4:.5 E5:1 B4:1 G4:.5 F#4:.5 E4:.5 G4:.5 E4:2 F#4:.5 B4:.5 Eb5:.5 B4:.5 F#4:1 Eb4:1 E4:.5 G4:.5 F#4:.5 Eb4:.5 E4:2 "
    c1 = "C5:1 G4:.5 E4:.5 G4:1 C5:1 A4:.5 C5:.5 E5:.5 C5:.5 A4:2 B4:1 F#4:.5 A4:.5 B4:1 Eb5:1 F#5:.5 Eb5:.5 B4:.5 A4:.5 F#4:2 "
    c2 = "C5:1 G4:.5 E4:.5 G4:1 C5:1 A4:.5 C5:.5 E5:.5 C5:.5 A4:2 B4:.5 A4:.5 F#4:.5 Eb4:.5 B3:1 Eb4:1 F#4:.5 A4:.5 G4:.5 F#4:.5 E4:2 "
    d = "B4:1 D5:1 G5:1 D5:1 F#5:1.5 E5:.5 D5:2 C5:1 E5:1 A4:1 C5:1 B4:1.5 G4:.5 E4:2 "
    d1 = "G4:.5 C5:.5 E5:.5 C5:.5 G4:1 E4:1 C5:.5 B4:.5 A4:.5 G4:.5 E4:2 Eb4:.5 F#4:.5 B4:.5 F#4:.5 A4:.5 F#4:.5 Eb4:.5 F#4:.5 B4:2 -:2 "
    FieldSong("field2", 134, "Em Em B Em C Am B B".split() * 2 + "G D Am Em C C B B".split(), c + c1 + c + c2 + d + d1, 0.08)

    # The menu waltz
    chords = "Am E Am Am Dm Am E Am F C Dm Am Dm Am E Am".split()
    track = Track(len(chords) * 3, 104)
    for bar, chord in enumerate(chords):
        high, low = ChordNotes(chord, 55), ChordNotes(chord, 36)
        root = min(m for m in low if m % 12 == NOTES[CHORDS[chord][0]])
        track.Add(bar * 3, Pluck(root, 1.5, 0.1, 0.997), 0.95)
        for beat in (1, 2):
            for i in range(3):
                track.Add(bar * 3 + beat + i * 0.03, Pluck(high[i + (bar % 2)], 0.8, 0.5, 0.99), 0.26)
    tune = ("A4:1 C5:1 E5:1 D5:1.5 C5:.5 B4:1 C5:1 A4:1 E4:1 A4:3 F4:1 A4:1 D5:1 C5:1.5 B4:.5 A4:1 G#4:1 B4:1 E5:1 A4:3 "
            "A4:1 C5:1 F5:1 E5:2 G4:1 F4:1 A4:1 D5:1 C5:2 E4:1 F4:1 D5:1 F5:1 E5:1.5 D5:.5 C5:1 B4:1 G#4:1 E4:1 A4:3")
    beat = 0
    for token in tune.split():
        note, length = token.split(":")
        track.Add(beat, Bone(Midi(note) + 12, 0.9), 0.55)
        track.Add(beat, Lowpass(Fiddle(Midi(note), float(length) * track.beat), 2200), 0.12)
        beat += float(length)
    assert beat == len(chords) * 3
    Save(track.data, "menu", 0.6)


# ------------------------------------------------------------------------------------------------- effects
def Sweep(start, end, length, shape="sine", curve=1.0):
    t = T(length)
    f = start + (end - start) * (t / length) ** curve
    phase = 2 * np.pi * np.cumsum(f) / RATE
    wave_ = np.sin(phase)
    if shape == "square":
        wave_ = np.tanh(wave_ * 5)
    elif shape == "tri":
        wave_ = 2 / np.pi * np.arcsin(wave_)
    return wave_ * np.minimum(1, t / 0.004) * np.minimum(1, (length - t) / (length * 0.5))


def Noise(length, low, high, decay):
    t = T(length)
    return Highpass(Lowpass(rng.uniform(-1, 1, len(t)), high), low) * np.exp(-t * decay) * np.minimum(1, t / 0.003)


def Mix(length, *parts):
    out = np.zeros(int(length * RATE))
    for at, sound, volume in parts:
        start = int(at * RATE)
        sound = sound[:len(out) - start]
        out[start:start + len(sound)] += sound * volume
    fade = int(0.01 * RATE)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out


def Effects():
    Save(Mix(.16, (0, Sweep(300, 620, .15, "tri"), 1), (0, Noise(.05, 1500, 6000, 60), .2)), "jump", .34)
    Save(Mix(.12, (0, Noise(.12, 80, 900, 40), 1), (0, Sweep(150, 70, .08), .7)), "land", .3)
    Save(Mix(.3, (0, Sweep(180, 640, .12, "tri"), .8), (.03, Pluck("D5", .25, .8), .5), (.02, Noise(.09, 1200, 7000, 40), .4)), "pick", .5)
    Save(Mix(.34, (0, Sweep(120, 760, .3, "sine", .6), 1), (0, Sweep(124, 380, .2, "tri"), .5)), "bounce", .5)
    Save(Mix(.3, (0, Noise(.1, 100, 1400, 35), 1), (.08, Noise(.1, 100, 1100, 35), .7), (.12, Bone("A4", .18), .4)), "plant", .45)
    rattle = [(0.02 + i * 0.045 + rng.uniform(0, .02), Clack(rng.uniform(700, 1900)), .8 - i * .06) for i in range(11)]
    Save(Mix(.65, (0, Noise(.16, 60, 1800, 22), 1), (0, Sweep(260, 60, .25, "tri"), .8), *rattle), "die", .6)
    for i, note in enumerate(("D4", "A4", "D5")):
        Save(Mix(.35, (0, Sweep(90 + i * 40, 420 + i * 120, .1, "sine"), .8), (.06, Bone(note, .3), .8)), f"grow{i + 1}", .45)
    Save(Mix(.8, (0, Bone("D5", .5), .7), (.07, Bone("F#5", .5), .7), (.14, Bone("A5", .6), .8), (.21, Bone("D6", .6), .6)), "ripe", .45)
    Save(Mix(.4, (0, Noise(.3, 60, 700, 10) * (1 + np.sin(T(.3) * 130)), 1), (0, Sweep(90, 200, .3), .4)), "compost", .4)
    Save(Mix(.5, (0, Bone("A5", .4), .8), (.06, Bone("D6", .4), .8), (0, Noise(.08, 200, 1500, 40), .7)), "deliver", .5)
    bell = sum(np.sin(2 * np.pi * 587 * r * T(1.6)) * np.exp(-T(1.6) * d) * v
               for r, d, v in ((1, 2.6, 1), (2.01, 3.4, .6), (2.76, 4.5, .5), (5.4, 8, .3), (.5, 2.2, .5)))
    Save(Mix(1.7, (0, bell, 1), (.22, bell[:-6000], .7)), "bell", .55)
    Save(Mix(.42, (0, Noise(.4, 300, 5200, 8), 1), (0, Sweep(900, 200, .35, "tri"), .5), (0, Sweep(110, 60, .3, "square"), .35)), "dash", .5)
    Save(Mix(.05, (0, Clack(1250), 1)), "move", .25)
    Save(Mix(.25, (0, Bone("D5", .2), .8), (.05, Bone("A5", .2), .8)), "confirm", .4)
    Save(Mix(.2, (0, Bone("A4", .2), .8), (.05, Bone("D4", .15), .8)), "back", .35)
    Save(Mix(.25, (0, Sweep(170, 130, .1, "square"), 1), (.11, Sweep(140, 100, .12, "square"), 1)), "deny", .28)
    Save(Mix(.08, (0, Pluck("A5", .08, .9), 1)), "swap", .3)
    Save(Mix(.4, (0, Noise(.35, 80, 1300, 11), 1), (.05, Noise(.1, 400, 2500, 30), .6)), "crumble", .4)
    Save(Mix(.14, (0, Bone("E6", .12), .9), (.03, Bone("B6", .1), .6)), "coin", .3)
    Save(Mix(.5, (0, Bone("E5", .3), .7), (.07, Bone("G#5", .3), .7), (.14, Bone("B5", .3), .8), (.2, Bone("E6", .3), .6), (0, Noise(.1, 2000, 8000, 40), .3)), "buy", .45)
    Save(Mix(.7, (0, Sweep(62, 62, .65), .9), (.05, Bone("D3", .5), .8), (.05, Bone("A3", .5), .5)), "dawn", .3)
    win = [(i * .11, Pluck(n, .9, .75), .7) for i, n in enumerate(("D4", "F#4", "A4", "D5", "A4", "D5", "F#5"))]
    win += [(i * .11, Bone(n, .6), .6) for i, n in enumerate(("D5", "F#5", "A5", "D6", "A5", "D6", "F#6"))]
    Save(Mix(2.0, *win, (.88, Pluck("D3", 1.0, .2), 1), (.88, Bone("D6", .9), .5), (.88, bell, .25)), "win", .6)
    lose = [(i * .24, Lowpass(Fiddle(n, .3 if i < 3 else 1.2), 1800), .5) for i, n in enumerate(("D4", "C#4", "C4", "B3"))]
    Save(Mix(2.1, *lose, *[(i * .24, Pluck(n, .8, .2), .7) for i, n in enumerate(("D3", "C#3", "C3", "B2"))]), "lose", .55)
    Save(Mix(.35, (0, Noise(.3, 900, 3500, 12) * np.sign(np.sin(T(.3) * 2 * np.pi * 95)), 1), (0, Sweep(900, 620, .25, "square"), .3)), "caw", .3)
    Save(Mix(.4, (0, Bone("B5", .3), .8), (.08, Bone("E6", .35), .9)), "star", .45)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    Effects()
    Music()
    print("Audio written to", OUT)
