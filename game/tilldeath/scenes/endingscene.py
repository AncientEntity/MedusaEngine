import math
import random

import pygame

from engine.ecs import EntitySystem
from engine.input import Input
from game.tilldeath.assets import BONE, GREEN_LIGHT, INK, MAUVE, ORANGE, SCREEN_WIDTH, STRAW, WHITE, YELLOW, Art, Frames, Panel, Scaled
from game.tilldeath.entities import CreateSprite
from game.tilldeath.logic.movement import Terrain
from game.tilldeath.pages import ReaperFace
from game.tilldeath.pixelfont import RenderText
from game.tilldeath.save import save
from game.tilldeath.scenes.jamscene import JamScene
from game.tilldeath.sound import audio
from game.tilldeath.terrainart import DrawTerrain

LINES = ("Twelve fields. Every quota met. Well, bury me.",
         "Your debt is paid, farmer. You can lie down now, and stay down.",
         "...You are holding another seed, are you not.",
         "Fine. One more season. Somebody has to feed the living.")
GROUND = [" " * 30] * 13 + ["#######S#####S#####S#####S####"[:30]] + ["#" * 30] * 3


class EndingSystem(EntitySystem):
    def __init__(self):
        super().__init__()
        self.time = 0.0
        self.line = 0
        self.said = 0.0
        self.crops = []
        self._shown = None
        self._statsAt = None

    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.reaper = CreateSprite(currentScene, "Reaper", None, (362, 168), 10)[1]
        self.farmer = CreateSprite(currentScene, "Farmer", None, (230, 196), 10)[1]
        self.bubble = CreateSprite(currentScene, "Speech", None, (250, 74), 14)[1]
        self.prompt = CreateSprite(currentScene, "Prompt", RenderText("SPACE", STRAW), (424, 98), 15)[1]
        for i, (x, kind) in enumerate(((120, "P"), (216, "M"), (312, "H"), (408, "B"))):
            self.crops.append((CreateSprite(currentScene, "Crop", None, (x, 208), 5), kind, i))

    def Update(self, currentScene):
        dt = self.game.deltaTime
        self.time += dt
        effects = currentScene.effects
        next_ = Input.KeyDown(pygame.K_SPACE) or Input.KeyDown(pygame.K_RETURN) or Input.KeyDown(pygame.K_x) or Input.MouseButtonPressed(0) and self.said > 8
        speech = LINES[self.line]
        if self.time > 0.8 and self._statsAt is None:
            self.said += dt * 34
        if next_ and self._statsAt is None and self.time > 0.8:
            if self.said < len(speech):
                self.said = len(speech)
            elif self.line < len(LINES) - 1:
                self.line += 1
                self.said = 0.0
                audio.Play("move")
            else:
                self._statsAt = self.time
                audio.Play("win")
                currentScene.ShowStats()
        speech = LINES[self.line]
        talking = self.said < len(speech) and self._statsAt is None
        self.reaper.sprite = ReaperFace(talking, self.time)
        frames = Frames(f"farmer_{save.data['hat']}", 12)
        self.farmer.sprite = frames[10 if self.line >= 2 else int(self.time * 3) % 2]

        key = (self.line, int(min(self.said, len(speech))), self._statsAt is None)
        if key != self._shown:
            self._shown = key
            if key[2]:
                bubble = Panel(330, 40, BONE, WHITE, 255).copy()
                words = RenderText(speech[:key[1]] or " ", INK, outline=None, wrap=310, align="left")
                bubble.blit(words, (10, 11))
                self.bubble.sprite = bubble
            self.bubble.enabled = key[2]
        self.prompt.enabled = key[2] and not talking and int(self.time * 3) % 2 == 0

        # The last field grows on its own, without anyone dying for it.
        for (entity, renderer), kind, i in self.crops:
            stage = min(3, int((self.time - 1 - i * 0.5) / 1.6))
            if stage >= 1:
                sway = 1 + math.sin(self.time * 2 + i) * 0.02
                image = Scaled(Art(f"crop_{kind}{stage}g"), 1, round(sway * 40) / 40)
                renderer.sprite = image
                entity.position[1] = 209 - image.get_height() / 2
        if random.random() < dt * 9:
            effects.Spark(random.uniform(0, SCREEN_WIDTH), random.uniform(60, 200), random.uniform(-8, 8), -16,
                          random.choice((YELLOW, STRAW, ORANGE)), 1.8, 2)


class EndingScene(JamScene):
    def __init__(self):
        super().__init__()
        self.name = "Ending"
        self.FinishSystems([EndingSystem()])

    def Init(self):
        self.CreateSky(1)
        CreateSprite(self, "Ground", DrawTerrain(Terrain(GROUND), 1), (240, 136), 0)
        save.data["finished"] = True
        save.Save()
        audio.Music("menu")
        audio.Duck(1.0)
        super().Init()

    def ShowStats(self):
        from game.tilldeath.components.menuitemcomponent import MenuItemComponent as Item
        from game.tilldeath.systems.menusystem import MenuPage
        data = save.data
        rows = [("Deaths, all of them useful", data["deaths"]), ("Crops delivered", data["crops"]), ("Stars", f"{save.Stars()} of 36"),
                ("Best times, added up", f"{sum(field['time'] for field in data['fields']):.1f}s")]
        body = pygame.Surface((250, 76), pygame.SRCALPHA)
        for i, (name, value) in enumerate(rows):
            body.blit(RenderText(name, BONE), (20, i * 12))
            surface = RenderText(str(value), YELLOW)
            body.blit(surface, (230 - surface.get_width(), i * 12))
        note = "Every star. The Harvest Crown is waiting at the stall." if save.Stars() >= 36 else "30 stars earn the Harvest Crown."
        surface = RenderText(note, GREEN_LIGHT)
        body.blit(surface, (125 - surface.get_width() // 2, 54))
        self.menu.Open(MenuPage("DEBT PAID", [Item(lambda: "Back to the almanac", self._Almanac), Item(lambda: "Main menu", self._Menu)],
                                width=270, y=-20, body=body.convert_alpha(), bodyHeight=78, onBack=self._Menu, guard=0.8))

    def _Almanac(self):
        from game.tilldeath.scenes.almanacscene import AlmanacScene
        self.GoTo(AlmanacScene)

    def _Menu(self):
        from game.tilldeath.scenes.menuscene import MenuScene
        self.GoTo(MenuScene)
