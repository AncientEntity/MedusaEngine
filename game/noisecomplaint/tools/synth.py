"""Tiny offline synthesiser used by make_music.py and make_sfx.py. Needs numpy and scipy (asset building only)."""
import wave
from functools import lru_cache

import numpy as np
from scipy.signal import butter, sosfilt

SR = 32000
NOTES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
rng = np.random.default_rng(3)


def Midi(name):
    return NOTES[name[:-1]] + (int(name[-1]) + 1) * 12


def Freq(note):
    if isinstance(note, str):
        note = Midi(note)
    return 440.0 * 2 ** ((note - 69) / 12)


def T(duration):
    return np.arange(int(duration * SR)) / SR


def Env(n, attack, decay, sustain, release):
    """n samples long including the release."""
    a, d, r = int(attack * SR), int(decay * SR), int(release * SR)
    env = np.full(n, float(sustain))
    a = min(a, n)
    env[:a] = np.linspace(0, 1, a, endpoint=False)
    end = min(n, a + d)
    env[a:end] = np.linspace(1, sustain, d)[:end - a] if d else sustain
    r = min(r, n)
    if r:
        env[n - r:] *= np.linspace(1, 0, r)
    return env


def Filter(x, kind, cutoff, order=2):
    cutoff = np.clip(np.asarray(cutoff, float), 20, SR * 0.49)
    return sosfilt(butter(order, cutoff, kind, fs=SR, output="sos"), x)


def Additive(freq, duration, partials, vibrato=0.0, vibratoRate=5.5, phase=0.0):
    """partials: list of amplitudes for harmonics 1, 2, 3..."""
    t = T(duration)
    sweep = np.minimum(1, t / 0.25)
    ph = 2 * np.pi * freq * t + (vibrato * freq / vibratoRate) * sweep * np.sin(2 * np.pi * vibratoRate * t) + phase
    out = np.zeros_like(t)
    for i, amp in enumerate(partials):
        if amp and freq * (i + 1) < SR * 0.45:
            out += amp * np.sin(ph * (i + 1))
    return out


def Saw(freq, duration, bright=1.0, **kw):
    count = min(60, int(SR * 0.45 / freq))
    return Additive(freq, duration, [(1 / k) * np.exp(-(1 - bright) * k * 0.35) for k in range(1, count + 1)], **kw) * 0.6


def Square(freq, duration, bright=1.0, **kw):
    count = min(60, int(SR * 0.45 / freq))
    return Additive(freq, duration, [(1 / k if k % 2 else 0) * np.exp(-(1 - bright) * k * 0.2) for k in range(1, count + 1)], **kw) * 0.8


def Noise(duration):
    return rng.uniform(-1, 1, int(duration * SR))


# --- Drums ---
@lru_cache(None)
def Kick(punch=1.0, length=0.32, low=46):
    t = T(length)
    f = low + 130 * punch * np.exp(-t * 32)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)
    x[:200] += Noise(1)[:200] * 0.25 * np.linspace(1, 0, 200)
    return np.tanh(x * 1.7) * 0.9


@lru_cache(None)
def Snare(tone=190, length=0.2, bright=1.0):
    t = T(length)
    n = Filter(Noise(length), "highpass", 1400) * np.exp(-t * 22) * 0.75 * bright
    return n + np.sin(2 * np.pi * tone * t) * np.exp(-t * 26) * 0.5


@lru_cache(None)
def Clap():
    t = T(0.22)
    env = sum(np.where(t >= d, np.exp(-(t - d) * k), 0) for d, k in ((0, 120), (0.012, 120), (0.024, 26)))
    return Filter(Noise(0.22), "bandpass", (900, 4200)) * env * 0.9


@lru_cache(None)
def Hat(length=0.05, cut=7500):
    t = T(length)
    return Filter(Noise(length), "highpass", cut) * np.exp(-t * (4.5 / length)) * 0.5


@lru_cache(None)
def Tick(freq=2600):
    t = T(0.04)
    return np.sin(2 * np.pi * freq * t) * np.exp(-t * 160) * 0.6


@lru_cache(None)
def Tom(freq=110, length=0.35):
    t = T(length)
    return np.sin(2 * np.pi * np.cumsum(freq * (1 + 0.6 * np.exp(-t * 25))) / SR) * np.exp(-t * 9) * 0.9


