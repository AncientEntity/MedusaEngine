"""Synthesises every sound and the four music layers into game/hushpuppies/audio.
Needs numpy. Run from the repo root: python game/hushpuppies/tools/makeaudio.py

The music layers are the same length and written into a circular buffer: a note that rings past the end carries on at
the start, so each loops without a seam and they always line up.
"""
import os
import wave

import numpy as np

RATE = 22050
OUT = "game/hushpuppies/audio"
rng = np.random.default_rng(7)


def Write(name, data, peak, isLoop=False):
    data = np.array(data, dtype=float)
    if not isLoop:      # Take the click off both ends
        fade = np.linspace(0, 1, 30)
        data[:30] *= fade
        data[-30:] *= fade[::-1]
    data = data / (np.max(np.abs(data)) + 1e-9) * peak
    samples = np.round(data * 32767).astype("<i2")
    with wave.open(f"{OUT}/{name}.wav", "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(samples.tobytes())


def T(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def Hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def Filter(signal, low=0, high=RATE):
    """A soft edged band pass, done in one go."""
    spectrum = np.fft.rfft(signal)
    f = np.fft.rfftfreq(len(signal), 1 / RATE) + 1e-6
    gain = 1 / (1 + (f / high) ** 6)
    if low:
        gain *= 1 / (1 + (low / f) ** 6)
    return np.fft.irfft(spectrum * gain, len(signal))


def Noise(seconds, low=0, high=RATE):
    return Filter(rng.uniform(-1, 1, int(seconds * RATE)), low, high)


def Env(length, attack=0.004, release=0.02):
    env = np.ones(length)
    a, r = max(1, int(attack * RATE)), max(1, int(release * RATE))
    a, r = min(a, length // 2), min(r, length // 2)
    env[:a] = np.linspace(0, 1, a)
    env[-r:] *= np.linspace(1, 0, r)
    return env


def Sweep(points, seconds, shape=np.sin):
    """A tone whose pitch follows (time fraction, Hz) points."""
    t = np.linspace(0, 1, int(seconds * RATE))
    f = np.interp(t, [p[0] for p in points], [p[1] for p in points])
    return shape(2 * np.pi * np.cumsum(f) / RATE)


def Soft(phase):    # Between a sine and a saw
    return np.sin(phase) + 0.45 * np.sin(2 * phase) + 0.25 * np.sin(3 * phase) + 0.12 * np.sin(4 * phase)


def Mix(*parts):
    """(start seconds, signal, gain)"""
    length = max(int(start * RATE) + len(signal) for start, signal, _ in parts)
    out = np.zeros(length)
    for start, signal, gain in parts:
        i = int(start * RATE)
        out[i:i + len(signal)] += signal * gain
    return out


# ---- Instruments ----

def Pluck(midi, seconds=0.7):       # Upright bass
    t = T(seconds)
    f = Hz(midi)
    body = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) * np.exp(-t * 7) + 0.25 * np.sin(6 * np.pi * f * t) * np.exp(-t * 12)
    thump = Noise(0.03, 100, 900)
    out = body * np.exp(-t * 4.2) * Env(len(t), 0.004, 0.08)
    out[:len(thump)] += thump * np.linspace(0.35, 0, len(thump))
    return out


def Vibe(midi, seconds=1.4):
    t = T(seconds)
    f = Hz(midi)
    out = np.sin(2 * np.pi * f * t) * np.exp(-t * 2.6) + 0.28 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 9)
    return out * (1 + 0.18 * np.sin(2 * np.pi * 5.5 * t)) * Env(len(t), 0.003, 0.2)


def Reed(midi, seconds):            # Clarinet, more or less
    t = T(seconds)
    f = Hz(midi)
    bend = 1 - 0.018 * np.exp(-t * 26)
    vibrato = 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.clip((t - 0.18) * 5, 0, 1)
    phase = 2 * np.pi * np.cumsum(f * (bend + vibrato)) / RATE
    out = np.sin(phase) + 0.32 * np.sin(3 * phase) + 0.13 * np.sin(5 * phase) + 0.05 * np.sin(2 * phase)
    return out * Env(len(t), 0.025, 0.07)


def Marimba(midi, seconds=0.35):
    t = T(seconds)
    f = Hz(midi)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 11) + 0.3 * np.sin(2 * np.pi * f * 3.9 * t) * np.exp(-t * 32)) * Env(len(t), 0.002, 0.04)


