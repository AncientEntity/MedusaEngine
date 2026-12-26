"""The enemies. Real rests, which take one hop for as long as they'd last in a piece of music."""


class RestKind:
    def __init__(self, name, health, steps, ink, blurb, lives=1, boss=False, offbeat=False, mutes=0):
        self.name = name
        self.health = health
        self.steps = steps      # Sixteenths for each hop
        self.ink = ink          # Paid when it's filled with sound
        self.blurb = blurb
        self.lives = lives      # Lost if it reaches the keep
        self.boss = boss
        self.offbeat = offbeat  # Only the shaded columns can hurt it
        self.mutes = mutes      # Reach in cells at which it silences instruments


RESTS = {
    "eighth": RestKind("Eighth rest", 9, 2, 4, "Quick and flimsy. Hops twice a beat."),
    "quarter": RestKind("Quarter rest", 20, 4, 6, "One hop a beat."),
    "half": RestKind("Half rest", 72, 8, 13, "Tips its hat. Takes a beating.", 2),
    "whole": RestKind("Whole rest", 300, 16, 40, "One hop a bar. Very, very heavy.", 4),
    "syncopated": RestKind("Syncopated rest", 26, 4, 9, "Only notes in the shaded columns can touch it.", offbeat=True),
    "tacet": RestKind("Tacet", 46, 4, 12, "Silences the instruments it passes.", mutes=1.5),
    "fermata": RestKind("The Fermata", 1400, 8, 120, "Holds the playhead still.", 10, True),
    "pause": RestKind("The Grand Pause", 4400, 16, 0, "The end of all music.", 10, True, mutes=2.3),
}