@lru_cache(None)
def Anvil(freq=880, length=0.45):
    t = T(length)
    x = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t * d) for r, a, d in
            ((1, 0.5, 11), (2.76, 0.4, 14), (5.4, 0.25, 19), (1.49, 0.25, 10)))
    x[:300] += Noise(1)[:300] * np.linspace(0.8, 0, 300)
    return x * 0.6


@lru_cache(None)
def Knock(freq=240):
    t = T(0.16)
    x = np.sin(2 * np.pi * np.cumsum(freq * (1 + 0.5 * np.exp(-t * 90))) / SR) * np.exp(-t * 34)
    x += 0.45 * np.sin(2 * np.pi * freq * 2.4 * t) * np.exp(-t * 60)
    x += Filter(Noise(0.16), "bandpass", (500, 2600)) * np.exp(-t * 110) * 0.8
    return np.tanh(x * 1.5) * 0.8


# --- Pitched instruments: (freq, seconds) -> samples ---
@lru_cache(None)
def Bass(freq, dur):
    x = Saw(freq, dur, 0.35) + 0.6 * Additive(freq, dur, [1])
    return np.tanh(x * 1.2) * Env(len(x), 0.004, 0.12, 0.7, 0.04) * 0.7


@lru_cache(None)
def Upright(freq, dur):
    dur += 0.12
    t = T(dur)
    x = Additive(freq, dur, [1, 0.5, 0.22, 0.12, 0.05]) * np.exp(-t * 3.4)
    x[:240] += Noise(1)[:240] * np.linspace(0.18, 0, 240)
    return x * Env(len(x), 0.005, 0, 1, 0.08) * 0.75


@lru_cache(None)
def Accordion(freq, dur):
    dur += 0.03
    x = sum(Square(freq * d, dur, 0.75, vibrato=0.004, vibratoRate=6, phase=p) for d, p in ((0.996, 0), (1.0, 1), (1.005, 2)))
    x += 0.4 * Square(freq * 2.003, dur, 0.6)
    x = Filter(x, "bandpass", (220, 5200), 1)
    return x * Env(len(x), 0.018, 0.05, 0.85, 0.035) * 0.27


@lru_cache(None)
def Rhodes(freq, dur):
    dur += 0.4
    t = T(dur)
    mod = np.sin(2 * np.pi * freq * 14 * t) * np.exp(-t * 14) * 0.25 + np.sin(2 * np.pi * freq * t) * np.exp(-t * 3) * 0.9
    return np.sin(2 * np.pi * freq * t + mod) * np.exp(-t * 1.7) * Env(len(t), 0.004, 0, 1, 0.3) * 0.42


@lru_cache(None)
def Pluck(freq, dur):
    dur += 0.1
    t = T(dur)
    x = Saw(freq, dur, 0.6) * np.exp(-t * 9) + 0.4 * Additive(freq, dur, [1, 0.3]) * np.exp(-t * 6)
    return x * Env(len(x), 0.003, 0, 1, 0.06) * 0.55


@lru_cache(None)
def Lead(freq, dur):
    x = Square(freq, dur, 0.8, vibrato=0.006) + 0.5 * Saw(freq * 1.006, dur, 0.8)
    return x * Env(len(x), 0.006, 0.1, 0.65, 0.05) * 0.32


@lru_cache(None)
def Stab(freq, dur):
    x = sum(Saw(freq * d, dur, 0.75, phase=i * 1.7) for i, d in enumerate((0.993, 1, 1.008)))
    return x * Env(len(x), 0.003, 0.16, 0.25, 0.05) * 0.3


@lru_cache(None)
def Clav(freq, dur):
    dur += 0.05
    t = T(dur)
    x = Additive(freq, dur, [1, 0.8, 0.7, 0.3, 0.5, 0.2, 0.3, 0.1, 0.2]) * np.exp(-t * 11)
    return np.tanh(x) * Env(len(x), 0.002, 0, 1, 0.03) * 0.5


@lru_cache(None)
def Voice(freq, dur):
    """An 'aah' made from a saw through three formants."""
    dur += 0.12
    src = Saw(freq, dur, 1.0, vibrato=0.022, vibratoRate=5.8)
    x = Filter(src, "bandpass", (620, 940), 1) * 1.2 + Filter(src, "bandpass", (1050, 1400), 1) * 0.9 + \
        Filter(src, "bandpass", (2500, 3300), 1) * 0.7 + src * 0.12
    return x * Env(len(x), 0.07, 0.1, 0.9, 0.13) * 0.62