def Brass(midi, seconds=0.2):
    t = T(seconds)
    f = Hz(midi)
    out = sum(np.sin(2 * np.pi * f * n * t + n) / n * np.exp(-t * n * 1.6) for n in range(1, 9))
    return out * Env(len(t), 0.012, 0.05)


def Snap():
    t = T(0.12)
    return Noise(0.12, 1400, 3600) * np.exp(-t * 55) + 0.5 * np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 90)


def Brush(seconds=0.1, bright=9000):
    t = T(seconds)
    return Noise(seconds, 4500, bright) * np.exp(-t * 34) * Env(len(t), 0.004, 0.01)


def Drum(f, seconds=0.35):
    t = T(seconds)
    return np.sin(2 * np.pi * (f * t + f * 0.05 * (1 - np.exp(-t * 30)))) * np.exp(-t * 11) * Env(len(t), 0.002, 0.03)


# ---- Music ----

BEAT = 12720            # Samples: about 104 beats a minute
BEATS = 64
SWING = 0.64            # Where the off beat falls

# One chord per bar: (root of the bass, chord tones for the marimba and stabs)
DM, GM, BB, A7, C7, F, EM = (38, [62, 65, 69]), (43, [62, 67, 70]), (34, [62, 65, 68]), (33, [61, 64, 67]), (36, [60, 64, 70]), (41, [60, 65, 69]), (40, [62, 67, 70])
BARS = [DM, DM, GM, DM, BB, A7, DM, A7, GM, C7, F, BB, EM, A7, DM, A7]
THIRD = {id(DM): 3, id(GM): 3, id(BB): 4, id(A7): 4, id(C7): 4, id(F): 4, id(EM): 3}


class Layer:
    def __init__(self):
        self.data = np.zeros(BEAT * BEATS)

    def Add(self, beat, signal, gain):
        whole = int(beat)
        part = beat - whole
        if abs(part - 0.5) < 0.01:
            part = SWING
        start = int((whole + part) * BEAT)
        index = (start + np.arange(len(signal))) % len(self.data)
        np.add.at(self.data, index, signal * gain)


