"""Synthesises every sound and tune in game/audio. Needs numpy:  python game/tools/make_audio.py"""
import wave
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[1] / "audio"
RATE = 22050
rng = np.random.default_rng(11)


def Save(name, signal, peak=0.8):
    signal = np.asarray(signal, float)
    signal = signal / max(1e-9, np.abs(signal).max()) * peak
    if signal.ndim == 1:
        signal = signal[:, None]
    with wave.open(str(OUT / f"{name}.wav"), "wb") as file:
        file.setnchannels(signal.shape[1])
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((signal * 32767).astype("<i2").tobytes())


def Time(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def Noise(seconds):
    return rng.standard_normal(int(seconds * RATE))


def Band(signal, low, high, soft=0.3):
    """Band pass with smooth edges, done in the frequency domain."""
    spectrum = np.fft.rfft(signal)
    f = np.fft.rfftfreq(len(signal), 1 / RATE) + 1e-6
    gain = 1 / (1 + (low / f) ** (2 / soft)) / (1 + (f / high) ** (2 / soft))
    return np.fft.irfft(spectrum * gain, len(signal))


def Fade(signal, start=0.004, end=0.02):
    a, b = int(start * RATE), int(end * RATE)
    signal = signal.copy()
    signal[:a] *= np.linspace(0, 1, a)
    signal[-b:] *= np.linspace(1, 0, b)
    return signal


def Hz(note):
    return 440 * 2 ** ((note - 69) / 12)


def Room(signal, seconds=0.6, wet=0.25, dark=2500):
    """A small reverb for one shot sounds, adding a tail."""
    t = Time(seconds)
    tail = Band(rng.standard_normal(len(t)) * np.exp(-t * 6 / seconds), 120, dark)
    tail /= np.sqrt((tail ** 2).sum())
    size = len(signal) + len(tail)
    echo = np.fft.irfft(np.fft.rfft(signal, size) * np.fft.rfft(tail, size), size)
    out = np.pad(signal, (0, len(tail)))
    return Fade(out + echo * wet * 2, 0.0005, 0.05)


# ------------------------------------------------------------------ sounds
def Sounds():
    for i in range(3):
        t = Time(0.09)
        Save(f"step{i}", Fade(Band(Noise(0.09), 90, 700 + 120 * i) * np.exp(-t * 55) + 0.7 * np.sin(2 * np.pi * (85 + i * 7) * t) * np.exp(-t * 50), 0.002), 0.35)

    for i in range(3):  # Wood dragged over boards: stick and slip
        length = 0.34 + 0.03 * i
        t = Time(length)
        rate = 58 + 9 * i + 16 * np.sin(t * 13 + i)
        phase = np.cumsum(rate) / RATE
        teeth = np.exp(-(phase % 1) * 7)
        scrape = Band(Noise(length) * teeth, 180, 1700) + 0.5 * Band(teeth - teeth.mean(), 100, 900)
        groan = np.sin(2 * np.pi * np.cumsum(150 + 22 * i + 34 * np.sin(t * 17)) / RATE) * 0.2
        shape = np.sin(np.pi * np.clip(t / length, 0, 1)) ** 0.5
        Save(f"shove{i}", Room(Fade((scrape + groan * scrape.std() * 3) * shape), 0.5, 0.3), 0.8)
    t = Time(0.26)
    Save("shoverug", Fade(Band(Noise(0.26), 90, 480) * np.sin(np.pi * t / 0.26) ** 0.7, 0.02, 0.06), 0.36)

    t = Time(0.62)
    pitch = 310 + 170 * np.sin(t * 6.2) + 25 * np.sin(t * 47)
    phase = np.cumsum(pitch / 7) / RATE
    creak = Band(np.exp(-(phase % 1) * 9) - 0.1, 260, 3200) * np.sin(np.pi * t / 0.62) ** 0.6
    Save("creak", Room(Fade(creak), 0.7, 0.35), 0.8)

    t = Time(2.2)
    bell = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in ((196, 1, 1.6), (392, .7, 2.2), (470, .5, 2.6), (589, .4, 3.4), (803, .3, 4.5), (1180, .2, 7)))
    Save("chime", Room(Fade(bell + 0.4 * Band(Noise(2.2), 800, 3000) * np.exp(-t * 60), 0.001, 0.2), 1.0, 0.4), 0.85)
    t = Time(0.05)
    Save("tick", Fade(Band(Noise(0.05), 1200, 4200) * np.exp(-t * 130), 0.001), 0.3)
    Save("bump", Fade(np.sin(2 * np.pi * 92 * Time(0.12)) * np.exp(-Time(0.12) * 38), 0.002), 0.4)

    t = Time(0.35)  # Something heavy put down on its chalk mark
    Save("mark", Room(Fade(np.sin(2 * np.pi * (70 + 60 * np.exp(-t * 40)) * t) * np.exp(-t * 14) + 0.5 * Band(Noise(0.35), 200, 1500) * np.exp(-t * 40), 0.001), 0.4, 0.25), 0.75)
    t = Time(0.9)
    good = np.zeros(int(1.5 * RATE))
    for i, note in enumerate((74, 78, 81)):
        tone = sum(a * np.sin(2 * np.pi * Hz(note) * m * t) * np.exp(-t * (4 + m)) for m, a in ((1, 1), (2.76, .4), (5.4, .15)))
        at = int(i * 0.09 * RATE)
        good[at:at + len(tone)] += tone
    Save("unlock", Room(Fade(good, 0.001, 0.1), 0.8, 0.3), 0.55)
    t = Time(0.5)
    sip = Band(Noise(0.5), 900, 4200) * (0.5 + 0.5 * np.sin(2 * np.pi * (18 + 26 * t) * t)) * np.sin(np.pi * t / 0.5) ** 1.5
    Save("sip", Fade(sip, 0.02, 0.05), 0.4)

    t = Time(0.9)  # It heard you: a breath drawn in
    breath = Band(Noise(0.9), 420, 2300) * np.clip(t / 0.75, 0, 1) ** 2 * (t < 0.78)
    voice = np.sin(2 * np.pi * np.cumsum(120 + 110 * t) / RATE) * np.clip(t / 0.75, 0, 1) ** 2 * (t < 0.78)
    Save("hear", Room(Fade(breath + voice * 0.12 * breath.std() * 8), 0.9, 0.5), 0.7)
    t = Time(0.6)
    rustle = Band(Noise(0.6), 700, 3600) * (np.abs(np.sin(t * 23)) ** 3) * np.exp(-t * 3)
    moan = np.sin(2 * np.pi * np.cumsum(150 - 60 * t + 5 * np.sin(t * 40)) / RATE) * np.sin(np.pi * t / 0.6)
    Save("grope", Room(Fade(rustle + 0.25 * moan), 0.7, 0.4), 0.55)
    t = Time(0.42)
    def Thump(at, power):
        s = np.clip(t - at, 0, None)
        return power * np.tanh(2.2 * np.sin(2 * np.pi * 60 * s + 6 * (1 - np.exp(-s * 30)))) * np.exp(-s * 24) * (t >= at)
    Save("heart", Fade(Thump(0, 1) + Thump(0.17, 0.7), 0.002, 0.05), 0.85)

    t = Time(2.0)
    scream = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + 0.05 * np.sin(t * (37 + i * 5)) - 0.16 * t)) / RATE) for i, f in enumerate((622, 659, 932, 988, 1397, 1480)))
    scream = np.tanh(scream * 0.8) + Band(Noise(2.0), 600, 5000) * 0.4
    low = np.tanh(3 * np.sin(2 * np.pi * np.cumsum(62 - 14 * t) / RATE))
    Save("caught", Room(Fade((scream * np.exp(-t * 2.4) + low * np.exp(-t * 1.9)), 0.001, 0.2), 1.0, 0.4), 0.8)
    t = Time(0.5)
    slam = np.sin(2 * np.pi * (55 + 90 * np.exp(-t * 30)) * t) * np.exp(-t * 11) + Band(Noise(0.5), 150, 2400) * np.exp(-t * 26)
    slam = np.concatenate([slam, np.zeros(int(0.5 * RATE))])
    for at in (0.55, 0.68, 0.79):       # It knocks, from the inside
        s = Time(0.12)
        i = int(at * RATE)
        slam[i:i + len(s)] += 0.4 * np.sin(2 * np.pi * 120 * s) * np.exp(-s * 40)
    Save("shut", Room(Fade(slam, 0.001, 0.05), 0.7, 0.35), 0.85)
    s = Time(0.7)
    knock = np.zeros(len(s))
    for at in (0.0, 0.17, 0.31):
        q = np.clip(s - at, 0, None)
        knock += (s >= at) * np.sin(2 * np.pi * 125 * q) * np.exp(-q * 42)
    Save("knock", Room(Fade(knock, 0.001), 0.4, 0.3), 0.5)

    t = Time(0.06)
    Save("uimove", Fade(Band(Noise(0.06), 700, 2600) * np.exp(-t * 90) + 0.1 * np.sin(2 * np.pi * 420 * t) * np.exp(-t * 60), 0.001), 0.3)
    t = Time(0.22)
    Save("uipick", Room(Fade(np.sin(2 * np.pi * 180 * t) * np.exp(-t * 30) + 0.5 * Band(Noise(0.22), 500, 2500) * np.exp(-t * 60), 0.001), 0.3, 0.2), 0.5)
    t = Time(0.05)
    Save("type", Fade(Band(Noise(0.05), 1500, 5000) * np.exp(-t * 110) + 0.2 * np.sin(2 * np.pi * 240 * t) * np.exp(-t * 90), 0.001), 0.22)
    t = Time(0.3)
    Save("stamp", Room(Fade(np.sin(2 * np.pi * (80 + 80 * np.exp(-t * 60)) * t) * np.exp(-t * 22) + 0.6 * Band(Noise(0.3), 300, 3000) * np.exp(-t * 45), 0.001), 0.3, 0.2), 0.7)
    t = Time(1.1)
    engine = np.tanh(2 * np.sin(2 * np.pi * np.cumsum(38 + 14 * np.minimum(t, 0.6)) / RATE) * (1 + 0.6 * np.sin(2 * np.pi * 11 * t))) * np.sin(np.pi * t / 1.1) ** 0.5
    Save("engine", Room(Fade(Band(engine, 40, 700), 0.05, 0.2), 0.5, 0.2), 0.6)


