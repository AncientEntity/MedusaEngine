import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.constants import ALIGN_TOPLEFT
from game.leadthemhome.assets import Frame, PlaySound
from game.leadthemhome.constants import BLOOD, BONE, FOAM, LAMP
from game.leadthemhome.datatypes.pixelfont import WrapText
from game.leadthemhome.prefabs.uiprefabs import CreateButton, CreateText
from game.leadthemhome.runstate import StartRun
from game.leadthemhome.save import save
from game.leadthemhome.scenes.logscene import LogScene
from game.leadthemhome.scenes.seascene import SeaScene
from game.leadthemhome.story import LOST, LOST_LONG_NIGHT, WON
from game.leadthemhome.systems.clocksystem import GameClock


class EndScene(SeaScene):
    """Dawn and the last boat, or the dark."""
    def __init__(self):
        super().__init__()
        self.name = "End"
        self.home = [112, 58]
        self._boat = None

    def Build(self):
        super().Build()
        run = self.run
        self.lamp.on = False
        self.newBest = run.score > save.bestScore
        save.bestScore = max(save.bestScore, run.score)
        save.won = save.won or run.won
        if run.longNight:
            save.bestLongNight = max(save.bestLongNight, int(run.timeSurvived))
        save.Store()

        if run.won:
            self.daylight = 0.85
            self.soundtrack.Set(music_dawn=0.9, sea=0.45)
            title, text, color = "HOME", WON, LAMP
            renderer = SpriteRenderer(Frame("rowboat", True), 19)
            self._boat = self.CreateEntity("Last boat", [self.home[0] - 48, self.home[1] + 10], [renderer])
        else:
            self.soundtrack.Set(music_base=0.45, sea=0.5)
            title, color = "THE LAMP IS OUT", BLOOD
            text = LOST_LONG_NIGHT if run.longNight else LOST

        x = -184
        CreateText(self, title, (x, -106), color, 24 if run.won else 16, ALIGN_TOPLEFT)
        CreateText(self, WrapText(text, 212), (x, -78), BONE, align=ALIGN_TOPLEFT)
        minutes, seconds = divmod(int(run.timeSurvived), 60)
        reached = f"Held for {minutes}:{seconds:02}" if run.longNight else "Six nights kept" if run.won else f"Fell on night {run.night}"
        stats = (f"{reached}\nSouls brought home: {run.souls}\nShips home: {run.shipsHome}   lost: {run.shipsLost}\n"
                 f"Monsters burned: {run.burned}\nLongest convoy: {run.bestConvoy}")
        CreateText(self, stats, (x, 14), BONE if run.won else FOAM, align=ALIGN_TOPLEFT)
        score = f"SCORE {run.score}" + ("   new best!" if self.newBest and run.score else f"   best {save.bestScore}")
        CreateText(self, score, (x, 70), LAMP, align=ALIGN_TOPLEFT)
        CreateButton(self, "Keep watch again" if run.won or run.longNight else "Try the night again", (x + 55, 98), self.Again, color=LAMP)
        CreateButton(self, "Menu", (x + 172, 98), self.Menu)
        if run.won and save.won:
            CreateText(self, "The Long Night is open.", (x + 118, 113), BONE)

    def Again(self):
        if self.run.won or self.run.longNight:
            StartRun(self.run.longNight)
            self.fade.GoTo(LogScene)
        else:
            from game.leadthemhome.scenes.nightscene import NightScene
            NightScene.Rewind(self.run)
            self.run.hope = max(3, self.run.hope)  # Arriving on your last candle shouldn't make it hopeless
            self.fade.GoTo(NightScene)

    def Menu(self):
        from game.leadthemhome.scenes.menuscene import MenuScene
        self.fade.GoTo(MenuScene)

    def Update(self):
        super().Update()
        dt = GameClock.dt
        if not self._boat:
            return
        self.daylight = min(1, self.daylight + dt * 0.02)
        # The last boat waits a while, and then it goes.
        t = GameClock.time
        if t > 7:
            self._boat.position[0] -= dt * 7
            self._boat.position[1] += dt * 1.5
            if random.random() < dt * 7:
                self.effects.Particle((self._boat.position[0] + 9, self._boat.position[1] + 4), (0, 0), 2, (BONE, FOAM), 1)
            if t - dt <= 7:
                PlaySound(self, "bell", 0.5)
        self._boat.GetComponent(SpriteRenderer).offset = [0, round(math.sin(t * 2) * 1.2)]
