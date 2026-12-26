import math

import pygame

from engine.datatypes.assetmanager import assets
from engine.ecs import EntitySystem
from engine.input import Input
from game import save
from game.assets import GetImage
from game.constants import CAT_POSITION, CREAM, LAVENDER, MUSTARD, ORDER_CAT, ORDER_HUD
from game.display import RestoreFullscreen, SetFullscreen
from game.prefabs.stitchprefabs import ShowSurface
from game.prefabs.uiprefabs import CreateLabel
from game.scenes.nightscene import LieInScene, NightScene
from game.scenes.stitchscene import StitchScene
from game.systems.choicesystem import ChoiceSystem
from game.systems.pausesystem import NextVolume

LOGO_POSITION = (0, -46)


class MenuSystem(EntitySystem):
    """Sways the logo, and starts the game on Enter for anyone who would rather not sew."""
    def Update(self, currentScene):
        currentScene.logo.position[1] = LOGO_POSITION[1] + round(math.sin(currentScene.time * 1.3) * 1.5)
        if Input.KeyDown(pygame.K_RETURN):
            currentScene.Leave(NightScene)


class MenuScene(StitchScene):
    """The menu is played like the game: circle a word to choose it. Clicking works too."""
    def __init__(self):
        self.choices = ChoiceSystem()
        super().__init__(picture=save.LoadQuilt(), extraSystems=(self.choices, MenuSystem()))
        self.name = "Menu"
        self.logo = None
        self.needles.threadLength = 230
        self.needles.canDash = False
        self.cats.invincible = True

    def Start(self):
        RestoreFullscreen(self.game)
        assets.Instantiate("cat", self, position=[CAT_POSITION[0], 34])
        assets.Instantiate("needle", self, position=[-60, 74])
        self.quilt.SetLight(0.35)
        self.logo = self.CreateEntity("Logo", list(LOGO_POSITION), [ShowSurface(GetImage("title"), ORDER_CAT - 1)])

        won = save.data["won"]
        play = self.AddWord("PLAY", (-100, 22), lambda: self.Leave(NightScene), 16, MUSTARD)
        self.choices.hint = play
        if won:
            self.AddWord("LIE-IN", (-100, 50), lambda: self.Leave(LieInScene))
        self.AddWord("QUIT", (-100, 76 if won else 62), self.Quit)
        self.music = self.AddWord(f"MUSIC {save.data['music']}", (110, 18), self.ChangeMusic)
        self.sounds = self.AddWord(f"SOUND {save.data['sound']}", (110, 44), self.ChangeSound)
        self.screen = self.AddWord("", (110, 70), self.ChangeScreen)
        self._ShowScreenText()

        if save.data["best"]:
            text = f"BEST {save.data['best']}" + (f"   LIE-IN {save.data['bestEndless']}" if save.data["bestEndless"] else "")
        else:
            text = "DRAW A LOOP AROUND PLAY"
        CreateLabel(self, text, (0, 82), 8, LAVENDER if save.data["best"] else CREAM)
        CreateLabel(self, "A STITCH IN TIME", (0, 3), 8, CREAM)

    def AddWord(self, text, position, onChosen, size=8, color=CREAM):
        label = CreateLabel(self, text, position, size, color, order=ORDER_HUD, screenSpace=False)
        halfSize = (max(18, label._render.get_width() // 2 + 4), 9 if size == 8 else 12)
        entity = self.choices.Create(self, text, position, halfSize, onChosen)
        entity.label = label
        return entity

    def Leave(self, scene):
        self.fade.Close(lambda: self.game.LoadScene(scene))

    def Quit(self):
        self.fade.Close(self.game.Quit)

    def ChangeMusic(self):
        save.data["music"] = NextVolume(save.data["music"])
        save.Store()
        self.music.label.SetText(f"MUSIC {save.data['music']}")

    def ChangeSound(self):
        save.data["sound"] = NextVolume(save.data["sound"])
        save.Store()
        self.sounds.label.SetText(f"SOUND {save.data['sound']}")

    def ChangeScreen(self):
        SetFullscreen(self.game, not save.data["fullscreen"])
        self._ShowScreenText()

    def _ShowScreenText(self):
        self.screen.label.SetText("WINDOW" if save.data["fullscreen"] else "FULL SCREEN")