# ------------------------------------------------------------------ music. Everything wraps round, so the loops have no seam
class Loop:
    def __init__(self, seconds):
        self.n = int(seconds * RATE)
        self.dry = np.zeros((self.n, 2))
        self.send = np.zeros((self.n, 2))

    def Add(self, at, signal, volume=1.0, pan=0.0, echo=0.3):
        index = (int(at * RATE) + np.arange(len(signal))) % self.n
        sides = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * volume
        for side in range(2):
            np.add.at(self.dry[:, side], index, signal * sides[side])
            np.add.at(self.send[:, side], index, signal * sides[side] * echo)

    def Finish(self, seconds=3.0, dark=3000):
        t = Time(min(seconds, self.n / RATE))
        out = self.dry.copy()
        for side in range(2):
            tail = Band(rng.standard_normal(len(t)) * np.exp(-t * 5.5 / seconds), 140, dark)
            tail /= np.sqrt((tail ** 2).sum())
            out[:, side] += np.fft.irfft(np.fft.rfft(self.send[:, side]) * np.fft.rfft(tail, self.n), self.n)
        return out


def Drone(note, t, seconds):
    """Whole cycles in the loop, so that it joins up, and enough overtones to be heard on small speakers"""
    f = round(Hz(note) * seconds) / seconds
    return sum(a * np.sin(2 * np.pi * f * (m + 1) * t + m * np.sin(2 * np.pi * (m + 1) * t / seconds * 2)) for m, a in enumerate((1, 0.6, 0.35, 0.16)))


