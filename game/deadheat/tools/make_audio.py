"""Synthesises every sound and the music. Run from the repo root with a Python that has numpy: python game/deadheat/tools/make_audio.py"""
import os
import wave

import numpy as np

SR = 22050
OUT = "game/deadheat/audio/"
rng = np.random.default_rng(11)
os.makedirs(OUT, exist_ok=True)


def T(seconds):
    return np.arange(int(SR * seconds)) / SR


def Env(n, attack, decay):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(attack, 1e-4)) * np.exp(-t / decay)


def Low(x, cutoff):
    """One pole low pass."""
    a = 1 - np.exp(-2 * np.pi * cutoff / SR)
    out = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc)
        out[i] = acc
    return out


def Band(x, lo, hi):
    f = np.fft.rfft(x)
    freq = np.fft.rfftfreq(len(x), 1 / SR)
    f *= 1 / (1 + (freq / hi) ** 4) * (1 - 1 / (1 + (freq / max(lo, 1)) ** 4))
    return np.fft.irfft(f, len(x))


def Noise(seconds):
    return rng.uniform(-1, 1, int(SR * seconds))


def Save(name, x, peak=0.8):
    x = x / max(1e-6, np.abs(x).max()) * peak
    with wave.open(OUT + name + ".wav", "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((x * 32767).astype("<i2").tobytes())


def Fade(x, seconds=0.01):
    n = int(SR * seconds)
    x[-n:] *= np.linspace(1, 0, n)
    return x


def Hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


# ---------------------------------------------------------------------------------------------------- instruments
def Bass(midi, seconds):
    t = T(seconds)
    f = Hz(midi)
    x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) * np.exp(-t * 6) + 0.22 * np.sin(6 * np.pi * f * t) * np.exp(-t * 12)
    x += 0.25 * Band(Noise(seconds), 300, 1500) * np.exp(-t * 60)
    return Fade(x * Env(len(t), 0.004, 0.42), 0.02)


def Vibes(midi, seconds, trem=5.2):
    t = T(seconds)
    f = Hz(midi)
    x = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 3.98 * t) * np.exp(-t * 7) + 0.12 * np.sin(2 * np.pi * f * 9.8 * t) * np.exp(-t * 22)
    return Fade(x * (1 + 0.25 * np.sin(2 * np.pi * trem * t)) * Env(len(t), 0.003, 0.7), 0.03)


def Horn(midi, seconds, bright=1.0):
    """Muted trumpet: a buzzing wave through a nasal band."""
    t = T(seconds)
    f = Hz(midi) * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t * 4)) * (1 - 0.04 * np.exp(-t * 40))
    phase = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(phase * k) / k ** (1.15 / bright) for k in range(1, 12) if Hz(midi) * k < SR / 2.2)
    x = Band(x, 350, 3200)
    n = len(t)
    env = np.minimum(1, t / 0.03) * np.minimum(1, (n / SR - t) / 0.06) * (0.75 + 0.25 * np.exp(-t * 8))
    return x * env


def Kick():
    t = T(0.22)
    return np.sin(2 * np.pi * (48 * t + 9 * (1 - np.exp(-t * 32)))) * np.exp(-t * 15)


def Snare(brush=False):
    t = T(0.24 if brush else 0.18)
    x = Band(rng.uniform(-1, 1, len(t)), 900 if brush else 700, 6500)
    return x * (np.exp(-t * 16) * np.minimum(1, t / 0.02) if brush else np.exp(-t * 24)) + (0 if brush else 0.4 * np.sin(2 * np.pi * 185 * t) * np.exp(-t * 30))


def Ride():
    t = T(0.4)
    x = Band(rng.uniform(-1, 1, len(t)), 5000, 9500) * np.exp(-t * 9)
    return x + sum(np.sin(2 * np.pi * f * t) for f in (3730, 4610, 5890, 7240)) * 0.09 * np.exp(-t * 12)


def Tom(f):
    t = T(0.3)
    return np.sin(2 * np.pi * (f * t + f * 0.05 * (1 - np.exp(-t * 25)))) * np.exp(-t * 11)


