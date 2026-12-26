import pygame

from engine.ecs import EntitySystem
from engine.input import Input
from engine.systems.renderer import RenderingSystem
from game.tilldeath.assets import BONE, BONE_DARK, INK, MAUVE, NIGHT, SCREEN_HEIGHT, SCREEN_WIDTH, STRAW, WHITE, YELLOW, Art, Panel
from game.tilldeath.entities import CreateSprite
from game.tilldeath.logic.levels import LEVELS, SEASONS
from game.tilldeath.logic.movement import Terrain
from game.tilldeath.pixelfont import RenderText
from game.tilldeath.save import save
from game.tilldeath.scenes.fieldscene import FieldScene
from game.tilldeath.scenes.jamscene import JamScene
from game.tilldeath.sound import audio
from game.tilldeath.terrainart import DrawThumbnail

CARD_WIDTH, CARD_HEIGHT = 98, 60
COLUMN_X = [66 + i * 116 for i in range(4)]
ROW_Y = [73, 137, 201]
BUTTONS = ((60, "Menu"), (420, "The stall"))
BUTTON_Y = 254


class AlmanacSystem(EntitySystem):
    """Twelve fields, one column for each season. Selections 0 to 11 are fields, 12 is Menu and 13 is the stall."""
    def __init__(self):
        super().__init__()
        self.selected = FieldScene.levelIndex
        self.cards = []
        self.buttons = []
        self.time = 0.0
        self._lastMouse = None
        self._mouseWasDown = True

    def OnEnable(self, currentScene):
        self.scene = currentScene
        CreateSprite(currentScene, "Title", RenderText("THE ALMANAC", STRAW, 2), (SCREEN_WIDTH / 2, 14), 10)
        coins = RenderText(str(save.Coins()), YELLOW)
        CreateSprite(currentScene, "Coin", Art("coin"), (SCREEN_WIDTH - 50, 14), 10)
        CreateSprite(currentScene, "Coins", coins, (SCREEN_WIDTH - 41 + coins.get_width() / 2, 14), 10)
        CreateSprite(currentScene, "Star", Art("star"), (16, 14), 10)
        stars = RenderText(f"{save.Stars()}/36", YELLOW)
        CreateSprite(currentScene, "Stars", stars, (25 + stars.get_width() / 2, 14), 10)
        for season, name in enumerate(SEASONS):
            CreateSprite(currentScene, "Season", RenderText(name.upper(), BONE), (COLUMN_X[season], 34), 10)
        for index in range(12):
            entity, renderer = CreateSprite(currentScene, "Field Card", None, self._CardPosition(index), 10)
            self.cards.append((entity, renderer, self._DrawCard(index, False), self._DrawCard(index, True)))
        for x, _ in BUTTONS:
            self.buttons.append(CreateSprite(currentScene, "Button", None, (x, BUTTON_Y), 10)[1])
        self.details = CreateSprite(currentScene, "Details", None, (SCREEN_WIDTH / 2, BUTTON_Y), 10)[1]

    def _CardPosition(self, index):
        return COLUMN_X[index // 3], ROW_Y[index % 3]

    def _DrawCard(self, index, selected):
        level = LEVELS[index]
        unlocked = save.Unlocked(index)
        card = Panel(CARD_WIDTH, CARD_HEIGHT, NIGHT, STRAW if selected else BONE_DARK, 255).copy()
        thumbnail = DrawThumbnail(Terrain(level["rows"]), level["season"]).copy()
        if not unlocked:
            thumbnail.fill((60, 50, 80), special_flags=pygame.BLEND_RGB_MULT)
        card.blit(thumbnail, (4, 5))
        if unlocked:
            pygame.draw.rect(card, INK, (4, 44, 90, 12))
            for i, earned in enumerate(save.Field(index)["stars"]):
                card.blit(Art("star" if earned else "star_empty"), (32 + i * 12, 45))
            card.blit(RenderText(str(index + 1), WHITE), (6, 6))
        else:
            card.blit(pygame.transform.scale2x(Art("lock")), (CARD_WIDTH // 2 - 9, CARD_HEIGHT // 2 - 9))
        return card.convert_alpha()

    def Update(self, currentScene):
        self.time += self.game.deltaTime
        if currentScene.transition.closing:
            return
        old = self.selected
        self._Navigate()
        clicked = self._Mouse()
        if self.selected != old:
            audio.Play("move")

        for index, (entity, renderer, plain, chosen) in enumerate(self.cards):
            active = index == self.selected
            renderer.sprite = chosen if active else plain
            entity.position[1] = self._CardPosition(index)[1] - (2 if active and int(self.time * 3) % 2 else 0)
        for i, renderer in enumerate(self.buttons):
            active = self.selected == 12 + i
            text = RenderText(BUTTONS[i][1], INK if active else BONE, outline=None if active else INK)
            panel = Panel(86, 18, STRAW if active else NIGHT).copy() if (self.selected, old) else None
            panel.blit(text, (43 - text.get_width() // 2, 9 - text.get_height() // 2 + 1))
            renderer.sprite = panel
        if self.selected != old or self.details.sprite is None:
            self.details.sprite = self._Describe()

        if Input.KeyDown(pygame.K_ESCAPE):
            audio.Play("back")
            currentScene.ToMenu()
        elif clicked or Input.KeyDown(pygame.K_RETURN) or Input.KeyDown(pygame.K_SPACE) or Input.KeyDown(pygame.K_x):
            self._Choose()

    def _Navigate(self):
        s = self.selected
        right = (Input.KeyDown(pygame.K_RIGHT) or Input.KeyDown(pygame.K_d)) - (Input.KeyDown(pygame.K_LEFT) or Input.KeyDown(pygame.K_a))
        down = (Input.KeyDown(pygame.K_DOWN) or Input.KeyDown(pygame.K_s)) - (Input.KeyDown(pygame.K_UP) or Input.KeyDown(pygame.K_w))
        if s >= 12:
            if right:
                s = 25 - s
            if down < 0:
                s = 2 if s == 12 else 11
        else:
            if right:
                s = (s + 3 * right) % 12
            if down > 0:
                s = s + 1 if s % 3 < 2 else (12 if s < 6 else 13)
            elif down < 0 and s % 3:
                s -= 1
        self.selected = s

    def _Mouse(self):
        x, y = RenderingSystem.instance.screenMousePosition
        x, y = x + SCREEN_WIDTH / 2, y + SCREEN_HEIGHT / 2
        hovered = None
        for index in range(12):
            cardX, cardY = self._CardPosition(index)
            if abs(x - cardX) < CARD_WIDTH / 2 and abs(y - cardY) < CARD_HEIGHT / 2:
                hovered = index
        for i, (buttonX, _) in enumerate(BUTTONS):
            if abs(x - buttonX) < 43 and abs(y - BUTTON_Y) < 9:
                hovered = 12 + i
        moved = self._lastMouse is not None and self._lastMouse != (x, y)
        self._lastMouse = (x, y)
        down = Input.MouseButtonPressed(0)
        clicked = down and not self._mouseWasDown and hovered is not None
        self._mouseWasDown = down
        if hovered is not None and (moved or clicked):
            self.selected = hovered
        return clicked

    def _Describe(self):
        if self.selected == 12:
            text = "Back to the title."
        elif self.selected == 13:
            text = "Spend coins on upgrades and hats."
        elif not save.Unlocked(self.selected):
            text = "Clear the field before this one first."
        else:
            level, best = LEVELS[self.selected], save.Field(self.selected)
            text = level["name"]
            if best["stars"][0]:
                text += f"\nBest: {best['days']} day{'s' if best['days'] != 1 else ''}, {best['time']:.1f}s, {best['value']} coins"
            else:
                text += f"\nQuota {level['quota']} in {level['days'] + save.Upgrade('calendar')} days"
        return RenderText(text, WHITE)

    def _Choose(self):
        if self.selected == 12:
            audio.Play("back")
            self.scene.ToMenu()
        elif self.selected == 13:
            audio.Play("confirm")
            from game.tilldeath.scenes.stallscene import StallScene
            self.scene.GoTo(StallScene)
        elif save.Unlocked(self.selected):
            audio.Play("confirm")
            FieldScene.levelIndex = self.selected
            x, y = self._CardPosition(self.selected)
            self.scene.GoTo(FieldScene, (x, y))
        else:
            audio.Play("deny")


class AlmanacScene(JamScene):
    def __init__(self):
        super().__init__()
        self.name = "Almanac"
        self.FinishSystems([AlmanacSystem()])

    def Init(self):
        self.CreateSky(LEVELS[FieldScene.levelIndex]["season"])
        audio.Music("menu")
        audio.Duck(1.0)
        super().Init()

    def ToMenu(self):
        from game.tilldeath.scenes.menuscene import MenuScene
        self.GoTo(MenuScene)