def MusicBox(note, seconds=1.8, detune=0.0):
    t = Time(seconds)
    f = Hz(note + detune)
    wow = 1 + 0.0025 * np.sin(2 * np.pi * 0.9 * t + note)
    phase = 2 * np.pi * np.cumsum(f * wow) / RATE
    return Fade(np.sin(phase) * np.exp(-t * 3.2) + 0.35 * np.sin(phase * 3.01) * np.exp(-t * 7) + 0.12 * np.sin(phase * 5.9) * np.exp(-t * 14), 0.002, 0.1)


def Piano(note, seconds=3.0, soft=1.0, detune=0.0):
    t = Time(seconds)
    f = Hz(note + detune)
    out = sum((0.62 ** m) * np.sin(2 * np.pi * f * (m + 1) * (1 + 0.0004 * m * m) * t) * np.exp(-t * (1.1 + 0.8 * m) * soft) for m in range(6) if f * (m + 1) < 9000)
    out += 0.4 * np.sin(2 * np.pi * f * 1.004 * t) * np.exp(-t * 1.2)
    return Fade(out, 0.004, 0.2)


def Reed(note, seconds, bright=0.5):
    """A wheezy harmonium"""
    t = Time(seconds)
    f = Hz(note)
    wobble = 1 + 0.003 * np.sin(2 * np.pi * 4.3 * t + note)
    out = np.zeros(len(t))
    for d in (-0.05, 0.06):
        phase = 2 * np.pi * np.cumsum(f * 2 ** (d / 12) * wobble) / RATE
        out += sum(bright ** m * np.sin(phase * (m + 1)) for m in range(6) if f * (m + 1) < 8000)
    swell = min(0.25, seconds / 3)
    return Fade(out * 0.5, swell, swell)


