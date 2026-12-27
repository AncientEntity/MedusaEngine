"""Components. Data only; the systems hold the logic."""
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import Component
from game.undermost.constants import BLUEPRINTS, MAX_HEARTS, TILE


class CanvasRenderer(SpriteRenderer):
    """Calls draw(target, renderingSystem) at its place in the draw order."""
    def __init__(self, draw, drawOrder):
        super().__init__(None, drawOrder)
        self.draw = draw


class PlayerComponent(Component):
    def __init__(self):
        super().__init__()
        self.velocity = [0.0, 0.0]
        self.maxHearts = MAX_HEARTS
        self.hearts = MAX_HEARTS
        self.steam = 1.0        # 0 to 1
        self.grounded = False
        self.climbing = False
        self.clinging = False
        self.jetting = False
        self.facingLeft = False
        self.invulnerable = 0.0
        self.healTimer = 0.0
        self.dead = 0.0         # Seconds until the next miner takes over
        self.aim = (1.0, 0.0)
        self.digging = False
        self.digTarget = None   # Tile (x, y)
        self.digSoundTimer = 0.0
        self.animTime = 0.0


class BuildingComponent(Component):
    def __init__(self, kind, x, y):
        super().__init__()
        self.kind = kind
        self.x, self.y = x, y   # Top left tile
        self.blueprint = BLUEPRINTS[kind]
        self.broken = False
        self.staffed = self.blueprint.workers == 0
        self.workers = []
        self.timer = 0.0
        self.unsupported = 0.0
        self.fallen = 0
        self.age = 0.0
        self.spent = self.blueprint.cost

    def Cells(self):
        w, h = self.blueprint.size
        return [(self.x + dx, self.y + dy) for dx in range(w) for dy in range(h)]

    def Center(self):
        return (self.x + self.blueprint.size[0] / 2) * TILE, (self.y + self.blueprint.size[1] / 2) * TILE

    def Works(self):
        return self.staffed and not self.broken


class CitizenComponent(Component):
    def __init__(self, look):
        super().__init__()
        self.look = look
        self.home : BuildingComponent = None
        self.job : BuildingComponent = None
        self.at : BuildingComponent = None  # Building they are walking about in
        self.path = []                      # Tiles still to walk through
        self.goal : BuildingComponent = None
        self.wait = 1.0
        self.targetX = None
        self.homeless = 0.0
        self.facingLeft = False
        self.animTime = 0.0
        self.cheering = False


class BoulderComponent(Component):
    def __init__(self):
        super().__init__()
        self.shake = 0.55
        self.velocity = 0.0
