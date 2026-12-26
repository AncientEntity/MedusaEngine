"""Synthesises all music and sound effects into game/deckhand/audio. Needs numpy: python game/deckhand/tools/make_audio.py
Music is written on a circle: note tails and reverb that run past the end are added back at the start, so loops are exact."""
import os
import wave

import numpy as np

SR = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audio")
rng = np.random.default_rng(7)
NOTES = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}


def F(note):
    if isinstance(note, (int, float)):
        return 440 * 2 ** ((note - 69) / 12)
    return 440 * 2 ** ((NOTES[note[:-1]] + 12 * (int(note[-1]) + 1) - 69) / 12)


def T(n):
    return np.arange(int(n * SR)) / SR


def Save(name, x, peak=.8):
    x = np.asarray(x, float)
    x = x / max(1e-9, np.abs(x).max()) * peak
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
        f.writeframes((x * 32767).astype("<i2").tobytes())


def LowPass(x, cut, order=1):
    """Applied in the frequency domain. Fine for whole sounds."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    return np.fft.irfft(np.fft.rfft(x) / (1 + (f / cut) ** 2) ** order, n)


def HighPass(x, cut, order=1):
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    r = (f / cut) ** 2
    return np.fft.irfft(np.fft.rfft(x) * (r / (1 + r)) ** order, n)


def Env(t, a, d, s=0, sustainUntil=0, r=.05):
    e = np.minimum(1, t / max(a, 1e-4))
    after = np.maximum(0, t - a)
    if sustainUntil:
        e = e * (s + (1 - s) * np.exp(-after / d))
        return e * np.clip(1 - (t - sustainUntil) / r, 0, 1)
    return e * np.exp(-after / d)


# ------------------------------------------------------------------ instruments
def Pluck(f, d, bright=1.0):
    t = T(1.6)
    x = sum(np.sin(2 * np.pi * f * k * t * (1 + .0004 * k * k)) / k ** (1.5 / bright) * np.exp(-t * (2.6 + k * 1.7)) for k in range(1, 9))
    return x * np.minimum(1, t / .003)


def Marimba(f, d):
    t = T(1.0)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 5) + .35 * np.sin(2 * np.pi * f * 3.9 * t) * np.exp(-t * 16)) * np.minimum(1, t / .002)


def Accordion(f, d):
    t = T(d + .12)
    x = 0
    for det in (-.0045, .0045):
        for k in range(1, 12):
            if f * k < SR * .42:
                x = x + np.sin(2 * np.pi * f * (1 + det) * k * t + k) / k ** 1.25 * (1.25 if k % 2 else .7)
    return x * Env(t, .035, .5, .72, d, .11) * (1 + .06 * np.sin(2 * np.pi * 5.5 * t))


def Pad(f, d):
    t = T(d + .5)
    x = 0
    for det in (-.006, 0, .006):
        for k in range(1, 6):
            x = x + np.sin(2 * np.pi * f * (1 + det) * k * t + det * 900) / k ** 2
    return x * Env(t, .35, 4, .85, d, .5)


def Bass(f, d):
    t = T(d + .08)
    x = np.sin(2 * np.pi * f * t) + .5 * np.sin(4 * np.pi * f * t) + .22 * np.sin(6 * np.pi * f * t) + .1 * np.sin(8 * np.pi * f * t)
    return x * Env(t, .008, .55, .25, d, .08)


def Brass(f, d):
    t = T(d + .1)
    x = 0
    for k in range(1, 12):
        if f * k < SR * .42:
            x = x + np.sin(2 * np.pi * f * k * t) / k * np.clip((t / .09) ** (k * .18), 0, 1)
    return x * Env(t, .04, .8, .7, d, .1)


def Growl(f, d):
    t = T(d + .05)
    x = sum(np.sin(2 * np.pi * f * k * t + .8 * np.sin(2 * np.pi * f * .5 * t)) / k for k in range(1, 9))
    return np.tanh(x * 1.3) * Env(t, .006, .22, .35, d, .05)


def Kick(f=0, d=0):
    t = T(.32)
    return np.sin(2 * np.pi * (48 * t + 70 / 26 * (1 - np.exp(-t * 26)))) * np.exp(-t * 11) + .2 * rng.normal(size=len(t)) * np.exp(-t * 300)


def Stomp(f=0, d=0):
    t = T(.3)
    return LowPass(rng.normal(size=len(t)), 260, 2) * np.exp(-t * 16) * 4 + Kick()[:len(t)] * .5


def Clap(f=0, d=0):
    t = T(.22)
    e = sum(np.exp(-np.maximum(0, t - o) * 60) * (t >= o) for o in (0, .011, .023))
    return HighPass(LowPass(rng.normal(size=len(t)), 3600), 900) * e * np.exp(-t * 9)


def Shaker(f=0, d=0):
    t = T(.09)
    return HighPass(rng.normal(size=len(t)), 5200, 2) * np.minimum(1, t / .012) * np.exp(-t * 42)


def Tom(f, d=0):
    t = T(.4)
    return np.sin(2 * np.pi * (f * t + f * .6 / 18 * (1 - np.exp(-t * 18)))) * np.exp(-t * 8)


# ------------------------------------------------------------------ the loop canvas
class Loop:
    def __init__(self, seconds):
        self.n = int(round(seconds * SR))
        self.x = np.zeros(self.n)

    def Add(self, sound, at, gain=1.0):
        i = (int(round(at * SR)) + np.arange(len(sound))) % self.n
        np.add.at(self.x, i, sound * gain)

    def Reverb(self, amount=.25, length=1.3):
        t = T(length)
        ir = rng.normal(size=len(t)) * np.exp(-t * 4.5 / length)
        ir = LowPass(ir, 3000)
        ir /= np.sqrt((ir ** 2).sum())
        pad = np.zeros(self.n)
        pad[:min(len(ir), self.n)] = ir[:self.n]
        self.x = self.x + amount * np.fft.irfft(np.fft.rfft(self.x) * np.fft.rfft(pad), self.n)
        return self

    def Filter(self, low=None, high=None):
        if low:
            self.x = LowPass(self.x, low)
        if high:
            self.x = HighPass(self.x, high)
        return self


def Melody(loop, inst, bars, start, unit, gain, transpose=0, swing=0):
    """bars: strings like "D4:2 F4:1 A4:3", lengths in units."""
    at = start
    for bar in bars:
        for token in bar.split():
            note, length = token.split(":")
            d = float(length) * unit
            if note != "-":
                loop.Add(inst(F(note) * 2 ** (transpose / 12), d * .94), at, gain)
            at += d


CHORDS = {"Dm": ("D", "F", "A"), "C": ("C", "E", "G"), "Am": ("A", "C", "E"), "Bb": ("Bb", "D", "F"), "A": ("A", "C#", "E"), "F": ("F", "A", "C"),
          "Gm": ("G", "Bb", "D"), "Eb": ("Eb", "G", "Bb"), "G": ("G", "B", "D"), "Fm": ("F", "Ab", "C")}


def Voicing(chord, low):
    """Chord tones from the midi note `low` upwards."""
    pcs = [NOTES[n] for n in CHORDS[chord]]
    return [m for m in range(low, low + 25) if m % 12 in pcs]


A = ["D4:2 F4:1 A4:3", "G4:2 E4:1 C4:3", "D4:1 E4:1 F4:1 A4:2 F4:1", "E4:3 A3:3",
     "D4:2 F4:1 A4:2 C5:1", "C5:2 G4:1 E4:3", "F4:2 D4:1 E4:2 C#4:1", "D4:6"]
Ac = ["Dm", "C", "Dm", "Am", "Dm", "C", "Bb/A", "Dm"]
B = ["A4:2 C5:1 F5:3", "E5:2 C5:1 G4:3", "Bb4:2 D5:1 G5:2 F5:1", "D5:3 A4:3",
     "D5:2 C5:1 Bb4:2 A4:1", "A4:2 F4:1 C5:3", "G4:1 A4:1 Bb4:1 A4:2 C#5:1", "D5:5 -:1"]
Bc = ["F", "C", "Gm", "Dm", "Bb", "F", "Gm/A", "Dm"]
C = ["Bb4:4 A4:2", "G4:3 E4:3", "A4:4 G4:2", "F4:6", "G4:4 F4:2", "E4:3 C#4:3", "D4:4 F4:2", "E4:6"]
Cc = ["Gm", "C", "F", "Bb", "Gm", "A", "Dm", "A"]


def Halves(chords):
    for c in chords:
        a, _, b = c.partition("/")
        yield a, b or a


def Voyage():
    e = 60 / 88 / 3             # An eighth note. Two dotted beats to a bar.
    bar = e * 6
    form = [(A, Ac), (B, Bc), (A, Ac), (C, Cc)]
    calm, drive = Loop(bar * 32), Loop(bar * 32)
    for s, (tune, chords) in enumerate(form):
        t0 = s * 8 * bar
        for b, (c1, c2) in enumerate(Halves(chords)):
            t = t0 + b * bar
            for half, ch in enumerate((c1, c2)):
                v = Voicing(ch, 57)
                for i, k in enumerate((0, 2, 1) if (b + half) % 2 else (0, 1, 2)):
                    calm.Add(Pluck(F(v[k + (half if s % 2 else 0)]), e), t + (half * 3 + i) * e, .20 if i == 0 else .14)
                root = Voicing(ch, 36)
                r = next(m for m in range(36, 49) if m % 12 == NOTES[CHORDS[ch][0]])
                calm.Add(Bass(F(r), e * 2.6), t + half * 3 * e, .20)
                drive.Add(Bass(F(r + (12 if half else 0)), e * 1.2), t + half * 3 * e, .34)
                drive.Add(Bass(F(r + 7), e * .8), t + (half * 3 + 2) * e, .22)
                for m in v[1:4]:
                    drive.Add(Accordion(F(m), e * .55), t + (half * 3 + 1) * e, .035)
                    drive.Add(Accordion(F(m), e * .5), t + (half * 3 + 2) * e, .028)
            for m in Voicing(c1, 52)[:3]:
                calm.Add(Pad(F(m), bar * .96), t, .045)
            fill = b == 7
            for i in range(6):
                drive.Add(Shaker(), t + i * e, .22 if i % 3 else .36)
            drive.Add(Stomp(), t, .55)
            drive.Add(Stomp(), t + 3 * e, .38)
            drive.Add(Clap(), t + 3 * e, .30)
            if fill:
                for i, f in enumerate((180, 160, 140, 120, 100)):
                    drive.Add(Tom(f), t + (3.5 + i * .5) * e, .3)
        if s in (0, 3):
            Melody(calm, Marimba, tune, t0, e, .24, 12 if s == 3 else 0)
        elif s == 1:
            Melody(calm, Marimba, tune, t0, e, .17)
        Melody(drive, Accordion, tune, t0, e, .13 if s != 3 else .09)
        if s == 2:
            Melody(drive, Accordion, tune, t0, e, .07, 12)
    calm.Reverb(.42, 1.6).Filter(low=5200)
    drive.Reverb(.16, .8)
    return calm.x, drive.x


def Boss():
    q = 60 / 138
    bar = q * 4
    n = 24
    calm, drive = Loop(bar * n), Loop(bar * n)
    chords = ["Dm", "Dm", "Eb", "Dm", "Dm", "Dm", "Gm", "A"] + ["Bb", "Bb", "Gm", "Gm", "Eb", "Eb", "A", "A"] + ["Dm", "Dm", "Eb", "Dm", "Gm", "Fm", "Eb", "A"]
    riff = (0, 0, 12, 0, 1, 0, 10, 7)
    for b, ch in enumerate(chords):
        t = b * bar
        r = next(m for m in range(33, 45) if m % 12 == NOTES[CHORDS[ch][0]])
        third = Voicing(ch, 57)
        for i in range(8):
            step = riff[i] if ch != "A" else (0, 0, 12, 0, 1, 0, 7, 4)[i]
            calm.Add(Growl(F(r + step), q * .42), t + i * q / 2, .17 if i % 2 else .22)
        for m in Voicing(ch, 50)[:3]:
            calm.Add(Pad(F(m), bar * .97), t, .085)
        for i in range(16):
            arp = third[(i * 2 + b) % 5]
            calm.Add(Marimba(F(arp + 12), .2), t + i * q / 4, .06 if i % 4 else .11)
        for k in (0, 1.5, 2, 3.5) if b % 2 else (0, 1.5, 2.5):
            drive.Add(Kick(), t + k * q, .8)
        for k in (1, 3):
            drive.Add(Clap(), t + k * q, .55)
        for i in range(8):
            drive.Add(Shaker(), t + i * q / 2, .3 if i % 2 else .2)
        if b % 4 == 3:
            for i, f in enumerate((170, 170, 130, 130, 100, 100)):
                drive.Add(Tom(f), t + (2.5 + i * .25) * q, .42)
        for m in Voicing(ch, 50)[:3]:
            drive.Add(Brass(F(m), q * .35), t, .05)
            drive.Add(Brass(F(m), q * .3), t + 1.5 * q, .045)
    lead = ["D5:3 F5:1", "E5:1 D5:1 A4:2", "Bb4:2 Eb5:2", "D5:4", "D5:3 F5:1", "A5:2 F5:2", "G5:1 F5:1 D5:2", "C#5:2 E5:2",
            "F5:4", "D5:2 F5:2", "G5:3 F5:1", "D5:4", "Eb5:2 G5:2", "Bb5:3 G5:1", "A5:4", "E5:2 C#5:2",
            "D5:3 F5:1", "A5:3 G5:1", "G5:2 Eb5:2", "D5:4", "G5:2 Bb5:2", "Ab5:2 F5:2", "Eb5:2 G5:2", "A5:2 C#5:2"]
    Melody(drive, Brass, lead, 0, q, .13)
    Melody(drive, Accordion, lead, 0, q, .07, -12)
    calm.Reverb(.35, 1.4).Filter(low=4600)
    drive.Reverb(.2, .9)
    return calm.x, drive.x


def Menu():
    e = 60 / 66 / 3
    bar = e * 6
    x = Loop(bar * 16)
    tune = ["F4:2 A4:1 C5:3", "D5:2 C5:1 A4:3", "Bb4:2 A4:1 G4:2 F4:1", "G4:3 C4:3", "F4:2 A4:1 C5:2 F5:1", "E5:2 D5:1 C5:3", "Bb4:1 C5:1 D5:1 C5:2 E4:1", "F4:6"]
    chords = ["F", "Dm", "Gm", "C", "F", "Am", "Gm/C", "F"]
    for s in range(2):
        for b, (c1, c2) in enumerate(Halves(chords)):
            t = (s * 8 + b) * bar
            for half, ch in enumerate((c1, c2)):
                v = Voicing(ch, 53)
                r = next(m for m in range(36, 48) if m % 12 == NOTES[CHORDS[ch][0]])
                x.Add(Bass(F(r), e * 2.4), t + half * 3 * e, .24)
                for i in (1, 2):
                    for m in v[:3]:
                        x.Add(Pluck(F(m), e), t + (half * 3 + i) * e, .07)
                if s:
                    x.Add(Marimba(F(v[2 + half] + 12), e), t + (half * 3 + 1.5) * e, .10)
            for m in Voicing(c1, 53)[:3]:
                x.Add(Pad(F(m), bar * .95), t, .035)
    Melody(x, Accordion, tune, 0, e, .15)
    Melody(x, Accordion, tune, 8 * bar, e, .13, 0)
    Melody(x, Accordion, ["A4:3 F4:3", "F4:3 F4:3", "D4:3 D4:3", "E4:3 E4:3", "A4:3 A4:3", "G4:3 E4:3", "D4:3 E4:3", "C4:6"], 8 * bar, e, .06)
    x.Reverb(.35, 1.5)
    return x.x


def End():
    e = 60 / 54 / 3
    bar = e * 6
    x = Loop(bar * 8)
    for b, (c1, c2) in enumerate(Halves(["Dm", "Bb", "Gm", "A", "Dm", "F", "Gm/A", "Dm"])):
        for half, ch in enumerate((c1, c2)):
            v = Voicing(ch, 50)
            for i in range(3):
                x.Add(Pluck(F(v[i + half]), e), b * bar + (half * 3 + i) * e, .16)
            r = next(m for m in range(36, 48) if m % 12 == NOTES[CHORDS[ch][0]])
            x.Add(Bass(F(r), e * 2.7), b * bar + half * 3 * e, .2)
        for m in Voicing(c1, 50)[:3]:
            x.Add(Pad(F(m), bar * .97), b * bar, .05)
    Melody(x, Accordion, ["A4:4 F4:2", "D4:4 F4:2", "G4:3 Bb4:3", "A4:6", "D5:4 C5:2", "A4:4 F4:2", "G4:3 E4:3", "D4:6"], 0, e, .11)
    x.Reverb(.5, 1.8)
    return x.x


def Music():
    calm, drive = Voyage()
    peak = np.abs(calm + drive).max()       # Stems share one scale, so that together they never clip.
    Save("voyage_calm", calm, .84 * np.abs(calm).max() / peak); Save("voyage_drive", drive, .84 * np.abs(drive).max() / peak)
    calm, drive = Boss()
    peak = np.abs(calm + drive).max()
    Save("boss_calm", calm, .86 * np.abs(calm).max() / peak); Save("boss_drive", drive, .86 * np.abs(drive).max() / peak)
    Save("menu", Menu(), .62)
    Save("end", End(), .6)


# ------------------------------------------------------------------ effects
def Noise(d):
    return rng.normal(size=int(d * SR))


def Sweep(f0, f1, d, shape="sin", curve=1.0):
    t = T(d)
    f = f0 + (f1 - f0) * (t / d) ** curve
    p = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(p) if shape == "sin" else (np.sign(np.sin(p)) * .6 if shape == "square" else 2 / np.pi * np.arcsin(np.sin(p)))


def Join(*parts):
    """(sound, start) pairs, mixed."""
    n = max(int(s * SR) + len(x) for x, s in parts)
    out = np.zeros(n)
    for x, s in parts:
        i = int(s * SR)
        out[i:i + len(x)] += x
    return out


def Fade(x, a=.002, r=.02):
    n, m = max(1, int(a * SR)), max(1, int(r * SR))
    x = x.copy()
    x[:n] *= np.linspace(0, 1, n)
    x[-m:] *= np.linspace(1, 0, m)
    return x


def Decay(x, rate):
    return x * np.exp(-np.arange(len(x)) / SR * rate)


def Watery(d, f0, f1, rate=9):
    return Decay(Sweep(f0, f1, d, curve=.6), rate)


def Effects():
    def Put(name, x, peak):
        Save(name, Fade(x), peak)
    Put("click", Join((Decay(Sweep(520, 380, .06, "tri"), 50), 0), (Decay(Sweep(900, 700, .05), 70), .015)), .4)
    Put("hover", Decay(Sweep(700, 760, .035, "tri"), 90), .14)
    Put("card", Join((Decay(HighPass(Noise(.07), 2200), 60), 0), (Decay(Sweep(420, 560, .07, "tri"), 45), .01)), .34)
    Put("deny", Join((Decay(Sweep(190, 170, .09, "square"), 18), 0), (Decay(Sweep(150, 130, .13, "square"), 16), .1)), .26)
    Put("cast", LowPass(HighPass(Noise(.34), 700), 3800) * np.sin(np.linspace(0, np.pi, int(.34 * SR))) ** 2, .32)
    Put("plop", Join((Watery(.16, 260, 900, 18), 0), (Decay(LowPass(Noise(.12), 1800), 34) * .25, 0)), .5)
    Put("reel", Join((Decay(HighPass(Noise(.02), 2500), 260), 0), (Decay(Sweep(1500, 1200, .02, "tri"), 200) * .5, 0)), .4)
    Put("hook", Join((Decay(Sweep(500, 1050, .09, "tri"), 14), 0), (Decay(Sweep(1050, 1400, .12, "tri"), 18), .08)), .5)
    Put("alert", Join((Decay(Sweep(880, 900, .07, "square"), 20), 0), (Decay(Sweep(1180, 1200, .1, "square"), 20), .075)), .26)
    Put("chomp", Join((Decay(LowPass(Noise(.1), 1500, 2), 30) * 3, 0), (Decay(Sweep(240, 90, .16, "tri"), 14), 0), (Watery(.18, 140, 420, 12) * .8, .09)), .72)
    scale = ["D5", "F5", "A5", "C6", "D6"]
    for n in range(1, 6):
        notes = scale[:n + 1] if n > 1 else ["D5"]
        Put(f"chain{n}", Join(*[(Marimba(F(k), .3)[:int(.55 * SR)] + .3 * Decay(Sweep(F(k), F(k), .55, "tri"), 7), i * .065) for i, k in enumerate(notes[-3:] if n > 3 else notes)]), .42 + n * .05)
    Put("zap", Decay(Sweep(1400, 160, .3, "square") * np.sign(np.sin(2 * np.pi * 47 * T(.3))) + HighPass(Noise(.3), 3000) * .3, 9), .42)
    splash = lambda d, r: Decay(HighPass(LowPass(Noise(d), 5200), 420) * np.minimum(1, T(d) / .012), r)
    Put("splash", Join((splash(.5, 8), 0), (Watery(.12, 300, 800, 20) * .5, .1), (Watery(.1, 420, 1000, 22) * .35, .2)), .55)
    Put("land", Join((Pluck(F("A4"), .2)[:int(.4 * SR)], 0), (Pluck(F("D5"), .2)[:int(.5 * SR)], .08)), .46)
    Put("turn", Join((Marimba(F("D5"), .3)[:int(.4 * SR)], 0), (Marimba(F("A5"), .3)[:int(.5 * SR)], .11)), .42)
    Put("ready", Join(*[(Pluck(F(n), .3, 1.3)[:int(.5 * SR)], i * .07) for i, n in enumerate(("D4", "A4", "D5"))]), .5)
    Put("throw", LowPass(HighPass(Noise(.22), 500), 2600) * np.sin(np.linspace(0, np.pi, int(.22 * SR))) ** 1.5 + .25 * Fade(Sweep(260, 620, .22), .05, .1), .4)
    slap = lambda d, low: Join((Decay(LowPass(Noise(d), 3400), 28) * 1.1, 0), (Decay(Sweep(low * 2.6, low, d, "tri", .5), 17), 0))
    Put("hit", slap(.2, 80), .68)
    Put("bighit", Join((slap(.42, 46), 0), (Decay(LowPass(Noise(.5), 700, 2), 9) * 2.4, .01)), .88)
    Put("hurt", Join((slap(.35, 52), 0), (Decay(LowPass(Noise(.24), 1600) * np.sign(np.sin(2 * np.pi * 31 * T(.24))), 12) * 1.2, .04)), .82)
    Put("block", Join(*[(Decay(np.sin(2 * np.pi * f * T(.35)), r) * g, 0) for f, g, r in ((392, 1, 12), (587, .7, 14), (988, .4, 20))]), .42)
    Put("clank", Join(*[(Decay(np.sin(2 * np.pi * f * T(.3)), r) * g, 0) for f, g, r in ((310, 1, 20), (743, .8, 24), (1290, .6, 30), (2210, .35, 40))], (Decay(Noise(.03), 150) * .7, 0)), .46)
    Put("venom", Join(*[(Watery(.12, f, f * 2.1, 18), i * .06) for i, f in enumerate((210, 330, 260, 400))]), .42)
    Put("debuff", Decay(Sweep(620, 210, .4, "tri", .7) * (1 + .5 * np.sin(2 * np.pi * 17 * T(.4))), 5), .36)
    Put("heal", Join(*[(Marimba(F(n), .3)[:int(.5 * SR)], i * .075) for i, n in enumerate(("F5", "A5", "C6"))]), .42)
    Put("energy", Join(*[(Decay(Sweep(F(n), F(n), .16, "tri"), 18), i * .05) for i, n in enumerate(("A4", "D5", "A5"))]), .44)
    Put("crack", Join((Decay(HighPass(Noise(.09), 1500), 50), 0), (Decay(HighPass(Noise(.12), 900), 40) * .8, .06), (Decay(Sweep(500, 200, .1, "tri"), 30), .06)), .5)
    Put("lunge", Decay(Sweep(150, 320, .28, "tri") + LowPass(Noise(.28), 900) * 1.4, 6) * np.minimum(1, T(.28) / .06), .5)
    t = T(.75)
    roar = np.tanh(2.2 * sum(np.sin(2 * np.pi * np.cumsum(62 * k * (1 + .35 * np.sin(np.pi * t / .75)) + 9 * np.sin(2 * np.pi * 23 * t)) / SR) / k for k in range(1, 8)))
    Put("roar", (roar + LowPass(Noise(.75), 1200) * .7) * np.sin(np.pi * np.minimum(1, t / .75 + .08)) ** .8, .6)
    Put("ink", Join((Decay(LowPass(Noise(.6), 700, 2) * 3, 5), 0), (Watery(.4, 320, 90, 6), .02)), .5)
    Put("wave", LowPass(HighPass(Noise(1.15), 260), 2100) * np.sin(np.linspace(0, np.pi, int(1.15 * SR))) ** 1.6, .4)
    Put("die", Join((Decay(Sweep(330, 38, 1.1, "tri", .6) * (1 + .4 * np.sin(2 * np.pi * 14 * T(1.1))), 2.2), 0), (Decay(LowPass(Noise(1.2), 900, 2) * 3, 3), .1), (splash(.9, 4), .35)), .85)
    Put("win", Join(*[(Accordion(F(n), d) * .5 + Marimba(F(n), d)[:int((d + .12) * SR)].sum() * 0, s) for n, s, d in (("D4", 0, .12), ("F4", .14, .12), ("A4", .28, .12), ("D5", .42, .6), ("A4", .42, .6), ("F#4", .42, .6))]), .5)
    Put("lose", Join(*[(Accordion(F(n), d) * .5, s) for n, s, d in (("A4", 0, .28), ("G4", .3, .28), ("F4", .6, .28), ("D4", .9, 1.0), ("A3", .9, 1.0))]), .5)
    Put("tackle", Join(*[(Pluck(F(n), .3, 1.4)[:int(.8 * SR)], i * .08) for i, n in enumerate(("D4", "F#4", "A4", "D5", "F#5"))]), .56)
    t = T(1.1)
    horn = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.1 for f in (110, 138.6) for k in range(1, 9))
    Put("horn", LowPass(horn, 1500) * np.minimum(1, t / .09) * np.clip((1.1 - t) / .3, 0, 1), .5)
    Put("thunder", LowPass(Noise(2.2), 240, 2) * np.minimum(1, T(2.2) / .05) * np.exp(-T(2.2) * 1.9) * (1 + .5 * np.sin(2 * np.pi * 3.1 * T(2.2))), .5)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    Music()
    Effects()
