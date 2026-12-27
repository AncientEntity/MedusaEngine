"""Synthesises all music and sound effects into game/undermost/audio/*.wav. Run: python game/undermost/tools/makeaudio.py"""
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 22050
rng = np.random.default_rng(4)
OUT = "game/undermost/audio/"


def save(name, x, peak=0.8):
    x = np.asarray(x, float)
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    data = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(OUT + name + ".wav", "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes(data.tobytes())


def filt(x, kind, f, order=2):
    return sosfilt(butter(order, np.array(f) / (SR / 2), kind, output="sos"), x)


def T(d):
    return np.arange(int(d * SR)) / SR


def freq(m):
    return 440 * 2 ** ((m - 69) / 12)


def sweep(f0, f1, d, curve=1.0):
    t = T(d); f = f0 + (f1 - f0) * (t / d) ** curve
    return 2 * np.pi * np.cumsum(f) / SR


def noise(d):
    return rng.uniform(-1, 1, int(d * SR))


def env(d, a=0.005, k=6):
    t = T(d)
    return np.minimum(1, t / a) * np.exp(-k * t / d) * np.minimum(1, (d - t) / 0.01)


# ------------------------------------------------------------ instruments
def pluck(m, d=1.2):
    t = T(d); f = freq(m)
    return (np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-6 * t) + 0.2 * np.sin(2 * np.pi * 4.01 * f * t) * np.exp(-14 * t)) * env(d, 0.003, 5)


def pad(m, d):
    t = T(d); f = freq(m); x = 0
    for det in (-0.004, 0, 0.005):
        ph = 2 * np.pi * f * (1 + det) * t
        x = x + sum(np.sin(ph * k) / k ** 1.8 for k in range(1, 7))
    a = min(0.7, d * 0.3)
    return x / 3 * np.clip(t / a, 0, 1) * np.clip((d - t) / a, 0, 1)


def bass(m, d):
    t = T(d); f = freq(m)
    x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) + 0.25 * np.sign(np.sin(2 * np.pi * f * t))
    return filt(x, "low", 700) * env(d, 0.006, 2.5)


def reed(m, d):
    t = T(d); f = freq(m); vib = 0.004 * np.sin(2 * np.pi * 5 * t) * np.clip(t / 0.4, 0, 1)
    ph = 2 * np.pi * f * np.cumsum(1 + vib) / SR
    x = sum(np.sin(ph * k) / k * (1 if k % 2 else 0.25) for k in range(1, 8))
    return filt(x, "low", 2600) * np.clip(t / 0.04, 0, 1) * np.clip((d - t) / 0.08, 0, 1)


def kick(d=0.28):
    return np.sin(sweep(150, 42, d, 0.35)) * env(d, 0.002, 6)


def tom(m, d=0.35):
    return np.sin(sweep(freq(m) * 1.6, freq(m), d, 0.3)) * env(d, 0.002, 5) + 0.1 * filt(noise(d), "low", 900) * env(d, 0.002, 12)


def shaker(d=0.07):
    return filt(noise(d), "high", 5000) * env(d, 0.01, 5)


def pick(p=1.0, d=0.25):   # pickaxe on stone
    t = T(d)
    return (sum(np.sin(2 * np.pi * f * p * t) * np.exp(-k * t) for f, k in ((2093, 30), (3310, 45), (4710, 60))) * 0.4
            + filt(noise(d), "high", 2500) * np.exp(-90 * t) * 0.8)


def snare(d=0.2):
    return filt(noise(d), "band", [900, 6000]) * env(d, 0.002, 7) + 0.5 * np.sin(sweep(240, 160, d)) * env(d, 0.002, 12)


class Song:
    def __init__(self, bpm, beats):
        self.b = 60 / bpm
        self.n = int(beats * self.b * SR)
        self.x = np.zeros(self.n)

    def add(self, beat, s, v=1.0):
        i = int(beat * self.b * SR) % self.n
        idx = (i + np.arange(len(s))) % self.n   # tails wrap, so the loop is seamless
        np.add.at(self.x, idx, s * v)

    def echo(self, beats, g):
        d = int(beats * self.b * SR)
        self.x = self.x + g * np.roll(self.x, d) + g * g * np.roll(self.x, 2 * d)


def chordpads(s, prog, per, v, off=0):
    for i, ch in enumerate(prog):
        for m in ch:
            s.add(i * per, pad(m + off, per * s.b * 1.12), v)