class Track:
    """Adds notes to a loop. Tails that run off the end wrap round to the start, so the loop has no seam."""
    def __init__(self, beats, bpm):
        self.beat = 60 / bpm
        self.n = int(round(beats * self.beat * SR))
        self.x = np.zeros(self.n)

    def Add(self, beat, sound, gain=1.0):
        at = int(round(beat * self.beat * SR))
        index = (at + np.arange(len(sound))) % self.n
        np.add.at(self.x, index, sound * gain)

    def Room(self, amount=0.22):
        """A small echoey room, also wrapped."""
        wet = np.zeros(self.n)
        for delay, gain in ((0.031, 0.5), (0.047, 0.42), (0.071, 0.34), (0.113, 0.26), (0.171, 0.18), (0.263, 0.12)):
            wet += np.roll(self.x, int(delay * SR)) * gain
        self.x = self.x + wet * amount


# ---------------------------------------------------------------------------------------------------- driving music
BPM, BARS = 168, 16
SWING = 0.64
# D minor, with a turn through G minor and back down by way of A7: root, chord tones
CHORDS = {"Dm": (38, [62, 65, 69, 72]), "Gm": (43, [62, 65, 67, 70]), "A7": (45, [61, 64, 67, 73]), "Bb": (46, [62, 65, 68, 70]), "Eb": (39, [61, 63, 67, 70]), "Fm": (41, [63, 65, 68, 72])}
FORM = ["Dm", "Dm", "Dm", "Dm", "Gm", "Gm", "Dm", "Dm", "Bb", "A7", "Dm", "Dm", "Eb", "A7", "Dm", "A7"]
SCALE = {"Dm": [0, 3, 5, 7, 10], "Gm": [0, 3, 5, 7, 10], "A7": [0, 4, 7, 10, 1], "Bb": [0, 4, 7, 10, 2], "Eb": [0, 4, 7, 10, 2], "Fm": [0, 3, 7, 10, 5]}

bass = Track(BARS * 4, BPM)
seq = np.random.default_rng(5)
for bar, chord in enumerate(FORM):
    root = CHORDS[chord][0]
    nextRoot = CHORDS[FORM[(bar + 1) % BARS]][0]
    steps = SCALE[chord]
    walk = [root, root + steps[1], root + steps[3], nextRoot + (1 if seq.random() < 0.5 else -1)]
    if bar % 2:
        walk = [root + 12, root + steps[3], root + steps[1], nextRoot + (1 if seq.random() < 0.6 else -1)]
    for i, note in enumerate(walk):
        while note > 52:
            note -= 12
        bass.Add(bar * 4 + i, Bass(note, bass.beat * 1.05), 1.0 if i % 2 == 0 else 0.86)
    if bar % 4 == 3:
        bass.Add(bar * 4 + 3 + SWING, Bass(nextRoot - 2 if nextRoot > 40 else nextRoot + 3, 0.2), 0.7)
    for i in range(4):  # brushes and a quiet ride
        bass.Add(bar * 4 + i, Ride(), 0.16 if i % 2 else 0.12)
        if i % 2:
            bass.Add(bar * 4 + i, Snare(True), 0.2)
            bass.Add(bar * 4 + i + SWING, Ride(), 0.09)
Save("bass", bass.x, 0.72)

keys = Track(BARS * 4, BPM)
riff = {0: [(0, 74, 1), (0 + SWING, 77, .5), (1.64, 81, 1.4), (3, 80, .5), (3.64, 77, 1)], 1: [(1, 74, 1), (2.64, 72, 1)],
        2: [(0, 74, 1), (SWING, 77, .5), (1.64, 81, 1.4), (3, 84, .6), (3.64, 81, 1)], 3: [(1, 77, .6), (1.64, 74, 1.6)],
        4: [(0, 79, 1), (SWING, 82, .5), (1.64, 86, 1.4), (3, 85, .5), (3.64, 82, 1)], 5: [(1, 79, 1), (2.64, 77, 1)],
        6: [(0, 74, .6), (1, 77, .6), (2, 81, 1.6)], 7: [], 8: [(0, 82, 1.2), (1.64, 80, .6), (3, 77, 1)], 9: [(0, 76, 1), (1.64, 79, .6), (3, 85, 1)],
        10: [(0, 81, 1.4), (2, 77, .6), (2.64, 74, 1.4)], 11: [], 12: [(0, 79, 1), (1.64, 82, 1), (3, 87, 1)], 13: [(0, 85, 1), (1.64, 82, .6), (3, 79, 1)],
        14: [(0, 81, .5), (SWING, 77, .5), (1, 74, 2)], 15: [(2.64, 73, .6), (3.64, 76, .5)]}
