import pygame

from engine.components.ui.buttoncomponent import ButtonComponent
from engine.ecs import EntitySystem, Scene
from engine.input import Input
from engine.systems.ui import UISystem
from game import assets, session
from game.holes import HOLES
from game.prefabs import ORDER_COURSE, ORDER_TEXT
from game.scenes.battlescene import BattleScene
from game.systems.soundsystem import SoundSystem
from game.systems.transitionsystem import TransitionSystem
from game.ui import SetUpRenderer, ClickSystem, Group

CARD = (188, 122)
HANDICAP_LINES = ["A drowsy rival, and the whole aiming line.", "An even match.", "A sharp, rich rival, and hardly any aiming line."]


class ScorecardSystem(EntitySystem):
    """Pick a hole and a handicap."""
    def __init__(self):
        super().__init__()
        self.scene = None

    def OnEnable(self, currentScene : Scene):
        self.scene = currentScene
        self.group = Group(currentScene)
        self.Show()

    def Update(self, currentScene : Scene):
        if Input.KeyDown(pygame.K_ESCAPE):
            self.Back()

    def Back(self):
        from game.scenes.menuscene import MenuScene
        self.scene.curtain.Leave(MenuScene)

    def Show(self):
        group = self.group
        group.Clear()
        group.Label("Thistle Links", -300, -162, assets.GOLD, 20, align=0)
        group.Label(f"\u2605 {session.TotalStars()} of {len(HOLES) * 3}", 300, -162, assets.GOLD, align=1)
        for i, hole in enumerate(HOLES):
            x, y = (i % 3 - 1) * 202, -86 + i // 3 * 130
            unlocked = session.IsUnlocked(i)
            label = group.Button("", x, y, lambda i=i: self.Play(i), *CARD, enabled=unlocked)
            button = label.parentEntity.GetComponent(ButtonComponent)
            button.hoveringTint = (22, 22, 16) if unlocked else (0, 0, 0)
            button.clickingTint = (44, 44, 34) if unlocked else (0, 0, 0)
            picture = pygame.transform.smoothscale(assets.Image(f"preview_{hole.key}"), (CARD[0] - 12, 79))
            if not unlocked:
                picture.fill((70, 76, 90), special_flags=pygame.BLEND_RGB_MULT)
            group.Picture(picture, x, y - 15, ORDER_TEXT - 5)
            left = x - CARD[0] / 2 + 8
            group.Label(f"{i + 1}. {hole.name}", left, y + 34, assets.CREAM if unlocked else assets.GREY, align=0)
            record = session.records.get(hole.key)
            if record:
                for star in range(3):
                    group.Label("\u2605", x + 66 + star * 10, y + 34, assets.GOLD if star < record["stars"] else (40, 62, 58))
                group.Label(f"Best {record['strokes']} strokes, par {hole.par}", left, y + 48, assets.CREAM, align=0)
            else:
                group.Label(f"Rival: {hole.rival}" if unlocked else "Win the hole before it", left, y + 48, (190, 214, 190) if unlocked else assets.GREY, align=0)
        group.Button("Back", -258, 162, self.Back, 90)
        name = session.Handicap()[0]
        group.Button(f"Handicap: {name}", -110, 162, self.ChangeHandicap, 160)
        group.Label(HANDICAP_LINES[session.settings["handicap"]], -20, 162, assets.CREAM, align=0)

    def ChangeHandicap(self):
        session.settings["handicap"] = (session.settings["handicap"] + 1) % len(session.HANDICAPS)
        session.Save()
        self.Show()

    def Play(self, index):
        session.holeIndex = index
        self.scene.curtain.Leave(BattleScene)


class ScorecardScene(Scene):
    def __init__(self):
        super().__init__()
        self.name = "Scorecard"
        self.curtain = TransitionSystem()
        self.systems = [SetUpRenderer(), SoundSystem("menu"), UISystem(), ClickSystem(), ScorecardSystem(), self.curtain]

    def Init(self):
        back = assets.Image("title").copy()
        back.fill((90, 90, 110), special_flags=pygame.BLEND_RGB_MULT)
        Group(self).Picture(back, 0, 0, ORDER_COURSE)
        super().Init()
