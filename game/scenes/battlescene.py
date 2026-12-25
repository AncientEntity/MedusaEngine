from engine.components.rendering.spriterenderer import SpriteRenderer
from game import gfx
from game.audio import Audio
from game.constants import *
from game.core import GameScene, Wipe
from game.run import Run
from game.systems.battlesystem import BattleSystem
from game.systems.handsystem import HandSystem
from game.systems.pausesystem import PauseSystem
from game.systems.pondsystem import HookSystem, PondSystem
from game.systems.scenerysystem import ScenerySystem


def Restart():
    from game.scenes.menuscene import MenuScene
    Run.current = Run(Run.current.captain, Run.current.tide)
    Wipe.To(BattleScene)


def ToMenu():
    from game.scenes.menuscene import MenuScene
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
