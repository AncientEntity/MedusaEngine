"""Builds every sound effect. Run from the repo root: python game/noisecomplaint/tools/make_sfx.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from synth import *

OUT = Path(__file__).resolve().parents[1] / "audio" / "sfx"


def Pad(*parts):
    """Mixes (start seconds, samples, gain) parts."""
    n = max(int(s * SR) + len(x) for s, x, _ in parts)
    out = np.zeros(n)
    for s, x, g in parts:
        i = int(s * SR)
        out[i:i + len(x)] += x * g
    return out


def Sweep(f0, f1, dur, curve=1.0):
    t = T(dur)
    f = f0 + (f1 - f0) * (t / dur) ** curve
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def Thwack(dur=0.12, low=150):
    t = T(dur)
    return Filter(Noise(dur), "bandpass", (300, 3500)) * np.exp(-t * 45) * 1.1 + \
        np.sin(2 * np.pi * np.cumsum(low * (1 + np.exp(-t * 50))) / SR) * np.exp(-t * 24)


def Marimba(freq, dur=0.35):
    t = T(dur)
    return np.sin(2 * np.pi * freq * t) * np.exp(-t * 11) + 0.35 * np.sin(2 * np.pi * freq * 3.9 * t) * np.exp(-t * 28)


def Decay(x, k):
    return x * np.exp(-T(len(x) / SR)[:len(x)] * k)


def Build():
    s = {}
    # Hits climb a pentatonic scale that fits every track, so combos play a tune.
    for i, note in enumerate(["A3", "C4", "D4", "E4", "G4", "A4", "C5", "D5"]):
        s[f"punch{i}"] = Pad((0, Thwack(), 0.9), (0, Marimba(Freq(note)), 0.55))
        s[f"kick{i}"] = Pad((0, Kick(1.0, 0.25, 55), 0.8), (0, Thwack(0.16, 95), 0.8), (0, Marimba(Freq(note) / 2, 0.45), 0.6))
    s["blocked"] = Pad((0, Thwack(0.08, 260), 0.5), (0, Anvil(420, 0.16), 0.5))
    s["miss"] = Decay(Filter(Sweep(210, 90, 0.2) + 0.5 * Noise(0.2), "lowpass", 700), 12)
    s["whiff"] = Filter(Noise(0.13), "bandpass", (900, 3500)) * np.sin(np.pi * T(0.13) / 0.13) * 0.5
    s["parry"] = Pad((0, Bell(Freq("E6"), 0.25), 0.9), (0, Bell(Freq("A6"), 0.25), 0.7), (0, Anvil(1320, 0.25), 0.6), (0, Snare(300, 0.08), 0.5))
    s["evade"] = Filter(Noise(0.2), "bandpass", (1200, 5000)) * np.sin(np.pi * T(0.2) / 0.2) ** 2 * 0.6 + Decay(Sweep(500, 1300, 0.2), 9) * 0.25
    s["guard"] = Pad((0, Thwack(0.1, 120), 0.8), (0, Knock(170), 0.5))
    s["hurt"] = Pad((0, Kick(1.4, 0.3, 40), 1.0), (0, Filter(Decay(Noise(0.25), 14), "lowpass", 2200), 0.9), (0.02, Decay(Sweep(420, 130, 0.25), 9), 0.5))
    s["counter"] = Pad((0, Kick(1.4, 0.3, 50), 1.0), (0, Snare(180, 0.2), 0.8), (0, Bell(Freq("C6"), 0.2), 0.6), (0.06, Bell(Freq("E6"), 0.3), 0.6))
    s["step"] = Decay(Filter(Noise(0.07), "lowpass", 900), 50) * 1.2
    s["hop"] = Decay(Sweep(260, 560, 0.14), 14) * 0.6
    riffs = {"doorbell": "E5 C5", "stomp": "C5 E5 G5", "drop": "A4 E5 A5", "demolition": "A3 A4 E5 A5", "lullaby": "E5 G5 B5 D6"}
    for name, notes in riffs.items():
        parts = [(0, Kick(1.6, 0.5, 38), 1.0), (0, Snare(140, 0.3), 0.7)]
        for i, note in enumerate(notes.split()):
            parts.append((i * (0.16 if name == "doorbell" else 0.05), Bell(Freq(note), 0.5), 0.8))
            parts.append((i * (0.16 if name == "doorbell" else 0.05), Stab(Freq(note) / 2, 0.4), 0.8))
        s["riff_" + name] = Pad(*parts)
    s["superready"] = Pad(*[(i * 0.06, Lead(Freq(n), 0.16), 0.7) for i, n in enumerate(["A4", "C5", "E5", "A5"])])
    s["superstart"] = Pad((0, Decay(Sweep(900, 60, 0.9, 0.5), 3), 0.8), (0, Kick(1.6, 0.6, 32), 1.0))
    s["knock"] = Pad((0, Knock(180), 1.0), (0, Kick(1.0, 0.2, 60), 0.6))
    s["bigknock"] = Pad((0, Knock(130), 1.0), (0, Kick(1.8, 0.6, 32), 1.0), (0, Snare(120, 0.35), 0.6), (0, Stab(Freq("A2"), 0.6), 0.9))
    s["count"] = Knock(520) * 0.8
    s["countgo"] = Pad((0, Knock(780), 0.9), (0, Bell(Freq("A5"), 0.3), 0.6))
    s["dizzy"] = Pad(*[(i * 0.07, Marimba(Freq(n), 0.2), 0.5) for i, n in enumerate(["E6", "C6", "A5", "E6", "C6", "A5"])])
    # Power cut: the music winds down like a record with a finger on it.
    t = T(1.1)
    wind = np.sin(2 * np.pi * np.cumsum(330 * np.exp(-t * 2.4)) / SR)
    s["powerdown"] = Pad((0, Filter(Decay(Noise(0.3), 9), "bandpass", (700, 4000)) * np.sin(2 * np.pi * 21 * T(0.3)), 0.9),
                         (0, (np.tanh(wind * 3) * 0.4 + 0.2 * Filter(Noise(1.1), "lowpass", 500)) * np.exp(-t * 1.6), 0.9), (0.02, Kick(1.5, 0.6, 34), 1.0))
    t = T(2.6)
    chirp = np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 27 * t) > 0) * ((t % 0.85) < 0.3)
    s["crickets"] = Filter(chirp, "bandpass", (3500, 5500)) * 0.35
    s["move"] = Decay(Sweep(620, 620, 0.05), 45) * 0.6
    s["ok"] = Pad((0, Marimba(Freq("E5"), 0.15), 0.6), (0.06, Marimba(Freq("A5"), 0.25), 0.7))
    s["back"] = Pad((0, Marimba(Freq("A4"), 0.12), 0.6), (0.06, Marimba(Freq("E4"), 0.2), 0.7))
    s["blip"] = Decay(Square(420, 0.035), 40) * 0.4
    s["win"] = Pad(*[(at, Accordion(Freq(n), d), 1.0) for at, n, d in
                     ((0, "C5", 0.12), (0.14, "E5", 0.12), (0.28, "G5", 0.12), (0.42, "C6", 0.6), (0.42, "E5", 0.6), (0.42, "G5", 0.6))])
    s["lose"] = Pad(*[(at, Lead(Freq(n), d), 1.0) for at, n, d in ((0, "E4", 0.25), (0.28, "D#4", 0.25), (0.56, "D4", 0.25), (0.84, "C#4", 0.8))])
    s["unlock"] = Pad(*[(i * 0.08, Bell(Freq(n), 0.3), 0.7) for i, n in enumerate(["C5", "E5", "G5", "B5", "D6"])])
    s["stamp"] = Pad((0, Thwack(0.15, 80), 1.0), (0, Kick(0.8, 0.25, 50), 0.8))
    # Every neighbour's attacks are an instrument in their own track.
    s["atk_pillow"] = Pad((0, Filter(Decay(Noise(0.2), 16), "lowpass", 900), 1.3), (0, Kick(0.5, 0.2, 70), 0.6))
    s["atk_gertrude"] = Pad(*[(0, Accordion(Freq(n), 0.2), 0.9) for n in ("G4", "C5", "E5")], (0, Thwack(0.1, 130), 0.6))
    s["atk_kevin"] = Pad((0, Decay(np.sign(Sweep(1500, 110, 0.24, 0.4)), 11), 0.45), (0, Kick(1.6, 0.25, 45), 0.8))
    s["atk_bill"] = Pad((0, Anvil(620, 0.4), 1.0), (0, Kick(1.2, 0.25, 48), 0.9))
    s["atk_vibrato"] = Pad((0, Voice(Freq("A5"), 0.22), 0.9), (0, Voice(Freq("E5"), 0.22), 0.6), (0, Tom(80, 0.25), 0.7))
    ring = Bell(Freq("D6"), 0.05)[:int(0.06 * SR)]
    s["atk_clock"] = Pad(*[(i * 0.045, ring, 0.8) for i in range(6)], (0, Kick(1.2, 0.2, 60), 0.7))
    s["slam"] = Pad((0, Kick(1.8, 0.6, 30), 1.1), (0, Filter(Decay(Noise(0.4), 9), "lowpass", 1500), 1.0))
    s["warn"] = Pad((0, Beep(Freq("A5"), 0.06), 0.6), (0.08, Beep(Freq("A5"), 0.06), 0.6))
    s["snooze"] = Pad((0, Beep(Freq("A6"), 0.09), 0.5), (0.18, Beep(Freq("A6"), 0.09), 0.5), (0.36, Decay(Sweep(900, 200, 0.5), 4), 0.6))
    return s


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    loud = {"step": 0.25, "move": 0.3, "blip": 0.25, "hop": 0.35, "evade": 0.4, "crickets": 0.25, "whiff": 0.3, "count": 0.6, "warn": 0.4}
    for name, x in Build().items():
        n = min(200, len(x))
        x = x.copy()
        x[-n:] *= np.linspace(1, 0, n)
        Save(OUT / f"{name}.wav", x / np.abs(x).max() * loud.get(name, 0.8))