for bar, chord in enumerate(FORM):
    for beat, gain in ((SWING, 0.5), (2.64, 0.42)) if bar % 2 == 0 else ((1.64, 0.5), (3, 0.36)):
        for note in CHORDS[chord][1]:
            keys.Add(bar * 4 + beat, Vibes(note, 0.8, 4), 0.20 * gain * 2)
    for beat, note, length in riff[bar]:
        keys.Add(bar * 4 + beat, Vibes(note, max(0.5, length * keys.beat * 1.8)), 0.62)
keys.Room(0.5)
Save("keys", keys.x, 0.62)

heat = Track(BARS * 4, BPM)
for bar, chord in enumerate(FORM):
    root, tones = CHORDS[chord]
    for i in range(4):
        heat.Add(bar * 4 + i, Kick(), 0.9 if i % 2 == 0 else 0.55)
        heat.Add(bar * 4 + i, Ride(), 0.30)
        heat.Add(bar * 4 + i + SWING, Ride(), 0.2)
        if i % 2:
            heat.Add(bar * 4 + i, Snare(), 0.55)
    heat.Add(bar * 4 + (2.64 if bar % 2 else 0.64), Snare(), 0.22)
    for i, f in enumerate((150, 150, 120, 96)):
        if bar % 4 == 3:
            heat.Add(bar * 4 + 2 + i * 0.5, Tom(f), 0.75)
    stabs = ((0, 0.16), (SWING + 1, 0.3)) if bar % 2 == 0 else ((SWING, 0.14), (2, 0.14), (2.64, 0.4))
    for beat, length in stabs:
        for note in tones[1:]:
            heat.Add(bar * 4 + beat, Horn(note, length, 1.2), 0.26)
    for i in range(8):  # low piano pushing underneath
        heat.Add(bar * 4 + (i // 2) + (SWING if i % 2 else 0), Bass(root + (12 if i % 2 else 0), 0.16), 0.5)
heat.Room(0.3)
Save("heat", heat.x, 0.78)

# ---------------------------------------------------------------------------------------------------- menu: slow, late, raining
slow = Track(48, 74)
form = [(38, [65, 69, 72, 76]), (43, [65, 70, 74, 77]), (46, [65, 68, 74, 77]), (45, [67, 73, 76, 79])] * 3
form[9] = (39, [67, 70, 73, 77])
tune = [[(0, 81, 1.5), (1.67, 79, .3), (2, 77, 1.8)], [(0.67, 74, .3), (1, 77, .6), (1.67, 79, .3), (2, 82, 2)], [(0, 80, 1), (1, 77, .6), (1.67, 74, .4), (2, 70, 1.8)], [(1, 73, .6), (1.67, 76, .3), (2, 79, 1.8)],
        [(0, 81, 2), (2.67, 84, .3), (3, 86, .9)], [(0, 82, 1.6), (1.67, 79, .3), (2, 74, 1.8)], [(0.67, 77, .3), (1, 80, .6), (2, 77, 1.8)], [(0, 76, .6), (0.67, 73, .3), (1, 69, 2.4)],
        [(0, 74, 3)], [(0.67, 75, .3), (1, 79, .6), (2, 82, 1.8)], [(0, 80, .6), (0.67, 77, .3), (1, 74, 2.2)], [(1, 73, 1), (2, 69, 1.8)]]
for bar, (root, tones) in enumerate(form):
    low = root - 12 if root > 45 else root
    slow.Add(bar * 4, Bass(low, slow.beat * 1.6), 0.9)
    slow.Add(bar * 4 + 2, Bass(low + 7, slow.beat * 1.4), 0.7)
    slow.Add(bar * 4 + 3.67, Bass(low + 10, 0.3), 0.4)
    for i, note in enumerate(tones):
        slow.Add(bar * 4 + 0.03 * i, Vibes(note - 12, 2.6, 3.2), 0.24)
        slow.Add(bar * 4 + 2 + 0.03 * i, Vibes(note - 12, 1.6, 3.2), 0.13)
    for i in range(4):
        slow.Add(bar * 4 + i, Ride(), 0.07)
        if i % 2:
            slow.Add(bar * 4 + i, Snare(True), 0.16)
            slow.Add(bar * 4 + i + 0.67, Ride(), 0.05)
    for beat, note, length in tune[bar]:
        slow.Add(bar * 4 + beat, Horn(note - 12, length * slow.beat, 0.75), 0.36)
slow.Room(0.6)
Save("menu", slow.x, 0.7)

# ---------------------------------------------------------------------------------------------------- loops for the car
for g in range(6):
    n = SR  # one second, whole numbers of cycles, so it loops cleanly
    t = np.arange(n) / SR
    f = [34, 50, 68, 88, 110, 134][g]
    x = sum(np.sin(2 * np.pi * f * k * t + k * k * 0.7) / k ** 0.9 * (1.4 if k % 2 == 0 else 1) for k in range(1, 14))
    x = np.tanh(x * 0.8) * (1 + 0.22 * np.sin(2 * np.pi * (f // 2) * t))
    f2 = np.fft.rfft(x)
    freq = np.fft.rfftfreq(n, 1 / SR)
    x = np.fft.irfft(f2 / (1 + (freq / (500 + g * 170)) ** 2), n)
    Save(f"engine{g}", x, 0.6)


def LoopNoise(seconds, lo, hi):
    """Filtered in one circular pass, so the end meets the start."""
    return Band(Noise(seconds), lo, hi)


t = T(1.0)
x = LoopNoise(1.0, 900, 2600) * 0.5
for f in (812, 1043, 1291):
    x += np.sin(2 * np.pi * f * t + 3 * np.sin(2 * np.pi * 7 * t) + 1.5 * np.sin(2 * np.pi * 23 * t)) * 0.35
Save("screech", x, 0.55)
Save("rain", LoopNoise(4.0, 500, 7000) * (1 + 0.1 * np.sin(2 * np.pi * T(4.0) * 0.5)), 0.5)

# ---------------------------------------------------------------------------------------------------- effects
t = T(0.3)
Save("crash", Fade(Band(Noise(0.3), 200, 4000) * np.exp(-t * 18) + np.sin(2 * np.pi * 90 * t) * np.exp(-t * 16)), 0.75)
t = T(0.7)
x = Band(Noise(0.7), 90, 5000) * np.exp(-t * 8) + 1.1 * np.sin(2 * np.pi * (60 * t + 4 * (1 - np.exp(-t * 20)))) * np.exp(-t * 7)
for _ in range(14):
    at = int(rng.uniform(0.03, 0.4) * SR)
    ping = T(0.12)
    x[at:at + len(ping)] += np.sin(2 * np.pi * rng.uniform(1800, 5200) * ping) * np.exp(-ping * 40) * 0.35
Save("crash_big", Fade(x), 0.9)
t = T(0.35)
Save("smash", Fade(Band(Noise(0.35), 700, 7000) * np.exp(-t * 14) + np.sin(2 * np.pi * 420 * t) * np.exp(-t * 28) * 0.6), 0.6)
x = np.zeros(int(SR * 0.4))
for _ in range(9):
    at = int(rng.uniform(0, 0.13) * SR)
    snap = T(0.1)
    x[at:at + len(snap)] += Band(Noise(0.1), 300, 2600) * np.exp(-snap * 45) * rng.uniform(0.4, 1)
Save("smash_wood", Fade(x), 0.7)
t = T(0.5)
Save("boost", Fade(Band(Noise(0.5), 300, 3500) * np.minimum(1, t * 14) * np.exp(-t * 6) + 0.5 * np.sin(2 * np.pi * (120 * t + 220 * t * t)) * np.exp(-t * 6)), 0.7)
t = T(0.28)
Save("whoosh", Band(Noise(0.28), 500, 3000) * np.sin(np.pi * t / 0.28) ** 2, 0.5)
t = T(0.45)
Save("jump", Fade(np.sin(2 * np.pi * (180 * t + 420 * t * t)) * np.exp(-t * 5) * 0.6 + Band(Noise(0.45), 400, 2500) * np.exp(-t * 9)), 0.65)
t = T(0.4)
Save("land", Fade(np.sin(2 * np.pi * (52 * t + 5 * (1 - np.exp(-t * 22)))) * np.exp(-t * 10) + Band(Noise(0.4), 200, 2400) * np.exp(-t * 20) * 0.7), 0.85)
t = T(0.9)
Save("splash", Fade(Band(Noise(0.9), 250, 4200) * np.minimum(1, t * 30) * np.exp(-t * 5)), 0.75)
t = T(0.9)
x = Band(Noise(0.9), 200, 5200) * np.minimum(1, t * 6) * np.exp(-t * 3.6)
Save("burn", Fade(x * (0.6 + 0.4 * (rng.random(len(t)) > 0.985).astype(float).cumsum() % 2)), 0.6)


def Seq(notes, voice, tail=0.6):
    length = max(at + d for at, _, d, _ in notes) + tail
    x = np.zeros(int(SR * length))
    for at, note, d, gain in notes:
        s = voice(note, d)
        i = int(at * SR)
        x[i:i + len(s)] += s[:len(x) - i] * gain
    return Fade(x, 0.05)


Save("clue", Seq([(0, 74, .5, 1), (0.08, 77, .5, 1), (0.16, 81, .5, 1), (0.24, 86, .9, 1)], Vibes, 0.1), 0.65)
Save("star", Seq([(0, 86, .5, 1), (0.05, 93, .6, .7)], Vibes, 0.05), 0.55)
Save("beep", Seq([(0, 69, .22, 1)], Vibes, 0.02), 0.6)
Save("go", Seq([(0, 81, .6, 1), (0, 88, .6, .6)], Vibes, 0.02), 0.7)
Save("win", Seq([(0, 62, .16, 1), (0, 69, .16, 1), (0.18, 65, .16, 1), (0.18, 72, .16, 1), (0.36, 69, .16, 1), (0.36, 77, .16, 1), (0.54, 66, 1.3, 1), (0.54, 74, 1.3, 1), (0.54, 81, 1.3, .8), (0.54, 38, 1.3, .8)], Horn, 0.1), 0.8)
Save("fail", Seq([(0, 65, .3, 1), (0.32, 64, .3, 1), (0.64, 63, .3, 1), (0.96, 62, 1.1, 1), (0.96, 56, 1.1, .7)], Horn, 0.1), 0.7)
Save("sting_low", Seq([(0, 50, .9, 1), (0, 51, .9, .8), (0, 56, .9, .7)], Horn, 0.1), 0.7)
for name, notes in (("horn1", (64, 68)), ("horn2", (59, 63))):
    Save(name, Seq([(0, n, .28, 1) for n in notes], lambda m, d: Horn(m, d, 1.5), 0.02), 0.5)
t = T(1.1)
x = np.tanh(sum(np.sin(2 * np.pi * (k * (22 * t + 24 * np.maximum(0, t - 0.35) ** 0.8)) ) / k for k in range(1, 10)) * 1.4)
x *= np.where(t < 0.35, 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 11 * t)), np.exp(-(t - 0.35) * 2.2))
Save("ignition", Fade(Low(x, 900), 0.1), 0.65)
t = T(0.05)
Save("tick", Fade(np.sin(2 * np.pi * 1300 * t) * np.exp(-t * 90)), 0.4)
Save("type", Fade(Band(Noise(0.05), 1500, 6000) * np.exp(-t * 110)), 0.4)
Save("clock", Fade(Band(Noise(0.05), 1800, 4200) * np.exp(-t * 120) + np.sin(2 * np.pi * 900 * t) * np.exp(-t * 100)), 0.55)
t = T(0.16)
Save("select", Fade(Band(Noise(0.16), 300, 2400) * np.exp(-t * 40) + np.sin(2 * np.pi * 140 * t) * np.exp(-t * 30)), 0.6)
Save("deny", Fade(np.sign(np.sin(2 * np.pi * 110 * t)) * np.exp(-t * 16)), 0.35)
t = T(0.22)
Save("paper", Band(Noise(0.22), 1200, 7000) * np.sin(np.pi * t / 0.22) * (0.6 + 0.4 * np.sin(2 * np.pi * 34 * t)), 0.4)
Save("scratch", Band(Noise(0.22), 1800, 6000) * np.abs(np.sin(2 * np.pi * 9 * t)) * np.minimum(1, (0.22 - t) * 20), 0.45)
t = T(0.3)
Save("blinds", Fade(Band(Noise(0.3), 900, 5000) * (np.sin(2 * np.pi * 28 * t) > 0.2) * np.exp(-t * 5)), 0.45)
x = Band(Noise(0.25), 600, 2800) * np.minimum(1, T(0.25) * 60) * np.exp(-T(0.25) * 12)
Save("radio", Fade(x + 0.4 * np.sin(2 * np.pi * 1150 * T(0.25)) * (T(0.25) < 0.06)), 0.4)
x = np.zeros(int(SR * 0.4))
for at, gain in ((0, 1), (0.14, 0.7)):
    th = T(0.2)
    i = int(at * SR)
    x[i:i + len(th)] += np.sin(2 * np.pi * (50 * th + 3 * (1 - np.exp(-th * 30)))) * np.exp(-th * 20) * gain
Save("heart", Fade(x), 0.85)
total = sum(os.path.getsize(OUT + f) for f in os.listdir(OUT))
print(len(os.listdir(OUT)), "files", total // 1024, "KB")
