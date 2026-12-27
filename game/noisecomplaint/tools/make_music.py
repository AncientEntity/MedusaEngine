"""Builds every music loop. Run from the repo root: python game/noisecomplaint/tools/make_music.py [name ...]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from synth import *

OUT = Path(__file__).resolve().parents[1] / "audio" / "music"


def Chord(track, bus, instrument, beat, notes, beats, gain):
    for i, note in enumerate(notes.split()):
        track.Play(bus, instrument, beat, note, beats, gain)


def Menu():
    """3 AM: sleepy electric piano, a ticking clock, and somebody else's bass coming through the ceiling."""
    t = Track(84, 4, 16)
    chords = ["D3 F3 A3 C4 E4", "G2 F3 A3 B3 E4", "C3 E3 G3 B3 D4", "A2 E3 G3 C4 E4"]
    basses = ["D2", "G1", "C2", "A1"]
    melody = [
        ". . A4 - C5 - E5 - | D5 - - C5 A4 - - - | . . G4 - B4 - D5 - | C5 - - - . . . . |"
        "  . . A4 - C5 - F5 - | E5 - D5 - B4 - - - | G4 - A4 - C5 - B4 - | A4 - - - . . . . ",
        ". . F5 - E5 - C5 - | D5 - - - B4 - G4 - | E5 - - D5 C5 - G4 - | A4 - - - . . E4 G4 |"
        "  A4 - C5 - D5 - E5 - | F5 - - E5 D5 - B4 - | C5 - - - G4 - - - | . . . . . . . . "]
    for bar in range(16):
        b, c = bar * 4, bar % 4
        Chord(t, "keys", Rhodes, b, chords[c], 1.8, 0.5)
        Chord(t, "keys", Rhodes, b + 2.6, chords[c], 1.0, 0.3)
        t.Play("bass", Upright, b, basses[c], 1.4, 0.95)
        t.Play("bass", Upright, b + 2, basses[c], 0.6, 0.6)
        t.Play("bass", Upright, b + 2.66, Midi(basses[c]) + 7, 0.9, 0.7)
        t.Drum("drums", b, "x...o...x...o...", Tick(1700), gain=0.35)
        t.Drum("drums", b, "x.....o...x.....", Kick(0.4), gain=0.5)
        t.Drum("drums", b, "....x.......x...", Snare(170, 0.14, 0.6), gain=0.3)
        for i in range(4):
            t.Add("drums", b + i, Hat(0.04), 0.35)
            t.Add("drums", b + i + 0.66, Hat(0.03), 0.2)
        if bar % 8 >= 4:
            t.Drum("neighbour", b, "x...x...x...x...", Kick(0.7), gain=1.0)
            t.Line("neighbour", Bass, b, ". A1 . A1 . A1 . C2", 0.5, 0.9)
    for i, line in enumerate(melody):
        t.Line("melody", Bell, i * 32, line, 0.5, 0.42)
    t.buffers["neighbour"] = Filter(t.buffers["neighbour"], "lowpass", 170, 4)
    t.Echo("melody", 1.5, 0.45, 0.35)
    t.Room("keys", 0.25, 0.7)
    return t.Mix({"keys": 0.8, "neighbour": 0.7}, 0.12)


def Practice():
    """Sparring with a pillow. A light, very countable groove."""
    t = Track(96, 4, 16)
    prog = [("A1", "A3 C4 E4 G4"), ("F1", "A3 C4 E4 F4"), ("C2", "G3 C4 E4 G4"), ("G1", "G3 B3 D4 F4")]
    tune = "A4 - . C5 - . E5 - | D5 - C5 - A4 - - - | G4 - . A4 - . C5 - | B4 - - - G4 - - - |" \
           " A4 - . C5 - . E5 - | G5 - E5 - D5 - C5 - | E5 - D5 - C5 - D5 - | B4 - - - . . . . "
    for bar in range(16):
        b = bar * 4
        root, chord = prog[bar % 4]
        t.Line("bass", Bass, b, f"{root} . . {root} . {root} . .", 0.5, 0.8)
        Chord(t, "keys", Rhodes, b + 0.5, chord, 0.4, 0.4)
        Chord(t, "keys", Rhodes, b + 2.5, chord, 0.9, 0.4)
        t.Drum("drums", b, "x.......x.x.....", Kick(), gain=0.9)
        t.Drum("drums", b, "....x.......x...", Snare(), gain=0.6)
        t.Drum("drums", b, "x.o.x.o.x.o.x.oo", Hat(), gain=0.5)
        t.Drum("drums", b, "x...x...x...x...", Knock(420), gain=0.35)
    t.Line("lead", Pluck, 0, tune, 0.5, 0.7)
    t.Line("lead", Pluck, 32, tune, 0.5, 0.6, 12)
    t.Echo("lead", 0.75, 0.4, 0.3)
    return t.Mix({}, 0.14)