# ------------------------------------------------------------ menu: slow music box under the earth, D minor, 72 bpm, 12 bars
menu = Song(72, 48)
Dm, Bb, F, C, Gm, A = [50, 57, 62, 65], [46, 53, 58, 62], [41, 53, 57, 60], [48, 52, 55, 60], [43, 50, 58, 62], [45, 52, 57, 61]
prog = [Dm, Bb, F, C, Dm, Gm, Bb, A, Dm, F, Gm, A]
chordpads(menu, prog, 4, 0.10)
for i, ch in enumerate(prog):
    menu.add(i * 4, bass(ch[0] - 12 if ch[0] > 45 else ch[0], 3 * menu.b), 0.3)
    for k, n in enumerate((0, 2, 3, 2, 1, 3, 2, 3)):
        menu.add(i * 4 + k * 0.5, pluck(ch[n] + 12, 1.0), 0.13)
mel = [(0, 77, 1.5), (1.5, 76, .5), (2, 74, 2), (4, 74, 1), (5, 77, 1), (6, 82, 2), (8, 81, 1.5), (9.5, 79, .5), (10, 77, 2), (12, 76, 3),
       (16, 77, 1.5), (17.5, 79, .5), (18, 81, 2), (20, 82, 1), (21, 81, 1), (22, 79, 2), (24, 77, 1.5), (25.5, 74, .5), (26, 70, 2), (28, 73, 1.5), (29.5, 76, .5), (30, 81, 2),
       (32, 86, 1.5), (33.5, 84, .5), (34, 81, 2), (36, 84, 1), (37, 81, 1), (38, 77, 2), (40, 79, 1), (41, 77, 1), (42, 74, 2), (44, 76, 1.5), (45.5, 73, .5), (46, 69, 2)]
for b, m, d in mel:
    menu.add(b, pluck(m, 2.2), 0.3)
for b in range(48):
    if b % 4 == 2:
        menu.add(b, pick(0.5 if b % 8 == 2 else 0.6), 0.035)
menu.echo(0.75, 0.32)
save("music_menu", menu.x, 0.6)

# ------------------------------------------------------------ game: work song, D dorian, 104 bpm, 24 bars
G = [43, 55, 59, 62]; Am = [45, 52, 57, 60]
prog = [Dm, Dm, G, G, Bb, C, Dm, Dm, Dm, Am, G, Bb, F, C, Dm, A, F, C, Gm, Dm, Bb, F, Gm, A]
work = Song(104, 96)
hot = Song(104, 96)
chordpads(work, prog, 4, 0.075)
for i, ch in enumerate(prog):
    r = ch[0] - 12 if ch[0] > 45 else ch[0]
    for k, (o, d) in enumerate(((0, .9), (1.5, .45), (2, .9), (3.5, .45))):
        work.add(i * 4 + o, bass(r + (7 if k == 1 else 0), d * work.b), 0.30)
    pat = ((0, 1), (.75, 2), (1.5, 3), (2, 1), (2.75, 3), (3.25, 2)) if i % 2 == 0 else ((.5, 3), (1, 2), (1.75, 1), (2.5, 2), (3, 3), (3.5, 2))
    for o, n in pat:
        work.add(i * 4 + o, pluck(ch[n] + 12, 0.6), 0.13)
    work.add(i * 4, kick(), 0.38); work.add(i * 4 + 2.5, kick(), 0.25)
    work.add(i * 4 + 1, pick(0.8), 0.10); work.add(i * 4 + 3, pick(0.8), 0.13)
    if i % 4 == 3:
        work.add(i * 4 + 3.5, pick(1.0), 0.07)
    for k in range(8):
        work.add(i * 4 + k * 0.5 + (0.04 if k % 2 else 0), shaker(), 0.07 if k % 2 else 0.035)
    # the hot layer: toms, eighth note bass, tremolo strings
    for k in range(8):
        hot.add(i * 4 + k * 0.5, bass(r + (12 if k in (3, 6) else 0), 0.42 * hot.b), 0.30)
    for o, m in ((0, 38), (.75, 38), (1.5, 43), (2, 38), (2.75, 41), (3, 45), (3.5, 43)):
        hot.add(i * 4 + o, tom(m), 0.36)
    hot.add(i * 4 + 1, snare(), 0.22); hot.add(i * 4 + 3, snare(), 0.26)
    for k in range(16):
        hot.add(i * 4 + k * 0.25, reed(ch[3] + 12, 0.2 * hot.b), 0.05 if k % 4 else 0.085)
        hot.add(i * 4 + k * 0.25, reed(ch[2] + 12, 0.2 * hot.b), 0.04)
