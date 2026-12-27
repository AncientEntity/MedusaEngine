import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem
from game.components.wanderer import WandererComponent
from game.core.ghostart import GhostFrame
from game.core.gfx import *
from game.core.keys import Keys, LETTER_KEYS
from game.core.sound import Play
from game.data.guests import GUESTS

TITLE = "OUT OF SORTS"


class TitleSystem(EntitySystem):
    """The sign, whose letters drop in and hop when their key is pressed, and the ghosts in the street."""
    def __init__(self):
        super().__init__([WandererComponent])
        self.removeOnHeadless = True
        self.time = 0
        self.landed = 0
        self.hops = {}      # Index in TITLE to seconds since its key was pressed

    def Update(self, currentScene):
        dt = self.game.deltaTime
        self.time += dt
        # Runs before MenuSystem, which clears the keys
        if not currentScene.paused:
            for key in Keys.down:
                for i, char in enumerate(TITLE):
                    if LETTER_KEYS.get(key) == char:
                        self.hops[i] = 0
                if key in LETTER_KEYS:
                    Play("clack")
        self.hops = {i: t + dt for i, t in self.hops.items() if t < 0.5}
        landed = sum(1 for i, char in enumerate(TITLE) if char != " " and self.time > self.LandTime(i))
        if landed > self.landed:
            self.landed = landed
            Play("clack", 0.8)

        for ghost in currentScene.components[WandererComponent]:
            ghost.time += dt
            ghost.x += ghost.speed * dt
            if not -60 < ghost.x < W + 60:
                guest = random.choice(GUESTS)
                ghost.kind, ghost.hat = guest.kind, guest.hat
                ghost.speed = -ghost.speed
            ghost.parentEntity.position = [round(ghost.x - W / 2), round(128 + math.sin(ghost.time * 1.7) * 4)]
            frame = GhostFrame(ghost.kind, ghost.hat, "happy" if self.hops else "calm", int(ghost.time * 5) % 4)
            ghost.parentEntity.GetComponent(SpriteRenderer).sprite = frame

    def LandTime(self, i):
        return 0.55 + i * 0.09

    def Key(self):
        return min(self.time, 3), tuple(self.hops.items())

    def Draw(self, surface):
        x = (surface.get_width() - (10 * 40 + 2 * 22)) // 2
        for i, char in enumerate(TITLE):
            if char == " ":
                x += 22
                continue
            t = self.time - self.LandTime(i) + 0.3
            if t > 0:
                y = 14 - (1 - min(1, t / 0.3)) ** 2 * 70
                if i in self.hops:
                    y -= math.sin(min(1, self.hops[i] / 0.35) * math.pi) * 10
                tile = pygame.Surface((19, 22), pygame.SRCALPHA)
                Sort(tile, char, 0, 0, 19, 22, face=PAPER if i % 2 else LEAD_LIGHT, body=PAPER_DARK if i % 2 else LEAD,
                     ink=RED if i % 2 else INK)
                surface.blit(pygame.transform.scale_by(tile, 2), (x, y))
            x += 40