def Polka():
    """Flat 2B. Gertrude's radiogram, at a volume for people who are not Gertrude."""
    t = Track(112, 4, 24)
    G, C, F = ("G2", "D2", "G4 B4 D5 F5"), ("C3", "G2", "G4 C5 E5"), ("F2", "C3", "A4 C5 F5")
    D, A = ("D3", "A2", "F4 A4 D5"), ("A2", "E2", "E4 A4 C5")
    prog = [C, C, G, G, G, G, C, C, F, F, C, C, G, G, C, G, C, C, G, G, F, C, G, C]
    a = "E5 G5 E5 C5 G4 C5 E5 G5 | A5 G5 F#5 G5 E5 - . . | D5 F5 D5 B4 G4 B4 D5 F5 | G5 F5 E5 F5 D5 - . . |" \
        " B4 D5 B4 G4 F5 E5 D5 B4 | G5 - D5 - F5 - B4 - | C5 E5 G5 C6 B5 A5 G5 F5 | E5 - G5 - C5 - . . "
    b = "A5 - A5 - C6 - A5 - | F5 A5 G5 F5 A4 C5 F5 A5 | G5 - G5 - E5 - C5 - | E5 G5 F5 E5 G4 C5 E5 G5 |" \
        " F5 - D5 - B4 - G4 - | A5 G5 F5 D5 B4 D5 F5 G5 | E5 D5 C5 B4 C5 E5 G5 C6 | B5 - G5 - G5 A5 B5 . "
    c = "C6 - G5 - E5 F5 G5 - | C6 B5 A5 G5 E5 - . . | B5 - G5 - D5 E5 F5 - | B5 A5 G5 F5 D5 - . . |" \
        " A5 C6 A5 F5 C5 F5 A5 C6 | G5 C6 G5 E5 C5 E5 G5 E5 | D5 G5 F5 E5 D5 B4 A4 B4 | C5 - G5 - C6 - . . "
    for bar, (root, fifth, chord) in enumerate(prog):
        s = bar * 4
        for i, note in enumerate((root, fifth, root, fifth)):
            t.Play("bass", Upright, s + i, Midi(note) - (12 if i % 2 == 0 else 0) if note in ("C3", "D3") else note, 0.5, 0.95)
            Chord(t, "pah", Accordion, s + i + 0.5, chord, 0.26, 0.42)
        t.Drum("drums", s, "x...x...x...x...", Kick(0.7), gain=0.7)
        t.Drum("drums", s, "..x...x...x...x." if bar % 8 != 7 else "..x...x.x.x.xxxx", Snare(210, 0.12), gain=0.45)
        if bar % 8 == 0:
            t.Add("drums", s, Hat(0.6, 5000), 0.8)
    t.Line("lead", Accordion, 0, a, 0.5, 0.95)
    t.Line("lead", Accordion, 32, b, 0.5, 0.95)
    t.Line("lead", Accordion, 64, c, 0.5, 0.95)
    t.Line("clarinet", Lead, 64, c, 0.5, 0.28, -12)
    t.Line("clarinet", Lead, 32, b, 0.5, 0.2, -12)
    t.Room("lead", 0.18)
    return t.Mix({"lead": 1.1, "pah": 0.8, "bass": 1.1})