A1 = [(0, 74, 1), (1, 77, .5), (1.5, 79, 1), (2.5, 77, 1.5), (4, 74, 1), (5, 72, .5), (5.5, 74, 2.5), (8, 71, 1), (9, 74, .5), (9.5, 79, 1), (10.5, 77, 1.5), (12, 74, 1), (13, 71, .5), (13.5, 74, 2),
      (16, 74, 1), (17, 77, 1), (18, 82, 2), (20, 79, 1), (21, 76, 1), (22, 72, 2), (24, 74, 4)]
A2 = [(32, 81, 1.5), (33.5, 79, .5), (34, 77, 2), (36, 76, 1.5), (37.5, 72, .5), (38, 76, 2), (40, 79, 1), (41, 77, 1), (42, 74, 2), (44, 77, 1), (45, 74, 1), (46, 70, 2),
      (48, 72, 1), (49, 77, 1), (50, 81, 2), (52, 79, 1), (53, 76, 1), (54, 72, 2), (56, 74, 3), (60, 76, 1), (61, 73, 1), (62, 69, 2)]
A3 = [(64, 84, 1.5), (65.5, 81, .5), (66, 77, 2), (68, 79, 1.5), (69.5, 76, .5), (70, 72, 2), (72, 74, 1), (73, 77, 1), (74, 82, 2), (76, 81, 3), (80, 82, 1.5), (81.5, 81, .5), (82, 77, 2),
      (84, 81, 1), (85, 79, 1), (86, 77, 2), (88, 74, 1), (89, 77, 1), (90, 79, 2), (92, 81, 1.5), (93.5, 79, .5), (94, 76, 1.5)]
for b, m, d in A1:
    work.add(b, reed(m - 12, d * work.b * .95), 0.085)
for b, m, d in A2:
    work.add(b, pluck(m, 1.4), 0.24)
for b, m, d in A3:
    work.add(b, reed(m - 12, d * work.b * .95), 0.08); work.add(b, pluck(m, 1.4), 0.17)
work.echo(0.75, 0.2)
save("music_work", work.x, 0.6)
save("music_heat", hot.x, 0.55)

# ------------------------------------------------------------ dawn (win) and ash (loss)
dawn = Song(84, 32)
P = [[50, 57, 62, 66], [55, 59, 62, 67], [47, 54, 59, 62], [45, 57, 61, 64]] * 2
chordpads(dawn, P, 4, 0.12)
for i, ch in enumerate(P):
    dawn.add(i * 4, bass(ch[0] - (12 if ch[0] > 47 else 0), 3.5 * dawn.b), 0.3)
    for k in range(8):
        dawn.add(i * 4 + k * .5, pluck(ch[(1, 2, 3, 2)[k % 4]] + 12, 1), 0.14)
for b, m in ((0, 78), (1, 81), (2, 86), (4, 83), (5.5, 81), (6, 79), (8, 78), (9, 74), (10, 78), (12, 76), (14, 73), (16, 78), (17, 81), (18, 90), (20, 88), (21.5, 86), (22, 83), (24, 86), (25, 85), (26, 83), (28, 81), (30, 85)):
    dawn.add(b, pluck(m, 2.4), 0.3)
dawn.echo(0.75, 0.35)
save("music_dawn", dawn.x, 0.6)
ash = Song(60, 16)
chordpads(ash, [Dm, Bb, Gm, A], 4, 0.14)
for b, m in ((0, 74), (1, 72), (2, 69), (4, 70), (5, 69), (6, 65), (8, 67), (9, 65), (10, 62), (12, 64), (14, 61)):
    ash.add(b, pluck(m, 3), 0.28)
ash.echo(1, 0.4)
save("music_ash", ash.x, 0.55)

# ------------------------------------------------------------ sound effects
for i in range(3):
    save(f"dig{i}", pick(0.55 + i * 0.09, 0.12) * 0.5 + filt(noise(.12), "low", 1800) * env(.12, .001, 9), 0.4)
for i in range(3):
    d = .28
    save(f"break{i}", filt(noise(d), "low", 1300 + 300 * i) * env(d, .001, 6) + 0.6 * np.sin(sweep(170 - 20 * i, 60, d, .5)) * env(d, .001, 7), 0.55)


