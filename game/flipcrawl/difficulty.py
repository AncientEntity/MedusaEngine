"""The difficulty setting. Hard is the game as first balanced; the others only ever make it kinder."""
from game.flipcrawl.savedata import save


class Difficulty:
    def __init__(self, name, hearts, ballSpeed, ward, waveSize, waveTurns, bossHealth):
        self.name = name
        self.hearts = hearts            # Added to the hero's own
        self.ballSpeed = ballSpeed      # Pace of the pinball simulation. Shots go to the same places, only slower
        self.ward = ward                # Seconds after a launch in which draining is free
        self.waveSize = waveSize        # Scales the monsters in each wave
        self.waveTurns = waveTurns      # The next wave comes after this many turns, cleared or not
        self.bossHealth = bossHealth


DIFFICULTIES = {
    "easy": Difficulty("Easy", 3, 0.75, 8.0, 0.6, 12, 0.6),
    "medium": Difficulty("Medium", 1, 0.88, 5.0, 0.8, 10, 0.8),
    "hard": Difficulty("Hard", 0, 1.0, 3.0, 1.0, 8, 1.0),
}


def Current():
    """Read when needed, never stored, so a change in the pause menu takes effect at once."""
    return DIFFICULTIES[save["difficulty"]]


def Step(step):
    """Moves the setting one along, stopping at either end."""
    names = list(DIFFICULTIES)
    save["difficulty"] = names[max(0, min(len(names) - 1, names.index(save["difficulty"]) + step))]
    save.Save()