def Techno():
    """Flat 3C. DJ Kevin has one plugin and is not afraid to use it."""
    t = Track(126, 4, 32)
    roots = ["A1", "A1", "F1", "G1"]
    stabs = ["A3 C4 E4", "A3 C4 E4", "F3 A3 C4", "G3 B3 D4"]
    arp = ["A4 C5 E5 A5 E5 C5 A4 E5", "A4 C5 E5 G5 E5 C5 A4 E5", "F4 A4 C5 F5 C5 A4 F4 C5", "G4 B4 D5 G5 D5 B4 G4 D5"]
    hook = "A5 - . A5 . G5 - . | E5 - . E5 . D5 E5 . | C5 - . C5 . D5 - . | E5 - - - . . G5 . |" \
           " A5 - . A5 . C6 - . | B5 - . G5 . E5 G5 . | A5 - . F5 . E5 - . | D5 - - - B4 - D5 - "
    for bar in range(32):
        b, c = bar * 4, (bar // 2) % 4 if bar < 16 else bar % 4
        quiet = 16 <= bar < 20
        if not quiet:
            t.Drum("drums", b, "x...x...x...x..." if bar % 8 != 7 else "x...x...x..xx.x.", Kick(1.2), gain=1.0)
            t.Drum("drums", b, "....x.......x...", Clap(), gain=0.75)
        t.Drum("drums", b, "..x...x...x...x.", Hat(0.11), gain=0.8)
        if bar >= 8:
            t.Drum("drums", b, "xoxoxoxoxoxoxoxo", Hat(0.03), gain=0.35)
        r = Midi(roots[c])
        for i, off in enumerate([None, 0, 12, 0, None, 0, 0, 12, None, 0, 12, 0, None, 7, 12, 10]):
            if off is not None:
                t.Play("bass", Bass, b + i * 0.25, r + off, 0.2, 0.85)
        if bar >= 4:
            for hit in (0.75, 1.5, 2.75, 3.5):
                Chord(t, "stab", Stab, b + hit, stabs[c], 0.3, 0.5)
        if bar >= 16:
            t.Line("arp", Pluck, b, arp[c] + " " + arp[c], 0.25, 0.4)
        if quiet:
            t.Drum("drums", b, "x.x.x.x.x.x.x.x." if bar < 19 else "xxxxxxxxxxxxxxxx", Snare(200, 0.09), gain=0.2 + 0.12 * (bar - 16))
    t.Line("lead", Lead, 32, hook, 0.5, 0.7)
    t.Line("lead", Lead, 96 - 16, hook, 0.5, 0.75)
    t.Echo("lead", 0.75, 0.45, 0.35)
    t.Echo("stab", 0.75, 0.4, 0.3)
    t.Duck("bass", 0.7)
    t.Duck("arp", 0.5)
    return t.Mix({"stab": 0.8})


def Diy():
    """Flat 4A. Bill is putting up a shelf. Hammer on two and four, saw on the off-beats, drill when it feels right."""
    t = Track(104, 4, 24)

    def Sawing(up):
        x = T(0.17)
        n = Filter(Noise(0.17), "bandpass", (1500, 3800) if up else (1000, 2600))
        return n * np.sin(np.pi * x / 0.17) * (0.7 + 0.3 * np.sign(np.sin(2 * np.pi * 70 * x))) * 0.8

    def Drill(freq, dur):
        x = T(dur)
        f = freq * (1 + 0.5 * (1 - np.exp(-x * 14)))
        p = 2 * np.pi * np.cumsum(f) / SR
        return np.tanh(np.sin(p) * 2 + np.sin(p * 2.01) + 0.6 * Noise(dur)[:len(x)]) * Env(len(x), 0.02, 0, 1, 0.05) * 0.3

    riff = ["A2 . A3 . G3 A3 . C3 . D3 . A2 . G2 A2 .", "A2 . A3 . G3 A3 . C3 . E3 . D3 . C3 G2 .",
            "F2 . F3 . E3 F3 . C3 . A2 . F2 . G2 F2 .", "G2 . G3 . F3 G3 . D3 . B2 . G2 . E2 G2 ."]
    clav = ["A4 . . C5 . . A4 . D5 . C5 . A4 . G4 .", ". . A4 . C5 . . E5 . D5 . . C5 . A4 .",
            "A4 . . C5 . . F4 . C5 . A4 . F4 . A4 .", "B4 . . D5 . . G4 . F5 . D5 . B4 . D5 ."]
    horn = "A4 - - - . . E5 - | D5 - C5 - A4 - . . | F4 - A4 - C5 - - - | B4 - D5 - G4 - . . |" \
           " A4 - - - . . G5 - | E5 - D5 - C5 - . . | A4 - C5 - F5 - E5 - | D5 - B4 - D5 - . . "
    for bar in range(24):
        b, c = bar * 4, bar % 4
        t.Drum("drums", b, "x.....x.x..x...." if bar % 8 != 7 else "x.....x.x.x.x.xx", Kick(1.1), gain=1.0)
        t.Drum("drums", b, "....x.......x...", Snare(170, 0.22), gain=0.8)
        t.Drum("metal", b, "....x.......x..o" if bar % 2 == 0 else "....x..o....x.o.", Anvil(740), gain=0.5)
        t.Drum("drums", b, "x.o.x.o.x.o.x.o.", Hat(0.05, 6500), gain=0.45)
        for i in range(4):
            t.Add("metal", b + i + 0.5, Sawing(i % 2 == 0), 0.5 if bar >= 4 else 0.25)
        t.Line("bass", Bass, b, riff[c], 0.25, 0.95)
        if bar >= 4:
            t.Line("clav", Clav, b, clav[c], 0.25, 0.75)
        if bar % 4 == 3:
            t.Add("metal", b + 2.5, Drill(180, t.beat * 1.4), 0.55)
    for start in (8, 16):
        t.Line("lead", Stab, start * 4, horn, 0.5, 1.1)
        t.Line("lead", Stab, start * 4, horn, 0.5, 0.8, -12)
    t.Room("metal", 0.2, 0.4)
    return t.Mix({"lead": 0.9})


def Waltz():
    """Flat 5D. Madame Vibrato rehearses. It is a waltz, so everything you know about four is wrong."""
    t = Track(138, 3, 40)
    ch = {"Am": ("A2", "E2", "A3 C4 E4"), "Dm": ("D3", "A2", "A3 D4 F4"), "E": ("E2", "B2", "G#3 B3 E4"),
          "F": ("F2", "C3", "A3 C4 F4"), "C": ("C3", "G2", "G3 C4 E4"), "G": ("G2", "D3", "G3 B3 D4")}
    prog = ("Am Am Dm Dm E E Am Am  Dm Dm Am Am E E Am E "
            "C C G G F F C G  C C G G Dm E Am Am  F F C C Dm E Am E").split()
    tune1 = "E5 - - - - - | C5 - D5 - E5 - | F5 - - - - - | D5 - - - A4 - | G#4 - - - B4 - | E5 - - - D5 - | C5 - - - - - | A4 - - - - - |" \
            " F5 - - - - - | A5 - - - F5 - | E5 - - - - - | C5 - - - A4 - | B4 - - - C5 - | D5 - - - B4 - | A4 - - - - - | . . B4 - D5 - "
    tune2 = "E5 - - - - - | G5 - - - E5 - | D5 - - - - - | B4 - - - G4 - | A4 - - - C5 - | F5 - - - E5 - | E5 - - - D5 - | D5 - - - - - |" \
            " G5 - - - - - | C6 - - - G5 - | B5 - - - - - | G5 - - - D5 - | F5 - - - A5 - | G#5 - - - B5 - | A5 - - - - - | - - - - . . |" \
            " A5 - - - - - | F5 - - - C5 - | G5 - - - - - | E5 - - - C5 - | F5 - - - D5 - | E5 - - - G#4 - | A4 - - - - - | . . . . . . "
    for bar, name in enumerate(prog):
        b = bar * 3
        root, fifth, chord = ch[name]
        t.Play("bass", Upright, b, root if bar % 2 == 0 else fifth, 0.9, 1.0)
        for beat in (1, 2):
            Chord(t, "pizz", Pluck, b + beat, chord, 0.3, 0.42)
        Chord(t, "strings", Strings, b, chord, 2.8, 0.32 if bar < 16 else 0.45)
        t.Drum("drums", b, "x...........", Tom(75, 0.5), gain=0.7)
        t.Drum("drums", b, "....x...x..." if bar % 8 != 7 else "....x.x.xxxx", Snare(230, 0.1, 0.7), gain=0.35)
        t.Drum("drums", b, "x...o...o...", Hat(0.05), gain=0.4)
        if bar % 8 == 0:
            t.Add("drums", b, Hat(0.9, 4000), 0.8)
    t.Line("voice", Voice, 0, tune1, 0.5, 1.0)
    t.Line("voice", Voice, 48, tune2, 0.5, 1.0)
    t.Line("flute", Bell, 48, tune2, 0.5, 0.35, 12)
    t.Room("voice", 0.5, 1.0)
    t.Room("strings", 0.3, 0.8)
    return t.Mix({"voice": 1.15, "bass": 1.1})


def Alarm():
    """Flat 1A, 07:00. It was inside the house the whole time."""
    t = Track(144, 4, 32)
    prog = [("A1", "A3 C4 E4"), ("A1", "A3 C4 E4"), ("F1", "A3 C4 F4"), ("G1", "B3 D4 G4"),
            ("A1", "A3 C4 E4"), ("C2", "G3 C4 E4"), ("D2", "A3 D4 F4"), ("E2", "G#3 B3 E4")]
    hook = "A5 - . E5 - . A5 - | G5 - E5 - C5 - D5 - | F5 - . C5 - . F5 - | G5 - D5 - B4 - D5 - |" \
           " E5 - . A4 - . E5 - | G5 - E5 - C5 - E5 - | F5 - A5 - D5 - F5 - | E5 - G#5 - B5 - - - "
    for bar in range(32):
        b = bar * 4
        root, chord = prog[bar % 8]
        r = Midi(root)
        breakdown = 16 <= bar < 20
        if not breakdown:
            t.Drum("drums", b, "x..x..x...x.x..." if bar % 4 != 3 else "x..x..x.x.x.x.xx", Kick(1.1, 0.26), gain=1.0)
            t.Drum("drums", b, "....x.......x..." if bar % 4 != 3 else "....x..o....x.xx", Snare(200, 0.18), gain=0.85)
            for i, off in enumerate((0, 0, 12, 0, 0, 12, 0, 7)):
                t.Play("bass", Bass, b + i * 0.5, r + off, 0.42, 0.95)
        else:
            t.Play("bass", Bass, b, r, 3.6, 0.8)
        t.Drum("clock", b, "x...o...x...o...", Tick(2400), gain=0.8)
        t.Drum("clock", b, "..x...x...x...x.", Tick(1500), gain=0.5)
        if bar >= 8:
            t.Drum("drums", b, "x.x.x.x.x.x.x.x.", Hat(0.04), gain=0.55)
        if bar % 4 in (0, 2) or breakdown:   # The beeping. You know the beeping.
            for i in range(4):
                t.Play("beep", Beep, b + i * 0.25, "A6", 0.13, 0.42)
        for hit in (0, 1.5, 3):
            Chord(t, "stab", Stab, b + hit, chord, 0.4, 0.55)
    t.Line("lead", Lead, 32, hook, 0.5, 0.85)
    t.Line("lead", Lead, 80, hook, 0.5, 0.85)
    t.Line("lead", Lead, 112, " ".join([k for k in hook.split() if k != "|"][32:]), 0.5, 0.85)
    t.Line("low", Stab, 80, hook, 0.5, 0.6, -12)
    t.Echo("lead", 0.75, 0.4, 0.3)
    return t.Mix({"beep": 0.7, "clock": 0.8})


def Dawn():
    """Quiet. Actual quiet. And some birds, but birds are allowed."""
    t = Track(72, 4, 8)
    chords = ["C3 G3 B3 E4", "F2 A3 C4 E4", "A2 G3 C4 E4", "G2 F3 B3 D4"]
    for bar in range(8):
        b = bar * 4
        for i, n in enumerate(chords[bar % 4].split()):
            t.Play("keys", Rhodes, b + i * 0.5, n, 3, 0.6)
        t.Play("strings", Strings, b, chords[bar % 4].split()[2], 3.8, 0.3)
        x = T(0.5)
        for at in (0.7, 1.1, 2.6)[:1 + bar % 3]:
            chirp = np.sin(2 * np.pi * np.cumsum(3200 + 700 * np.sin(2 * np.pi * 13 * x)) / SR) * np.exp(-x * 9) * np.abs(np.sin(2 * np.pi * 9 * x))
            t.Add("birds", b + at + bar * 0.09, chirp, 0.12)
    t.Line("melody", Bell, 0, "E5 - G5 - C6 - B5 - | A5 - - - G5 - E5 - | C5 - E5 - G5 - E5 - | D5 - - - - - . . |"
                              " E5 - G5 - C6 - D6 - | C6 - A5 - G5 - E5 - | F5 - E5 - D5 - B4 - | C5 - - - - - - - ", 0.5, 0.45)
    t.Room("keys", 0.4, 1.0)
    t.Room("melody", 0.4, 1.0)
    return t.Mix({}, 0.1)


def Click():
    """Metronome for the calibration screen: 120 BPM, first beat of four accented."""
    t = Track(120, 4, 4)
    for i in range(16):
        t.Add("click", i, Knock(520 if i % 4 == 0 else 330), 1.0)
    out = t.buffers["click"][:t.length]
    return out / np.abs(out).max() * 0.75


TRACKS = {"menu": Menu, "practice": Practice, "polka": Polka, "techno": Techno, "diy": Diy, "waltz": Waltz,
          "alarm": Alarm, "dawn": Dawn, "click": Click}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or TRACKS:
        Save(OUT / f"{name}.wav", TRACKS[name]())