@lru_cache(None)
def Strings(freq, dur):
    dur += 0.15
    x = sum(Saw(freq * d, dur, 0.5, vibrato=0.005, phase=i) for i, d in enumerate((0.995, 1, 1.006)))
    return Filter(x, "lowpass", 3200) * Env(len(x), 0.09, 0.1, 0.85, 0.16) * 0.24


@lru_cache(None)
def Beep(freq, dur):
    x = Square(freq, dur, 1.0)
    return x * Env(len(x), 0.002, 0, 1, 0.006) * 0.4


@lru_cache(None)
def Bell(freq, dur):
    dur += 0.7
    t = T(dur)
    return sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t * d) for r, a, d in
               ((1, 1, 4), (2, 0.5, 6), (3.01, 0.3, 8), (4.2, 0.2, 12))) * 0.35 * Env(len(t), 0.002, 0, 1, 0.1)


class Track:
    def __init__(self, bpm, beatsPerBar, bars):
        self.beat = 60 / bpm
        self.beatsPerBar = beatsPerBar
        self.bars = bars
        self.length = round(bars * beatsPerBar * self.beat * SR)
        self.buffers = {}

    def Add(self, bus, beat, samples, gain=1.0):
        buffer = self.buffers.setdefault(bus, np.zeros(self.length + SR * 4))
        start = round(beat * self.beat * SR)
        buffer[start:start + len(samples)] += samples * gain

    def Play(self, bus, instrument, beat, note, beats, gain=1.0):
        self.Add(bus, beat, instrument(Freq(note), round(beats * self.beat, 4)), gain)

    def Line(self, bus, instrument, startBeat, text, step=0.5, gain=1.0, transpose=0, gate=0.92):
        """'C5 - E5 . ' : a note, - holds the previous note, . is a rest. | is ignored."""
        tokens = [t for t in text.split() if t != "|"]
        i = 0
        while i < len(tokens):
            if tokens[i] in ".-":
                i += 1
                continue
            hold = 1
            while i + hold < len(tokens) and tokens[i + hold] == "-":
                hold += 1
            self.Play(bus, instrument, startBeat + i * step, Midi(tokens[i]) + transpose, hold * step * gate, gain)
            i += hold
        return len(tokens) * step

    def Drum(self, bus, startBeat, pattern, samples, step=0.25, gain=1.0):
        """'x...o...' : x is loud, o is soft."""
        for i, c in enumerate(pattern.replace(" ", "").replace("|", "")):
            if c in "xo":
                self.Add(bus, startBeat + i * step, samples, gain * (1 if c == "x" else 0.45))

    def Echo(self, bus, beats, feedback, mix, repeats=4):
        source = self.buffers[bus].copy()
        for i in range(1, repeats + 1):
            shift = round(beats * i * self.beat * SR)
            if shift < len(source):
                self.buffers[bus][shift:] += source[:len(source) - shift] * mix * feedback ** (i - 1)

    def Room(self, bus, mix, decay=0.5):
        t = T(decay)
        impulse = Filter(Noise(decay) * np.exp(-t * 6 / decay), "lowpass", 4500)
        impulse /= np.sqrt(np.sum(impulse ** 2))
        n = len(self.buffers[bus])
        size = 1 << (n + len(impulse)).bit_length()
        wet = np.fft.irfft(np.fft.rfft(self.buffers[bus], size) * np.fft.rfft(impulse, size), size)[:n]
        self.buffers[bus] += wet * mix

    def Duck(self, bus, depth=0.6):
        """Sidechain pumping on every beat."""
        n = len(self.buffers[bus])
        phase = (np.arange(n) / SR / self.beat) % 1
        self.buffers[bus] *= 1 - depth * np.exp(-phase * 5)

    def Mix(self, gains, loudness=0.17):
        out = np.zeros(self.length)
        for bus, buffer in self.buffers.items():
            buffer = buffer * gains.get(bus, 1.0)
            folded = buffer[:self.length].copy()
            tail = buffer[self.length:]
            folded[:len(tail)] += tail     # Decays carry over the loop point
            out += folded
        out = Filter(np.concatenate([out[-2000:], out]), "highpass", 32)[2000:]
        return Master(out, loudness)


def Master(x, loudness=0.17):
    x = x * (loudness / np.sqrt(np.mean(x ** 2)))
    return np.tanh(x * 1.15) / 1.15 * 0.98


def Save(path, x):
    data = (np.clip(x, -1, 1) * 32000).astype("<i2")
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(data.tobytes())
    print(f"{path}  {len(x) / SR:.1f}s  peak {np.abs(x).max():.2f}")
