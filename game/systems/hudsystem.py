import pygame

from engine.constants import ALIGN_CENTERRIGHT
from engine.ecs import EntitySystem, Scene
from game.assets import GetFrames
from game.components.stitchcomponents import NightmareComponent
from game.constants import CORAL, CREAM, HALF_HEIGHT, HALF_WIDTH, INK, MAX_LIVES, MUSTARD, ORDER_HUD, PINK, \
    SCREEN_HEIGHT, SCREEN_WIDTH
from game.notions import NOTIONS
from game.prefabs.stitchprefabs import ShowSurface
from game.prefabs.uiprefabs import CreateLabel


class HudSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self._canvas = None
        self._score = None
        self._clock = None
        self._shownScore = 0.0
        self._lastLives = MAX_LIVES
        self._livesFlash = 0.0

    def OnEnable(self, currentScene : Scene):
        self._canvas = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        currentScene.CreateEntity("HudCanvas", [0, 0], [ShowSurface(self._canvas, ORDER_HUD - 1, True)])
        self._score = CreateLabel(currentScene, "0", (HALF_WIDTH - 5, 9 - HALF_HEIGHT), 8, CREAM, ALIGN_CENTERRIGHT)
        self._clock = CreateLabel(currentScene, "", (0, 9 - HALF_HEIGHT), 8, MUSTARD)

    def Update(self, currentScene : Scene):
        run, canvas = currentScene.run, self._canvas
        canvas.fill((0, 0, 0, 0))
        if run.lives != self._lastLives:
            self._livesFlash = 0.8
            self._lastLives = run.lives
        self._livesFlash = max(0, self._livesFlash - self.game.deltaTime)
        full, empty = GetFrames("paw", 2)
        for i in range(MAX_LIVES):
            bounce = -2 if self._livesFlash > 0 and int(self._livesFlash * 12 + i) % 2 else 0
            canvas.blit(full if i < run.lives else empty, (3 + i * 11, 3 + bounce))

        self._shownScore += (run.score - self._shownScore) * min(1, self.game.deltaTime * 10)
        self._score.SetText(str(run.score if run.score - self._shownScore < 1 else int(self._shownScore)))
        self._clock.SetText("" if currentScene.hours.state == "title" else run.hourName)

        # How much of the hour is left, as a line of stitching.
        progress = currentScene.hours.GetProgress()
        for i in range(12 if currentScene.hours.state != "title" else 0):
            x = HALF_WIDTH - 36 + i * 6
            pygame.draw.rect(canvas, INK, (x - 1, 15, 6, 4))
            pygame.draw.rect(canvas, MUSTARD if i < progress * 12 else (92, 80, 136), (x, 16, 4, 2))

        boss = next((n for n in currentScene.components[NightmareComponent] if n.isBoss), None)
        if boss:
            left = HALF_WIDTH - boss.maxHealth * 7
            for i in range(boss.maxHealth):
                center = (left + i * 14 + 7, SCREEN_HEIGHT - 10)
                alive = i < boss.health
                pygame.draw.circle(canvas, INK, center, 6)
                pygame.draw.circle(canvas, CORAL if alive else (74, 62, 110), center, 5)
                for x, y in ((-2, -2), (1, -2), (-2, 1), (1, 1)):
                    pygame.draw.rect(canvas, INK, (center[0] + x, center[1] + y, 1, 1))
        if run.yarnTime > 0:
            pygame.draw.rect(canvas, INK, (HALF_WIDTH - 31, SCREEN_HEIGHT - 24, 62, 5))
            pygame.draw.rect(canvas, PINK, (HALF_WIDTH - 30, SCREEN_HEIGHT - 23, int(60 * run.yarnTime / 9), 3))
        for i, notion in enumerate(key for key, count in run.notions.items() for _ in range(count) if key != "fish"):
            icon = pygame.transform.scale(GetFrames("icon_" + NOTIONS[notion][0])[0], (12, 12))
            icon.set_alpha(200)
            canvas.blit(icon, (4 + i * 13, SCREEN_HEIGHT - 16))

