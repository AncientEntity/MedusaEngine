import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.keeptime.constants import CELL, COLUMNS, FromTopLeft, GRID_HEIGHT, GRID_LEFT, GRID_TOP, ORDER_GROUND, STEPS_PER_BEAT
from game.keeptime.performance import LOST


class ConductorSystem(EntitySystem):
    """
    Keeps time. There are two clocks, both counted in sixteenths:
    the pulse, which never stops and moves the rests, and the playhead, which plays the instruments and can be held.
    """
    def __init__(self):
        super().__init__([])
        self.pulse = 0
        self.head = -1          # The last step the playhead landed on
        self.fraction = 0.0     # How far through the current pulse it is
        self.heldSteps = 0      # Pulses until the playhead moves again
        self.speed = 1.0        # Slows down to nothing when the player loses
        self.onPulse = []       # Functions called with the pulse. In order: rests move before notes are played
        self.onHead = []
        self._heads = []

    @property
    def column(self):
        return self.head % COLUMNS

    def StepSeconds(self, stage):
        return 60 / stage.movement.tempo / STEPS_PER_BEAT

    def Hold(self, steps):
        self.heldSteps = steps

    def OnEnable(self, currentScene: Scene):
        self.MakeHeads(currentScene)

    def MakeHeads(self, scene):
        for color in ((214, 66, 66), (232, 170, 60)):
            width, height = CELL + 8, GRID_HEIGHT + 20
            surface = pygame.Surface((width, height), pygame.SRCALPHA)
            for x in range(width - 3):
                pygame.draw.line(surface, color + (int(84 * (x / width) ** 2),), (x, 0), (x, height))
            pygame.draw.rect(surface, color, (width - 4, 0, 4, height))
            pygame.draw.polygon(surface, color, [(width - 12, 0), (width, 0), (width, 12)])
            renderer = SpriteRenderer(None, ORDER_GROUND)
            renderer.sprite = surface
            scene.CreateEntity("Playhead", [0, 0], [renderer])
            self._heads.append(renderer)

    def Update(self, currentScene: Scene):
        stage = currentScene.stage
        if not stage.paused:
            if stage.phase == LOST:
                self.speed = max(0, self.speed - self.game.deltaTime * 0.4)
            self.fraction += self.game.deltaTime * self.speed / self.StepSeconds(stage)
            while self.fraction >= 1:
                self.fraction -= 1
                self.Step()
        self.PlaceHeads(stage)

    def Step(self):
        self.pulse += 1
        moved = self.heldSteps == 0
        if moved:
            self.head += 1
        else:
            self.heldSteps -= 1
        for function in self.onPulse:
            function(self.pulse)
        if moved:
            for function in self.onHead:
                function(self.head)

    def PlaceHeads(self, stage):
        # The line reaches the middle of a column as its notes play
        smooth = self.head + 0.5 + (self.fraction if self.heldSteps == 0 else 0)
        for i, renderer in enumerate(self._heads):
            column = (smooth + i * COLUMNS / 2) % COLUMNS
            renderer.enabled = i == 0 or stage.fortissimo > 0
            renderer.parentEntity.position = FromTopLeft(GRID_LEFT + column * CELL - CELL / 2 - 2,
                                                         GRID_TOP + GRID_HEIGHT / 2)