def Music():
    bass = Layer()
    for bar, chord in enumerate(BARS):
        root, third = chord[0], THIRD[id(chord)]
        ahead = BARS[(bar + 1) % 16][0]
        fifth = 7 if chord is not EM else 6
        # Walk up the chord, then lean into the next root from a semitone away
        line = [root, root + third, root + fifth, ahead + (1 if ahead <= root + 2 else -1)]
        if bar % 4 == 1:
            line = [root + 12, root + 10, root + 7, ahead + 1]
        for i, note in enumerate(line):
            while note < 31:
                note += 12
            bass.Add(bar * 4 + i, Pluck(note), 0.8 if i % 2 else 1.0)
        if bar % 4 == 3:
            bass.Add(bar * 4 + 3.5, Pluck(line[3], 0.3), 0.55)
        for i in (1, 3):
            bass.Add(bar * 4 + i, Snap(), 0.42)
        for i in range(4):
            bass.Add(bar * 4 + i, Brush(), 0.13)
            if i % 2:
                bass.Add(bar * 4 + i + 0.5, Brush(0.06), 0.11)

    # (beat, note, length in beats). Tiptoe phrases, with room to breathe.
    tune = [(0.5, 69, .4), (1, 70, .4), (1.5, 69, .4), (2.5, 65, 1.2), (4.5, 69, .4), (5, 70, .4), (5.5, 69, .4), (6.5, 74, 1.3),
            (8.5, 74, .4), (9, 72, .4), (9.5, 70, .4), (10.5, 67, 1.2), (12.5, 65, .4), (13, 67, .4), (13.5, 68, .4), (14, 69, 1.7),
            (16.5, 68, .4), (17, 70, .4), (17.5, 74, .4), (18.5, 77, 1.2), (20.5, 76, .4), (21, 73, .4), (21.5, 70, .4), (22.5, 67, 1.2),
            (24.5, 65, .4), (25, 64, .4), (25.5, 65, .4), (26.5, 62, 1.4), (30, 73, .4), (30.5, 76, .4), (31, 79, .8),
            (32, 77, 1.4), (33.5, 74, .4), (34.5, 70, 1.2), (36, 76, 1.4), (37.5, 72, .4), (38.5, 70, 1.2),
            (40, 72, 1.4), (41.5, 69, .4), (42.5, 65, 1.2), (44.5, 68, .4), (45, 70, .4), (45.5, 74, .4), (46.5, 77, 1.2),
            (48.5, 79, .4), (49, 77, .4), (49.5, 76, .4), (50.5, 74, 1.2), (52.5, 73, .4), (53, 76, .4), (53.5, 73, .4), (54.5, 69, 1.2),
            (56.5, 65, .4), (57, 64, .4), (57.5, 63, .4), (58.5, 62, 2.0)]
    melody = Layer()
    for index, (beat, note, length) in enumerate(tune):
        melody.Add(beat, Reed(note, length * BEAT / RATE), 0.5)
    for bar, chord in enumerate(BARS):      # Vibraphone answers
        for i, note in enumerate(chord[1]):
            melody.Add(bar * 4 + 3.5, Vibe(note + 12), 0.15)
        if bar % 2:
            melody.Add(bar * 4, Vibe(chord[1][0] + 12), 0.2)

    sizzle = Layer()    # While something cooks: busy marimba and shakers
    pattern = [0, 1, 2, 1, 0, 2, 1, 2]
    for bar, chord in enumerate(BARS):
        for i in range(8):
            note = chord[1][pattern[(i + bar) % 8]] + 12
            sizzle.Add(bar * 4 + i / 2, Marimba(note), 0.5 if i % 2 else 0.75)
        for i in range(8):
            sizzle.Add(bar * 4 + i / 2, Brush(0.07, 10500), 0.35 if i % 2 else 0.18)
        sizzle.Add(bar * 4 + 2.5, Drum(330, 0.12), 0.3)

    danger = Layer()    # A dog on the case: toms and stabs
    for bar, chord in enumerate(BARS):
        for i, f in enumerate((92, 92, 116, 92, 92, 116, 138, 116)):
            danger.Add(bar * 4 + i / 2, Drum(f), 0.95 if i % 4 == 0 else 0.6)
        for beat in ((0, 1.5, 3) if bar % 2 == 0 else (0.5, 2, 2.5)):
            for note in chord[1]:
                danger.Add(bar * 4 + beat, Brass(note - 12), 0.24)
            danger.Add(bar * 4 + beat, Brass(chord[1][0] - 11), 0.12)
        for i in range(4):
            danger.Add(bar * 4 + i, Brush(0.12), 0.35)
    for name, layer, peak in (("bass", bass, 0.62), ("melody", melody, 0.34), ("sizzle", sizzle, 0.28), ("danger", danger, 0.46)):
        Write("music_" + name, layer.data, peak, isLoop=True)


# ---- Effects ----

def Bark(low, high, seconds, growl):
    t = T(seconds)
    tone = Sweep([(0, low), (0.18, high), (1, low * 0.7)], seconds, Soft)
    rough = Noise(seconds, low * 1.5, 3200)
    return (tone * 0.8 + rough * growl) * np.exp(-t * 9 / seconds * 0.35) * Env(len(t), 0.006, 0.05)


def Meow(points, seconds):
    tone = Sweep(points, seconds, Soft)
    t = np.linspace(0, 1, len(tone))
    return tone * np.sin(np.pi * t ** 0.7) * (1 + 0.1 * np.sin(2 * np.pi * 24 * t * seconds))


def Notes(notes, step, instrument=Vibe, length=0.7, gain=0.6):
    return Mix(*[(i * step, instrument(note, length), gain) for i, note in enumerate(notes)])


