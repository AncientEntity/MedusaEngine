"""Everything that can lie, creep or crawl on the quilt. Spawn with assets.Instantiate(name, scene, position=[x, y])."""
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.datatypes.assetmanager import assets
from engine.ecs import Entity, Scene
from game.assets import GetFrames
from game.components.stitchcomponents import CatComponent, LoopableComponent, NeedleComponent, NightmareComponent, \
    PickupComponent
from game.constants import ORDER_BLANKET, ORDER_BOSS, ORDER_CAT, ORDER_NIGHTMARE, ORDER_PICKUP

NIGHTMARES = {
    # kind: (art, health, radius, speed, damage, points, is a boss)
    "cucumber": ("cucumber", 1, 8, 13, 1, 10, False),
    "flea": ("flea", 1, 4, 19, 1, 8, False),
    "sockleft": ("sockleft", 1, 7, 12, 1, 12, False),
    "sockright": ("sockright", 1, 7, 12, 1, 12, False),
    "scissors": ("scissors", 1, 8, 32, 0, 25, False),
    "spray": ("spray", 1, 8, 17, 1, 25, False),
    "drop": ("drop", 1, 4, 42, 1, 3, False),
    "dog": ("dog", 2, 11, 15, 2, 30, False),
    "duck": ("duck", 1, 7, 18, 1, 8, False),
    "vacuum": ("vacuum", 5, 20, 26, 2, 150, True),
    "bath": ("bath", 9, 25, 7.5, 3, 300, True),
}


def ShowSurface(surface, drawOrder, screenSpace=False):
    """A renderer that uses the surface itself, not a copy, so it can be swapped or drawn on every frame for free."""
    renderer = SpriteRenderer(None, drawOrder, screenSpace)
    renderer.sprite = surface
    return renderer


def _DefineNightmare(kind, stats):
    def CreateNightmare(entity : Entity, currentScene : Scene):
        entity.name = "Nightmare " + kind
        nightmare = NightmareComponent(kind, stats)
        currentScene.AddComponents([
            nightmare,
            LoopableComponent(currentScene.nightmares.OnLooped, nightmare.radius),
            ShowSurface(GetFrames(stats[0], 2)[0], ORDER_BOSS if nightmare.isBoss else ORDER_NIGHTMARE)], entity)
        return entity
    assets.prefabs[kind] = CreateNightmare


for _kind, _stats in NIGHTMARES.items():
    _DefineNightmare(_kind, _stats)


def CreateNeedle(entity : Entity, currentScene : Scene):
    entity.name = "Needle"
    currentScene.AddComponent(NeedleComponent(), entity)
    return entity


def CreateCat(entity : Entity, currentScene : Scene):
    """The blanket is a second renderer on the same entity, switched on when the cat is tucked in."""
    entity.name = "Cat"
    blanket = ShowSurface(GetFrames("blanket")[0], ORDER_BLANKET)
    blanket.enabled = False
    currentScene.AddComponents([CatComponent(), ShowSurface(GetFrames("cat", 3)[0], ORDER_CAT), blanket,
                                LoopableComponent(currentScene.cats.OnLooped)], entity)
    return entity


def _DefinePickup(kind):
    def CreatePickup(entity : Entity, currentScene : Scene):
        entity.name = "Pickup " + kind
        currentScene.AddComponents([PickupComponent(kind), LoopableComponent(currentScene.pickups.OnLooped, 4),
                                    ShowSurface(GetFrames(kind, 2)[0], ORDER_PICKUP)], entity)
        return entity
    assets.prefabs[kind] = CreatePickup


_DefinePickup("fish")
_DefinePickup("yarn")
assets.prefabs["needle"] = CreateNeedle
assets.prefabs["cat"] = CreateCat