def seq(notes, step, d, v=pluck):
    x = np.zeros(int((step * len(notes) + d) * SR) + 10)
    for i, m in enumerate(notes):
        s = v(m, d); k = int(i * step * SR); x[k:k + len(s)] += s
    return x


save("iron", seq([79, 84], .05, .25), 0.4)
save("glow", seq([88, 93, 96], .05, .4), 0.4)
save("chest", seq([74, 78, 81, 86, 90], .07, .5), 0.55)
ham = np.zeros(int(.5 * SR))
for k, p in ((0, .35), (.12, .4), (.24, .5)):
    s = pick(p, .2) + 0.8 * tom(45, .2); i = int(k * SR); ham[i:i + len(s)] += s
save("build", ham, 0.6)
save("repair", ham[:int(.35 * SR)] + 0.6 * np.pad(seq([84], 0, .3), (0, 10000))[:int(.35 * SR)], 0.5)
save("salvage", filt(noise(.4), "low", 1500) * env(.4, .002, 5) + .6 * seq([62, 57, 50], .08, .16)[:int(.4 * SR)], 0.5)
save("deny", np.sign(np.sin(2 * np.pi * 130 * T(.14))) * env(.14, .002, 2) * .5 + np.sin(2 * np.pi * 98 * T(.14)), 0.3)
save("rumble", filt(noise(.7), "low", 220) * env(.7, .05, 2), 0.7)
save("thud", np.sin(sweep(120, 35, .4, .4)) * env(.4, .001, 5) + .5 * filt(noise(.4), "low", 600) * env(.4, .001, 7), 0.85)
save("hiss", filt(noise(.7), "high", 3500) * np.linspace(.2, 1, int(.7 * SR)), 0.35)
save("boom", np.tanh(3 * (filt(noise(1.1), "low", 500) * env(1.1, .002, 5) * 2 + np.sin(sweep(110, 28, 1.1, .4)) * env(1.1, .002, 5))), 0.9)
save("hurt", np.sin(sweep(420, 130, .25)) * env(.25, .002, 3) + .4 * filt(noise(.25), "band", [400, 2500]) * env(.25, .002, 6), 0.6)
save("death", seq([69, 65, 62, 57, 50], .13, .5, lambda m, d: reed(m, d) * env(d, .01, 3)), 0.6)
save("arrive", seq([81, 86], .08, .3), 0.35)
save("lost", seq([70, 65, 61], .14, .5, lambda m, d: reed(m, d) * env(d, .01, 3)), 0.45)
al = np.zeros(int(1.7 * SR))
for k in (0, .55, 1.1):
    s = (reed(57, .45) + reed(58, .45) * .7) * env(.45, .02, 1.5); i = int(k * SR); al[i:i + len(s)] += s
save("alarm", al, 0.6)
save("fizz", filt(noise(.5), "high", 2500) * env(.5, .01, 5), 0.35)
save("burn", filt(noise(1.2), "low", 900) * env(1.2, .02, 3) + .5 * np.sin(sweep(90, 40, 1.2)) * env(1.2, .02, 4), 0.7)
seal = np.zeros(int(3 * SR))
g = filt(noise(2.6), "low", 260) * np.clip(np.linspace(0, 6, int(2.6 * SR)), 0, 1) * np.linspace(1, .4, int(2.6 * SR)); seal[:len(g)] += g * 1.2
s = seq([50, 57, 62, 66, 69, 74, 78], .16, 1.4); seal[int(.4 * SR):int(.4 * SR) + len(s)] += s[:len(seal) - int(.4 * SR)] * .5
save("seal", seal, 0.8)
save("boon", seq([62, 69, 74, 78, 81, 86], .06, .9), 0.5)
save("goal", seq([74, 81], .1, .5), 0.4)
save("hover", pluck(86, .06), 0.2)
save("click", pluck(74, .12) + .5 * pick(.5, .12), 0.35)
save("land", filt(noise(.1), "low", 700) * env(.1, .001, 6), 0.3)
n = int(.6 * SR); j = filt(rng.uniform(-1, 1, n * 3), "band", [300, 2200])[n:2 * n + 2000]
f = np.linspace(0, 1, 2000); jet = j[:n].copy(); jet[:2000] = jet[:2000] * f + j[n:n + 2000] * (1 - f)
save("jet", jet, 0.35)