def Effects():
    for i in range(3):
        t = T(0.05)
        Write(f"step{i}", Noise(0.05, 200, 700 + i * 120) * np.exp(-t * 70), 0.5)
        t = T(0.08)
        Write(f"run{i}", Noise(0.08, 150, 1300 + i * 200) * np.exp(-t * 45) + 0.7 * Drum(120 + i * 12, 0.08), 0.6)
        t = T(0.13)
        Write(f"chop{i}", Noise(0.13, 700, 5000) * np.exp(-t * 75) + 0.8 * Drum(210 + i * 22, 0.13), 0.75)
        t = T(0.12)
        Write(f"munch{i}", Noise(0.12, 400, 2400 + i * 300) * np.exp(-t * 26) * (1 + np.sin(2 * np.pi * 60 * t)), 0.55)
    Write("pick", Sweep([(0, 420), (1, 760)], 0.09) * Env(int(0.09 * RATE), 0.004, 0.05), 0.4)
    Write("place", Mix((0, Drum(180, 0.12), 0.8), (0, Noise(0.03, 500, 3000), 0.3)), 0.5)
    t = T(0.6)
    Write("pan", Mix((0, Noise(0.6, 2500, 9000) * np.exp(-t * 5.5), 0.8), (0, Marimba(74, 0.4), 0.3)), 0.5)
    Write("ready", Mix((0, Vibe(88, 0.9), 0.7), (0.09, Vibe(93, 1.0), 0.7)), 0.5)
    Write("burnt", Mix((0, Sweep([(0, 320), (1, 130)], 0.6, Soft) * Env(int(0.6 * RATE), 0.01, 0.3), 0.5), (0, Noise(0.6, 1500, 6000) * np.exp(-t * 4), 0.5)), 0.6)
    t = T(0.35)
    lid = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, d in ((1240, 14), (2310, 18), (3370, 22), (4480, 30)))
    Write("lid", lid * Env(len(t), 0.002, 0.05), 0.35)
    Write("throw", Noise(0.22, 500, 2600) * np.sin(np.pi * np.linspace(0, 1, int(0.22 * RATE))) ** 2, 0.4)
    Write("land", Mix((0, Drum(140, 0.14), 0.9), (0.01, Noise(0.05, 400, 2500), 0.3)), 0.6)
    t = T(0.3)
    Write("door_open", Sweep([(0, 210), (0.5, 330), (1, 290)], 0.3, Soft) * np.sin(np.pi * np.linspace(0, 1, len(t))) * (0.6 + 0.4 * np.sin(2 * np.pi * 38 * t)), 0.25)
    Write("door_shut", Mix((0, Drum(96, 0.25), 1), (0, Noise(0.06, 200, 1500), 0.5), (0.07, Noise(0.02, 1500, 5000), 0.3)), 0.6)
    ramp = np.linspace(0, 1, int(0.7 * RATE))
    Write("fan_on", Mix((0, Snap(), 0.5), (0.03, Noise(0.7, 200, 1800) * np.sin(np.pi * ramp) * (0.4 + 0.6 * ramp), 0.6), (0.03, Sweep([(0, 70), (1, 170)], 0.7) * np.sin(np.pi * ramp), 0.35)), 0.5)
    Write("fan_off", Mix((0, Snap(), 0.5), (0.03, Noise(0.7, 200, 1400) * np.sin(np.pi * ramp) * (1 - ramp), 0.6), (0.03, Sweep([(0, 170), (1, 60)], 0.7) * np.sin(np.pi * ramp), 0.35)), 0.5)
    t = T(0.55)
    Write("scrub", Noise(0.55, 1500, 7000) * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t)) ** 2 * Env(len(t), 0.02, 0.1), 0.45)
    Write("plate", Mix((0, lid * Env(len(lid), 0.002, 0.05), 0.12), (0.03, Notes([81, 86], 0.07), 0.7)), 0.5)
    Write("serve", Mix((0, Notes([74, 78, 81, 86], 0.075, length=1.1), 0.7), (0.3, Vibe(93, 1.2), 0.5), (0, Snap(), 0.4)), 0.65)
    Write("deny", Mix((0, Marimba(56, 0.15), 1), (0.09, Marimba(53, 0.2), 1)), 0.4)
    Write("meow", Meow([(0, 480), (0.35, 820), (1, 520)], 0.45), 0.45)
    Write("sniff", Mix(*[(i * 0.15, Noise(0.1, 900, 3600) * np.sin(np.pi * np.linspace(0, 1, int(0.1 * RATE))), 1) for i in range(3)]), 0.4)
    Write("notice", Mix((0, Marimba(69, 0.15), 0.8), (0.07, Marimba(76, 0.25), 1)), 0.45)
    Write("bark_low", Mix((0, Bark(150, 260, 0.2, 0.7), 1), (0.24, Bark(140, 235, 0.24, 0.8), 1)), 0.8)
    Write("bark_high", Mix(*[(i * 0.13, Bark(520, 880, 0.11, 0.35), 1) for i in range(4)]), 0.6)
    Write("bark_deep", Sweep([(0, 160), (0.3, 300), (0.75, 270), (1, 150)], 0.8, Soft) * np.sin(np.pi * np.linspace(0, 1, int(0.8 * RATE)) ** 0.7) + 0.2 * Noise(0.8, 300, 2000) * np.sin(np.pi * np.linspace(0, 1, int(0.8 * RATE))), 0.7)
    s = np.linspace(0, 1, int(0.9 * RATE))
    Write("yawn", (Sweep([(0, 240), (0.3, 360), (1, 130)], 0.9, Soft) * 0.7 + 0.4 * Noise(0.9, 400, 1800)) * np.sin(np.pi * s) ** 1.3, 0.45)
    Write("caught", Mix((0, Meow([(0, 700), (0.2, 1300), (1, 480)], 0.55), 0.8), (0, Noise(0.5, 300, 3500) * np.exp(-T(0.5) * 6), 0.7), (0, Drum(80, 0.4), 0.9), (0.12, Bark(150, 250, 0.2, 0.7), 0.6)), 0.85)
    Write("box", Mix((0, Noise(0.16, 250, 1700) * np.exp(-T(0.16) * 18), 1), (0.09, Noise(0.12, 200, 1300) * np.exp(-T(0.12) * 24), 0.8)), 0.5)
    Write("ticket", Mix(*[(i * 0.035, Noise(0.02, 1800, 6500), 0.5) for i in range(5)], (0.18, Vibe(86, 0.6), 0.6)), 0.4)
    Write("tick", Marimba(88, 0.08), 0.45)
    Write("start", Mix((0, Snap(), 0.7), (0.14, Snap(), 0.7), (0.28, Notes([62, 65, 69, 74], 0.05), 0.6)), 0.5)
    Write("wipe", Noise(0.4, 300, 1600) * np.sin(np.pi * np.linspace(0, 1, int(0.4 * RATE))) ** 2, 0.4)
    Write("ui_move", Marimba(74, 0.1), 0.4)
    Write("ui_ok", Notes([74, 81], 0.05, Marimba, 0.2), 0.45)
    Write("ui_back", Notes([74, 67], 0.05, Marimba, 0.2), 0.4)

    step = 0.16
    Write("win", Mix((0, Notes([62, 66, 69, 74, 69, 74, 78], step, Reed, 0.2, 0.4), 1), (0, Notes([38, 45, 50, 45], step * 2, Pluck, 0.5, 0.8), 1),
                     (7 * step, Reed(81, 0.9), 0.4), (7 * step, Reed(78, 0.9), 0.25), (7 * step, Vibe(86, 1.6), 0.5), (7 * step, Pluck(38, 1.2), 0.9)), 0.7)
    Write("lose", Mix((0, Reed(65, 0.32), 0.5), (0.36, Reed(64, 0.32), 0.5), (0.72, Reed(63, 0.32), 0.5), (1.08, Reed(62, 1.1) * np.linspace(1, 0, int(1.1 * RATE)), 0.5),
                      (0, Pluck(38), 0.8), (0.72, Pluck(33), 0.8), (1.08, Pluck(26 + 12, 1.2), 0.9)), 0.65)

    # A loop: noise filtered by FFT is periodic over its own length, so its ends already meet.
    n = int(2.0 * RATE)
    hiss = Filter(rng.uniform(-1, 1, n), 2600, 8500) * (1 + 0.25 * np.sin(2 * np.pi * np.arange(n) / n * 3))
    pops = np.zeros(n)
    pop = Noise(0.012, 1200, 6000) * np.linspace(1, 0, int(0.012 * RATE))
    for at in rng.integers(0, n, 60):
        np.add.at(pops, (at + np.arange(len(pop))) % n, pop * rng.uniform(0.6, 2.4))
    Write("sizzle", hiss + pops, 0.4, isLoop=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    Music()
    Effects()
    print(len(os.listdir(OUT)), "files")