def Bow(note, seconds, tremolo=0.0):
    t = Time(seconds)
    f = Hz(note)
    out = np.zeros(len(t))
    for d in (-0.08, 0.0, 0.09):
        phase = np.cumsum(f * 2 ** (d / 12) * (1 + 0.004 * np.sin(2 * np.pi * (4.6 + d * 9) * t + d * 40))) / RATE
        out += (phase % 1) * 2 - 1
    out = Band(out, f * 0.7, min(5000, f * 5))
    if tremolo:
        out *= 0.55 + 0.45 * np.sin(2 * np.pi * tremolo * t)
    return Fade(out, seconds * 0.3, seconds * 0.3)


def Pluck(note, seconds=0.7):
    t = Time(seconds)
    f = Hz(note)
    return Fade(sum(0.5 ** m * np.sin(2 * np.pi * f * (m + 1) * t) * np.exp(-t * (6 + 3 * m)) for m in range(4)), 0.003, 0.1)


# The firm's tune, in three-four. (beat, note, minor version only a semitone away on the thirds and sixths)
TUNE = [(0, 74), (2, 77), (3, 81), (5, 79), (6, 77), (8, 76), (9, 74), (12, 70), (14, 74), (15, 79), (17, 77), (18, 76), (20, 73), (21, 69),
        (24, 74), (26, 77), (27, 81), (29, 84), (30, 82), (32, 81), (33, 79), (36, 77), (37, 76), (38, 74), (39, 76), (41, 73), (42, 74)]
CHORDS = [(38, (62, 65, 69)), (38, (62, 65, 69)), (43, (62, 67, 70)), (38, (62, 65, 69)), (46, (62, 65, 70)), (43, (62, 67, 70)), (45, (61, 64, 69)), (45, (61, 67, 69)),
          (38, (62, 65, 69)), (41, (60, 65, 69)), (46, (62, 65, 70)), (43, (62, 67, 70)), (38, (62, 65, 69)), (45, (61, 64, 69)), (38, (62, 65, 69)), (38, (62, 65, 69))]


def Major(note):
    return note + 1 if note % 12 in (5, 10, 0) else note   # F, B flat and C go up: D minor turns to D major


def Waltz(name, bpm, major, lead, volume):
    beat = 60 / bpm
    loop = Loop(48 * beat)
    turn = Major if major else (lambda n: n)
    human = np.random.default_rng(3)
    for bar, (bass, chord) in enumerate(CHORDS):
        at = bar * 3 * beat
        loop.Add(at, Pluck(turn(bass), 1.0), 0.6, -0.2, 0.25)
        for b in (1, 2):
            for note in chord:
                loop.Add(at + b * beat + human.uniform(0, 0.02), Pluck(turn(note), 0.5), 0.14, 0.25, 0.3)
        for note in chord[:2]:
            loop.Add(at, Reed(turn(note) - 12, 3 * beat * 1.05, 0.45), 0.09 if major else 0.07, 0.4, 0.4)
    for b, note in TUNE:
        drift = 0 if major else (0.12 if human.random() < 0.18 else 0)
        loop.Add(b * beat + human.uniform(0, 0.03), lead(turn(note), 2.2, detune=drift), 0.42, -0.1, 0.5)
        if not major and b % 3 == 0:
            loop.Add(b * beat + 0.03, lead(note + 12, 1.6, detune=0.07), 0.10, 0.5, 0.8)
    Save(name, loop.Finish(2.6), volume)


def Downstairs():
    loop = Loop(44)
    t = Time(44)
    swell = 0.6 + 0.4 * np.sin(2 * np.pi * t / 22)
    for note, v in ((38, 0.09), (45, 0.045)):
        loop.Add(0, Drone(note, t, 44) * swell, v, 0, 0.2)
    for i in range(44):
        tick = Band(Noise(0.05), 1400 if i % 2 else 1000, 4000) * np.exp(-Time(0.05) * 120)
        loop.Add(i, Fade(tick, 0.001), 0.045, 0.6, 0.5)
    for at, note, d in ((1, 62, 0), (3, 65, 0), (4.5, 69, 0.1), (11, 62, 0), (13, 68, 0), (15, 67, 0.1), (22, 62, 0), (24, 65, 0), (25.5, 70, 0), (28, 69, 0.12), (33, 61, 0), (35, 64, 0), (37.5, 62, 0.1)):
        loop.Add(at, Piano(note, 4, detune=d), 0.24, -0.4, 0.9)
    for at, note in ((8, 38), (19, 37), (30, 34), (40, 33)):
        loop.Add(at, Piano(note, 4), 0.4, 0.2, 0.7)
    for at, note in ((6, 74), (17, 75), (31, 73)):
        loop.Add(at, Bow(note, 5), 0.03, 0.5, 1.2)
    Save("music_down", loop.Finish(4.0, 2200), 0.55)


