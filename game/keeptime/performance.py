"""The state of the level being played, shared by the systems of a scene as scene.stage."""
from game.keeptime.movements import MOVEMENTS

COMPOSING = "composing"     # Between waves
PLAYING = "playing"         # Rests are coming
WON = "won"
LOST = "lost"
SHOW = "show"               # The menu and the concert, where there's nothing to defend

START_LIVES = 10


class Performance:
    nextMovement = 0        # What the stage scene should load. Scenes are created without arguments.
    nextEndless = False

    def __init__(self, movementIndex=0, endless=False, phase=COMPOSING):
        self.movementIndex = movementIndex
        self.movement = MOVEMENTS[movementIndex]
        self.endless = endless
        self.phase = phase
        self.paused = False

        self.ink = self.movement.ink + (200 if endless else 0)
        self.lives = START_LIVES
        self.wave = 0           # How many have been started
        self.spawns = []        # (pulse step, kind, path index), soonest first

        self.tool = None        # The kind of instrument about to be placed
        self.selected = None    # The NoteComponent that was clicked

        self.run = 0            # Columns in a row that have had a note
        self.groove = 0.0
        self.fortissimo = 0     # Steps left of it

        self.accents = 0
        self.bestRun = 0
        self.bestChord = 0
        self.filled = 0         # Rests beaten

    @property
    def fighting(self):
        return self.phase == PLAYING

    @property
    def running(self):
        """If the player can still build and play."""
        return self.phase in (COMPOSING, PLAYING) and not self.paused

    @property
    def stars(self):
        return 3 if self.lives >= 9 else 2 if self.lives >= 5 else 1
