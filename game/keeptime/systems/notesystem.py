import math

from engine.ecs import EntitySystem, Scene
from game.keeptime.components.notecomponent import NoteComponent
from game.keeptime.components.stackcomponent import StackComponent
from game.keeptime.constants import CELL, COLUMNS, ROWS
from game.keeptime.instruments import CHORD_BONUS, Damage, ECHO_POWER, INSTRUMENTS, MAX_ECHOES, MAX_RUN, Reach, RUN_BONUS
from game.keeptime.systems.conductorsystem import ConductorSystem
from game.keeptime.systems.effectsystem import EffectSystem
from game.keeptime.systems.restsystem import RestSystem
from game.keeptime.systems.soundsystem import SoundSystem

ACCENT_POWER = 0.4
VOLUMES = {"harp": 0.85, "drum": 0.75, "bell": 0.7, "horn": 0.6}


class NoteSystem(EntitySystem):
    """Plays the instruments as the playhead reaches them."""
    def __init__(self):
        super().__init__([NoteComponent])
        self._scene = None
        self.lastPlayed = []        # The (note, kind) pairs of the last step, for accents
        self.lastTime = -99.0       # When that was, on the clock below
        self.clock = 0.0
        self.pendingAccent = False  # The player pressed the key just before the notes

    def OnEnable(self, currentScene: Scene):
        self._scene = currentScene
        self._conductor = currentScene.GetSystemByClass(ConductorSystem)
        self._conductor.onHead.append(self.OnHead)
        self._effects = currentScene.GetSystemByClass(EffectSystem)
        self._rests = currentScene.GetSystemByClass(RestSystem)
        SoundSystem.Preload([f"{kind}{row}" for kind in VOLUMES for row in range(ROWS)])

    def Update(self, currentScene: Scene):
        if not currentScene.stage.paused:
            self.clock += self.game.deltaTime
        for note in currentScene.components[NoteComponent]:
            note.parentEntity.GetComponent(StackComponent).stack.silenced = self.IsSilenced(note)

    def IsSilenced(self, note):
        return note.silencedUntil > self._conductor.pulse

    def NotesIn(self, column):
        return [note for note in self._scene.GetNotes() if note.column == column % COLUMNS and not self.IsSilenced(note)]

    def OnHead(self, head):
        stage = self._scene.stage
        column = head % COLUMNS
        stage.run = min(stage.run + 1, 99) if self.NotesIn(column) else 0
        stage.bestRun = max(stage.bestRun, stage.run)

        played = self.PlayColumn(column)
        if stage.fortissimo > 0:
            stage.fortissimo -= 1
            played += self.PlayColumn(column + COLUMNS // 2)
        if played:
            self.lastPlayed = played
            self.lastTime = self.clock
            if self.pendingAccent:
                self.pendingAccent = False
                self.Accent()

    def KindsPlayed(self, note, depth=0):
        """What an instrument sounds like. It's only not itself for a fork, which echoes the column before it."""
        if note.kind != "fork":
            return [(note.kind, note.level)]
        if depth >= COLUMNS:
            return []
        heard = []
        for other in self.NotesIn(note.column - 1):
            heard += self.KindsPlayed(other, depth + 1)
        return sorted(heard, key=lambda sound: -sound[1])[:MAX_ECHOES]

    def PlayColumn(self, column):
        notes = self.NotesIn(column)
        stage = self._scene.stage
        stage.bestChord = max(stage.bestChord, len(notes))
        played = []
        for note in notes:
            for kind, level in self.KindsPlayed(note):
                played.append((note, kind, level, len(notes)))
        for sound in played:
            self.Play(*sound, quieter=1 / math.sqrt(max(1, len(played) * 0.6)))
        return played

    def Accent(self):
        """Plays the last notes over again, more quietly."""
        for note, kind, level, chord in self.lastPlayed:
            if note.parentEntity.IsAlive():
                self.Play(note, kind, level, chord, power=ACCENT_POWER, accent=True)
        self.lastPlayed = []

    def Power(self, note, chord):
        power = (1 + CHORD_BONUS * (chord - 1)) * (1 + RUN_BONUS * min(MAX_RUN, max(0, self._scene.stage.run - 1)))
        return power * (ECHO_POWER[note.level - 1] if note.kind == "fork" else 1)

    def Play(self, note, kind, level, chord, power=1.0, accent=False, quieter=1.0):
        entity = note.parentEntity
        entity.GetComponent(StackComponent).kick = 1.0
        if not accent:
            SoundSystem.Music(f"{kind}{note.row}", VOLUMES[kind] * quieter * (0.7 if note.kind == "fork" else 1),
                              SoundSystem.Pan(note.column))

        info = INSTRUMENTS[kind]
        color = INSTRUMENTS[note.kind].color
        damage = Damage(kind, level, note.row) * self.Power(note, chord) * power
        reach = Reach(kind, level, note.row) * CELL
        x, y = entity.position
        inReach = []
        for rest in self._scene.GetRests():
            position = rest.parentEntity.position
            distance = math.hypot(position[0] - x, position[1] - y)
            if kind == "horn":
                if abs(position[1] - y) < CELL * 0.6:
                    inReach.append(rest)
            elif distance <= reach + CELL * (0.5 if rest.info.boss else 0.15):
                inReach.append(rest)

        if kind == "harp":
            hurtable = [rest for rest in inReach if not self._rests.IsShielded(rest, note.column)]
            target = min(hurtable or inReach, key=lambda rest: rest.remaining - min(1, rest.sinceHop / 9), default=None)
            inReach = [target] if target else []
            self._effects.String(entity.position, target.parentEntity.position if target else None, color, accent)
        elif kind == "horn":
            self._effects.Blast(entity.position, color, accent)
        else:
            self._effects.Ring(entity.position, reach, color, kind == "bell", accent)
        self._effects.Burst(entity.position, color, 2)

        for rest in inReach:
            if info.hold and not accent:
                self._rests.HoldRest(rest, info.hold + 2 * (level - 1), note.column)
            self._rests.Hurt(rest, damage, color, note.column)
