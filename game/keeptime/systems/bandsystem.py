from engine.ecs import EntitySystem, Scene
from game.keeptime.constants import COLUMNS
from game.keeptime.performance import LOST, PLAYING, SHOW
from game.keeptime.systems.conductorsystem import ConductorSystem
from game.keeptime.systems.soundsystem import SoundSystem

# One character for each sixteenth. x is loud, - is soft. In the bass, H is the higher note.
GROOVES = [
    {"kick": "x.....x.x.......", "snare": "....x.......x..-", "hat": "x.-.x.-.x.-.x.-.", "bass": "x.....x.H...x..."},
    {"kick": "x..x....x.x.....", "snare": "....x..-....x...", "hat": "x.x-x.x-x.x-x.x-", "bass": "x..x..H.x..x..H."},
    {"kick": "x...x...x...x.x.", "snare": "....x..-.-..x..-", "hat": "x-x-x-x-x-x-x-x-", "bass": "x.xHx.x.x.xHx.H."},
]


class BandSystem(EntitySystem):
    """The backing music, played live so that it always fits the tempo and what's going on."""
    def __init__(self):
        super().__init__([])
        self._stage = None
        self._scene = None

    def OnEnable(self, currentScene: Scene):
        self._scene = currentScene
        currentScene.GetSystemByClass(ConductorSystem).onPulse.append(self.OnPulse)
        SoundSystem.Preload(["kick", "snare", "hat", "shaker"])

    def OnPulse(self, pulse):
        stage = self._scene.stage
        step = (pulse - 1) % COLUMNS
        chords = stage.movement.chords
        chord = chords[(pulse - 1) // COLUMNS % len(chords)]
        groove = GROOVES[stage.movementIndex]

        if any(rest.kind == "pause" and rest.alive for rest in self._scene.GetRests()):
            # The Grand Pause silences the band. Only the player's notes and a heartbeat are left.
            if step in (0, 3):
                SoundSystem.Music("kick", 1.0 if step == 0 else 0.6)
            return
        if stage.phase == LOST:
            return

        if step == 0:
            SoundSystem.Music(f"pad_{chord}", 0.75)
        playing = stage.phase in (PLAYING, SHOW)
        bass = groove["bass"][step]
        if bass != "." and (playing or step in (0, 8)):
            SoundSystem.Music(f"bass_{chord}{'_high' if bass == 'H' else ''}", 0.75)
        if playing:
            for name in ("kick", "snare", "hat"):
                if groove[name][step] != ".":
                    SoundSystem.Music(name, 0.85 if groove[name][step] == "x" else 0.4)
        elif step % 2 == 0:
            SoundSystem.Music("shaker", 0.9 if step % 4 == 0 else 0.45)
