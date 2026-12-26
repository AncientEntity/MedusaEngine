"""Synthesises all music and sound into game/leadthemhome/audio/. Only needed when changing the audio (needs numpy, which the game
itself doesn't): python game/leadthemhome/tools/makeaudio.py, from the repo root.

The music is one 3/4 piece in D minor split into stems. Every stem's length is a whole number of the same bars, so
MusicSystem can start them together, leave them looping, and fade each one in or out with what's happening.
"""
import wave

import numpy as np

RATE = 22050
BEAT = 60 / 96
BAR = BEAT * 3
rng = np.random.default_rng(5)
NOTES = {"C": 0, "C#": 1, "D": 2, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def Freq(note, shift=0):
    return 440 * 2 ** ((NOTES[note[:-1]] + 12 * (int(note[-1]) + 1) + shift - 69) / 12)


def Time(seconds):
    return np.arange(int(seconds * RATE)) / RATE


def Env(t, attack, release):
    return np.clip(t / attack, 0, 1) * np.clip((t[-1] - t) / release, 0, 1)


def Filter(signal, low=None, high=None):
    """Keeps low..high Hz. Done on the whole buffer, so a loop still loops."""
    spectrum, freqs = np.fft.rfft(signal), np.fft.rfftfreq(len(signal), 1 / RATE)
    gain = np.ones_like(freqs)
    if high:
        gain /= 1 + (freqs / high) ** 4
    if low:
        gain *= 1 - 1 / (1 + (freqs / low) ** 4)
    return np.fft.irfft(spectrum * gain, len(signal))


def Reverb(signal, seconds=2.0, wet=0.35, loop=True):
    if not loop:
        signal = np.concatenate([signal, np.zeros(int(seconds * RATE))])
    n = len(signal)
    t = np.arange(min(n, int(seconds * RATE))) / RATE
    impulse = np.zeros(n)
    impulse[:len(t)] = rng.normal(size=len(t)) * np.exp(-t * 5 / seconds)
    impulse /= np.sqrt((impulse ** 2).sum())
    impulse = Filter(impulse, high=3500)
    return signal + wet * np.fft.irfft(np.fft.rfft(signal) * np.fft.rfft(impulse), n)


def Save(name, signal, peak=0.85):
    signal = signal / np.abs(signal).max() * peak
    with wave.open(f"game/leadthemhome/audio/{name}.wav", "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((signal * 32767).astype("<i2").tobytes())


class Loop:
    def __init__(self, bars):
        self.data = np.zeros(int(round(bars * BAR * RATE)))

    def Add(self, start, sound, volume=1.0):
        """Wraps past the end, so tails carry over the loop point."""
        index = (int(start * RATE) + np.arange(len(sound))) % len(self.data)
        np.add.at(self.data, index, sound * volume)


# ---------------------------------------------------------------- instruments
def Concertina(freq, length):
    t = Time(length)
    vibrato = 1 + 0.004 * np.sin(t * 5.2 * np.pi * 2) * np.clip(t * 2, 0, 1)
    out = np.zeros_like(t)
    for detune in (0.996, 1.004):
        phase = np.cumsum(freq * detune * vibrato) / RATE * np.pi * 2
        for k in range(1, 8):
            out += np.sin(phase * k) / k ** (1.1 if k % 2 else 1.7)
    return out * Env(t, 0.06, 0.12) * 0.3


def Bell(freq, length=1.8):
    t = Time(length)
    out = sum(a * np.sin(np.pi * 2 * freq * r * t) * np.exp(-t * d) for r, a, d in
              ((1, 1, 2.4), (2.0, 0.5, 3.5), (3.01, 0.28, 5), (4.2, 0.18, 8), (5.4, 0.1, 11)))
    return out * np.clip(t / 0.004, 0, 1) * np.clip((length - t) / 0.1, 0, 1) * 0.5


def Pad(freq, length):
    t = Time(length)
    out = np.zeros_like(t)
    for detune in (0.994, 1.0, 1.007):
        for k in range(1, 6):
            out += np.sin(np.pi * 2 * freq * detune * k * t + rng.uniform(0, 6)) / k ** 1.8
    return out * Env(t, 0.5, 0.7) * 0.16


def Bass(freq, length):
    t = Time(length)
    return (np.sin(np.pi * 2 * freq * t) + 0.35 * np.sin(np.pi * 4 * freq * t) + 0.1 * np.sin(np.pi * 6 * freq * t)) \
        * np.exp(-t * 1.6) * Env(t, 0.012, 0.1)


def Pluck(freq, length=1.2):
    t = Time(length)
    return sum(np.sin(np.pi * 2 * freq * k * t) * np.exp(-t * (3 + k * 2.2)) / k for k in range(1, 7)) \
        * Env(t, 0.003, 0.1) * 0.5


def Noise(seconds, low=None, high=None):
    out = Filter(rng.normal(size=int(seconds * RATE)), low, high)
    return out / np.abs(out).max()


def Drum(freq=70, length=0.5, drop=50):
    t = Time(length)
    return np.sin(np.pi * 2 * np.cumsum(freq + drop * np.exp(-t * 30)) / RATE) * np.exp(-t * 9)


# ---------------------------------------------------------------- the tune
CHORDS = {"Dm": ("D", "F", "A"), "C": ("C", "E", "G"), "F": ("F", "A", "C"), "Am": ("A", "C", "E"), "A": ("A", "C#", "E"),
          "Bb": ("A#", "D", "F"), "Gm": ("G", "A#", "D"), "D": ("D", "F#", "A"), "G": ("G", "B", "D"),
          "Bm": ("B", "D", "F#"), "Em": ("E", "G", "B")}
MINOR = "Dm Dm C C Dm F Am A Bb F C Dm Gm Dm A Dm".split()
MELODY = """A4 1 D5 1 E5 1|F5 2 E5 1|E5 1 C5 1 G4 1|C5 3|D5 1 A4 1 D5 1|F5 1 G5 1 A5 1|G5 1 E5 2|C#5 3|
D5 1 F5 1 A#5 1|A5 2 F5 1|G5 1 E5 1 C5 1|D5 2 A4 1|A#4 1 D5 1 G5 1|F5 1.5 E5 0.5 D5 1|E5 1 C#5 1 A4 1|D5 3"""
MAJOR = "D D G D Bm G A A D F# G D Em A D D".replace("F#", "Bm").split()
HOMEWARD = """A4 1 D5 1 E5 1|F#5 2 E5 1|D5 1 B4 1 D5 1|A4 3|B4 1 D5 1 F#5 1|G5 2 F#5 1|E5 1 C#5 1 A4 1|E5 3|
F#5 1 A5 1 F#5 1|D5 2 B4 1|B4 1 D5 1 G5 1|F#5 2 D5 1|E5 1 G5 1 E5 1|C#5 1 E5 1 A4 1|D5 3|D5 3"""


def Tune(loop, text, instrument, start=0.0, shift=0, volume=1.0, legato=0.96):
    when = start
    for bar in text.replace("\n", "").split("|"):
        parts = bar.split()
        for note, beats in zip(parts[::2], parts[1::2]):
            length = float(beats) * BEAT
            sound = instrument(Freq(note, shift)) if instrument in (Bell, Pluck) else instrument(Freq(note, shift), length * legato)
            loop.Add(when, sound, volume)
            when += length


def Backing(loop, chords, pads=1.0, picks=0.5):
    for bar, chord in enumerate(chords):
        notes = CHORDS[chord]
        for i, note in enumerate(notes):
            loop.Add(bar * BAR, Pad(Freq(note + "3"), BAR * 1.25), pads)
        loop.Add(bar * BAR, Bass(Freq(notes[0] + "2"), BAR * 0.95), 0.6)
        for beat, note in ((0.5, 0), (1, 1), (1.5, 2), (2, 1), (2.5, 2)):
            loop.Add(bar * BAR + beat * BEAT, Pluck(Freq(notes[note] + "4")), picks * (0.24 if beat % 1 else 0.34))


def Music():
    base = Loop(16)
    Backing(base, MINOR)
    Save("music_base", Filter(Reverb(base.data, 2.5, 0.5), high=5000), 0.7)

    melody = Loop(32)
    Tune(melody, MELODY, Concertina, volume=0.9)
    Tune(melody, MELODY, Bell, start=16 * BAR, shift=12, volume=0.5)
    Tune(melody, MELODY, Concertina, start=16 * BAR, shift=-12, volume=0.55)
    Save("music_melody", Filter(Reverb(melody.data, 2.5, 0.55), high=6000), 0.6)

    drums = Loop(8)
    for bar in range(8):
        drums.Add(bar * BAR, Drum(62, 0.7), 1.0)
        for beat in (1, 2):
            drums.Add((bar * 3 + beat) * BEAT, Drum(120, 0.25, 30), 0.35)
            drums.Add((bar * 3 + beat) * BEAT, Noise(0.12, 1500) * np.exp(-Time(0.12) * 40), 0.16)
        for eighth in range(6):
            drums.Add((bar * 3 + eighth / 2) * BEAT, Noise(0.05, 4500) * np.exp(-Time(0.05) * 90), 0.10)
        if bar % 4 == 3:
            for i in range(4):
                drums.Add((bar * 3 + 2 + i / 4) * BEAT, Drum(100 - i * 10, 0.25), 0.4)
    Save("music_drums", Reverb(drums.data, 1.0, 0.3), 0.7)

    danger = Loop(16)
    for bar, chord in enumerate(MINOR):
        root = CHORDS[chord][0]
        for eighth in range(6):
            t = Time(BEAT * 0.45)
            phase = np.pi * 2 * Freq(root + "2") * t
            saw = sum(np.sin(phase * k) / k for k in range(1, 10)) * np.exp(-t * 7) * Env(t, 0.006, 0.05)
            danger.Add((bar * 3 + eighth / 2) * BEAT, saw, 0.9 if eighth in (0, 3) else 0.5)
        if bar % 2 == 0:
            danger.Add(bar * BAR, Pad(Freq("G#4"), BAR * 1.6) + Pad(Freq("A4"), BAR * 1.6), 0.28)
    Save("music_danger", Filter(Reverb(danger.data, 1.5, 0.4), high=2800), 0.65)

    dawn = Loop(16)
    Backing(dawn, MAJOR, picks=0.9)
    Tune(dawn, HOMEWARD, Concertina, volume=0.55)
    Tune(dawn, HOMEWARD, Bell, shift=12, volume=0.2)
    Save("music_dawn", Filter(Reverb(dawn.data, 2.5, 0.5), high=6000), 0.7)


# ---------------------------------------------------------------- sound effects
def Sweep(start, end, seconds, shape=1.0):
    t = Time(seconds)
    return np.sin(np.pi * 2 * np.cumsum(start + (end - start) * (t / seconds) ** shape) / RATE)


def Mix(length, *parts):
    out = np.zeros(int(length * RATE))
    for start, sound in parts:
        i = int(start * RATE)
        sound = sound[:len(out) - i]
        out[i:i + len(sound)] += sound
    return out


def Effects():
    # Ambience loops
    t = Time(12)
    sea = Noise(12, 60, 500) * (0.55 + 0.45 * np.sin(np.pi * 2 * t / 6)) + \
        0.5 * Noise(12, 700, 2500) * np.clip(np.sin(np.pi * 2 * t / 6 - 0.8), 0, 1) ** 2
    Save("sea", sea, 0.5)
    Save("rain", Noise(8, 900, 6000) + 0.5 * Noise(8, 80, 400) * (0.6 + 0.4 * np.sin(np.pi * 2 * Time(8) / 4)), 0.5)
    burn = Noise(2, 500, 4000) * (0.6 + 0.4 * np.abs(Noise(2, None, 30))) + 0.25 * np.sin(np.pi * 2 * 110 * Time(2))
    crackle = np.zeros(2 * RATE)
    for i in rng.integers(0, 2 * RATE - 400, 60):
        crackle[i:i + 300] += rng.normal(size=300) * np.exp(-np.arange(300) / 50) * rng.uniform(0.3, 1.2)
    Save("burn", burn + Filter(crackle, 800), 0.6)

    for i, root in enumerate(("D5", "F5", "A5", "D6")):  # One per convoy step
        Save(f"dock_{i}", Reverb(Mix(1.6, (0, Bell(Freq(root))), (0.09, Bell(Freq(root, 7)) * 0.8)), 1, 0.3, False)[:int(1.9 * RATE)], 0.6)
    crack = lambda n: Noise(0.07, 300, 5000) * np.exp(-Time(0.07) * 45) * n
    Save("wreck", Mix(1.3, (0, Drum(60, 0.6, 90)), (0, Noise(0.5, 100, 2500) * np.exp(-Time(0.5) * 9)), (0.08, crack(1)), (0.17, crack(0.8)),
                      (0.29, crack(0.9)), (0.3, Noise(1, 200, 1500) * Env(Time(1), 0.2, 0.7) * 0.5)), 0.85)
    Save("hiss", Noise(0.7, 1200, 7000) * np.exp(-Time(0.7) * 5) + 0.6 * Sweep(700, 90, 0.7, 0.5) * np.exp(-Time(0.7) * 6), 0.6)
    growl = Sweep(95, 60, 0.9) * (1 + 0.7 * np.sin(np.pi * 2 * 23 * Time(0.9)))
    Save("groan", Filter(np.tanh(growl * 3), high=700) * Env(Time(0.9), 0.15, 0.4), 0.5)
    Save("grab", Mix(0.6, (0, Noise(0.4, 200, 1800) * np.exp(-Time(0.4) * 8)), (0.02, np.tanh(3 * Sweep(160, 70, 0.4)) * Env(Time(0.4), 0.01, 0.2) * 0.5)), 0.7)
    flutter = Noise(0.6, 600, 3500) * np.clip(np.sin(np.pi * 2 * 19 * Time(0.6)), 0, 1) * Env(Time(0.6), 0.05, 0.3)
    Save("moth", flutter + 0.25 * Sweep(1400, 2100, 0.6) * Env(Time(0.6), 0.05, 0.3), 0.45)
    Save("hurt", Mix(1.4, (0, Drum(80, 0.5, 120)), *[(rng.uniform(0, 0.25), Bell(rng.uniform(2200, 5200), 0.5) * rng.uniform(0.2, 0.6))
                                                     for i in range(14)], (0, Noise(0.25, 2500) * np.exp(-Time(0.25) * 18))), 0.8)
    song = np.zeros(int(4 * RATE))
    for start, a, b in ((0, "A5", "D6"), (1.1, "D6", "C6"), (2.0, "C6", "G#5"), (2.8, "G#5", "A5")):
        t = Time(1.2)
        f = Freq(a) + (Freq(b) - Freq(a)) * np.clip(t / 0.5, 0, 1)
        phase = np.pi * 2 * np.cumsum(f * (1 + 0.008 * np.sin(np.pi * 2 * 5.5 * t))) / RATE
        voice = (np.sin(phase) + 0.25 * np.sin(phase * 2)) * Env(t, 0.25, 0.4)
        i = int(start * RATE)
        song[i:i + len(voice)] += voice
    Save("song", Reverb(song, 2, 0.8, False), 0.4)
    rumble = Noise(3.5, 25, 220) * np.exp(-Time(3.5) * 1.3) + 0.6 * Noise(3.5, 200, 3000) * np.exp(-Time(3.5) * 9)
    Save("thunder", rumble * (0.7 + 0.3 * np.sin(np.pi * 2 * 5 * Time(3.5))), 0.9)
    Save("hover", Pluck(Freq("A5"), 0.12), 0.25)
    Save("click", Mix(0.35, (0, Pluck(Freq("D5"), 0.3)), (0.05, Pluck(Freq("A5"), 0.3))), 0.5)
    t = Time(2.8)
    horn = sum(np.sin(np.pi * 2 * f * k * t) / k ** 1.2 for f in (Freq("D2"), Freq("A2"), Freq("D2") * 1.006) for k in range(1, 9))
    Save("horn", Reverb(Filter(np.tanh(horn), high=900) * Env(t, 0.25, 0.7), 2.5, 0.6, False), 0.75)
    Save("bell", Reverb(Mix(2.6, (0, Bell(Freq("D4"), 2.5)), (0, Bell(Freq("D3"), 2.5) * 0.8), (0.5, Bell(Freq("D4"), 2) * 0.6)), 2, 0.5, False), 0.8)
    Save("flare", Mix(1.1, (0, Noise(0.9, 900, 6000) * Env(Time(0.9), 0.02, 0.8)), (0, Sweep(300, 1500, 0.35) * Env(Time(0.35), 0.01, 0.2) * 0.4)), 0.55)
    Save("dawn", Reverb(Mix(3, *[(i * 0.16, Bell(Freq(n), 2.2) * 0.6) for i, n in enumerate(("D4", "F#4", "A4", "D5", "F#5", "A5"))]), 2, 0.5, False), 0.7)
    Save("lose", Reverb(Mix(4, *[(i * 0.55, Concertina(Freq(n), 0.6 if i < 3 else 1.9)) for i, n in enumerate(("A4", "F4", "E4", "D4"))],
                            (1.65, Bass(Freq("D2"), 2))), 2.5, 0.6, False), 0.7)
    Save("upgrade", Reverb(Mix(1.6, (0, Pluck(Freq("D5"))), (0.09, Pluck(Freq("A5"))), (0.18, Bell(Freq("D6"), 1.3) * 0.6)), 1, 0.4, False), 0.6)
    t = Time(3.2)
    roar = np.tanh(4 * Sweep(75, 32, 3.2, 0.6) * (1 + 0.8 * np.sin(np.pi * 2 * 17 * t + 3 * np.sin(np.pi * 2 * 3 * t)))) + Noise(3.2, 40, 500) * 0.9
    Save("roar", Reverb(Filter(roar, high=900) * Env(t, 0.2, 1.5), 2, 0.5, False), 0.95)
    Save("shriek", Filter(np.tanh(3 * Sweep(1300, 380, 0.8, 0.4) * (1 + np.sin(np.pi * 2 * 61 * Time(0.8)))), 200, 3500) * Env(Time(0.8), 0.01, 0.6), 0.55)
    Save("empty", Filter(Sweep(420, 180, 0.25), high=1500) * Env(Time(0.25), 0.01, 0.15), 0.35)
    Save("type", Noise(0.03, 1200, 5000) * np.exp(-Time(0.03) * 130), 0.18)


if __name__ == "__main__":
    Music()
    Effects()