def Upstairs():
    loop = Loop(40)
    t = Time(40)
    for note, v in ((41, 0.075), (47, 0.03)):
        loop.Add(0, Drone(note, t, 40) * (0.6 + 0.4 * np.cos(2 * np.pi * t / 20)), v, 0, 0.1)
    # The tune again, half remembered, on a music box that is running down
    clock = 0.5
    for i, (b, note) in enumerate(TUNE[:19]):
        gap = (TUNE[i + 1][0] - b) * 0.42 * (1 + i * 0.05)
        loop.Add(clock, MusicBox(note - 2, 2.4, detune=-0.03 * i + (0.3 if i % 5 == 3 else 0)), 0.13, 0.3 * (-1) ** i, 1.0)
        clock += gap
    for at, note in ((4, 65), (4, 66), (14, 63), (14, 64), (24, 65), (24, 71), (33, 62), (33, 63)):
        loop.Add(at, Bow(note, 6), 0.045, -0.3 if note % 2 else 0.4, 1.0)
    for at in (9, 21, 34):
        loop.Add(at, Piano(41, 5), 0.3, 0, 0.8)
        loop.Add(at + 0.4, Piano(42, 5), 0.16, 0, 0.8)
    Save("music_up", loop.Finish(4.5, 2600), 0.55)


def Attic():
    loop = Loop(40)
    t = Time(40)
    wind = np.fft.irfft(np.fft.rfft(rng.standard_normal(loop.n)) * np.exp(-((np.fft.rfftfreq(loop.n, 1 / RATE) - 420) / 190) ** 2), loop.n)
    wind = wind / wind.std() * (0.5 + 0.35 * np.sin(2 * np.pi * t * 3 / 40) + 0.15 * np.sin(2 * np.pi * t * 7 / 40))
    loop.Add(0, wind, 0.05, -0.3, 0.3)
    for note, v in ((36, 0.08), (43, 0.045), (49, 0.022)):
        loop.Add(0, Drone(note, t, 40) * (0.65 + 0.35 * np.sin(2 * np.pi * t / 20 + note)), v, 0, 0.2)
    for bar in range(8):
        at = bar * 5
        for k in range(3):
            loop.Add(at + k * 0.62, Piano((36, 36, 35, 36, 39, 38, 36, 31)[bar], 2.5), 0.32 - 0.07 * k, 0.1, 0.6)
    for at, note in ((2, 60), (3.2, 63), (12, 66), (13.2, 65), (22, 60), (23.2, 63), (24.4, 70), (32, 66), (33.2, 59)):
        loop.Add(at, Piano(note + 12, 3, detune=0.2), 0.12, 0.5, 1.2)
    for at, note in ((7, 72), (7, 73), (17, 71), (17, 77), (27, 72), (27, 73), (36, 78)):
        loop.Add(at, Bow(note, 5), 0.035, 0.2, 1.2)
    Save("music_attic", loop.Finish(4.5, 2300), 0.6)


def Hunt():
    beat = 60 / 112
    loop = Loop(32 * beat)
    for i in range(32):
        t = Time(0.3)
        loop.Add(i * beat, Fade(np.sin(2 * np.pi * (46 + 40 * np.exp(-t * 35)) * t) * np.exp(-t * 12), 0.002), 0.75 if i % 4 == 0 else 0.45, 0, 0.1)
        if i % 2:
            loop.Add((i + 0.5) * beat, Pluck(38 if i % 8 != 7 else 39, 0.3), 0.3, 0.3, 0.2)
    for bar, cluster in enumerate(((62, 63, 69), (62, 63, 70), (61, 62, 68), (63, 64, 70))):
        for k, note in enumerate(cluster):
            loop.Add(bar * 8 * beat, Bow(note, 9 * beat, 60 / 60 / beat * 4), 0.10, (-0.6, 0.6, 0)[k], 0.5)
    for i in (6, 14, 22, 29, 30, 31):
        loop.Add(i * beat, Bow(86 + i % 3, 0.8), 0.05, 0.4, 0.9)
    Save("music_hunt", loop.Finish(2.0, 3500).mean(axis=1), 0.6)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    Sounds()
    Waltz("music_menu", 92, False, MusicBox, 0.6)
    Waltz("music_tea", 104, True, Piano, 0.55)
    Downstairs()
    Upstairs()
    Attic()
    Hunt()
    for file in sorted(OUT.glob("*.wav")):
        print(f"{file.name:18} {file.stat().st_size / 1e6:.2f} MB")
