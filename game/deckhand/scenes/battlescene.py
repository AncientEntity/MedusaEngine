from engine.components.rendering.spriterenderer import SpriteRenderer
from game.deckhand import gfx
from game.deckhand.audio import Audio
from game.deckhand.constants import *
from game.deckhand.core import GameScene, Wipe
from game.deckhand.run import Run
from game.deckhand.systems.battlesystem import BattleSystem
from game.deckhand.systems.handsystem import HandSystem
from game.deckhand.systems.pausesystem import PauseSystem
from game.deckhand.systems.pondsystem import HookSystem, PondSystem
from game.deckhand.systems.scenerysystem import ScenerySystem


def Restart():
    from game.deckhand.scenes.menuscene import MenuScene
    Run.current = Run(Run.current.captain, Run.current.tide)
    Wipe.To(BattleScene)


def ToMenu():
    from game.deckhand.scenes.menuscene import MenuScene
    Wipe.To(MenuScene)


class BattleScene(GameScene):
    def __init__(self):
        if Run.current is None:
            Run.current = Run()
        info = Run.current.fightInfo
        super().__init__("Battle", [PauseSystem(Restart, ToMenu), ScenerySystem(info["zone"]), HookSystem(), PondSystem(), BattleSystem(), HandSystem()])

    def Init(self):
        super().Init()
        Audio.mood = .25
        Audio.Music("boss" if Run.current.fightInfo.get("boss") else "voyage")
