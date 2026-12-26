import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.datatypes.assetmanager import assets
from engine.ecs import Entity, Scene
from game.leadthemhome.assets import Frame
from game.leadthemhome.components.seacomponents import FlareComponent, GlowComponent, MonsterComponent, ReefComponent, SHIPS, ShipComponent
from game.leadthemhome.constants import ORDER_WORLD


def WorldSprite(name):
    """AtmosphereSystem keeps renderers with ySort in order, so that nearer things are drawn in front."""
    renderer = SpriteRenderer(Frame(name), ORDER_WORLD)
    renderer.ySort = True
    return renderer


def CreateLighthouse(entity: Entity, currentScene: Scene):
    entity.name = "Lighthouse"
    renderer = WorldSprite("lighthouse")
    renderer.offset = [0, -30]  # The position is the middle of the rock
    currentScene.AddComponents([renderer], entity)
    return entity


def CreateReef(entity: Entity, currentScene: Scene):
    entity.name = "Reef"
    index = random.randrange(4)
    renderer = WorldSprite(f"reef_{index}")
    renderer.offset = [0, -renderer.sprite.get_height() / 2 + 6]
    currentScene.AddComponents([renderer, ReefComponent((9, 12, 8, 14)[index]),
                                GlowComponent(20, (44, 52, 70), (0, -4))], entity)
    return entity


def _ShipPrefab(kind):
    def Create(entity: Entity, currentScene: Scene):
        entity.name = kind
        ship = ShipComponent(kind, 0.0)
        components = [WorldSprite(SHIPS[kind].sprite), ship, GlowComponent(15, SHIPS[kind].lantern, (0, 2), 0.1)]
        if kind == "plague":
            components.append(MonsterComponent("plague"))
        currentScene.AddComponents(components, entity)
        return entity
    return Create


def _MonsterPrefab(kind, sprite, glow=None):
    def Create(entity: Entity, currentScene: Scene):
        entity.name = kind
        components = [WorldSprite(sprite), MonsterComponent(kind)]
        if glow:
            components.append(GlowComponent(*glow))
        currentScene.AddComponents(components, entity)
        return entity
    return Create


def CreateTentacle(entity: Entity, currentScene: Scene):
    entity.name = "Tentacle"
    renderer = WorldSprite("tentacle_0")
    renderer.offset = [0, -16]
    reef = ReefComponent(7)
    reef.solid = False
    currentScene.AddComponents([renderer, reef], entity)
    return entity


def CreateFlare(entity: Entity, currentScene: Scene):
    entity.name = "Flare"
    currentScene.AddComponents([FlareComponent(8.0)], entity)
    return entity


assets.prefabs["lighthouse"] = CreateLighthouse
assets.prefabs["reef"] = CreateReef
assets.prefabs["tentacle"] = CreateTentacle
assets.prefabs["flare"] = CreateFlare
for _kind in SHIPS:
    assets.prefabs[_kind] = _ShipPrefab(_kind)
assets.prefabs["husk"] = _MonsterPrefab("husk", "husk_0")
assets.prefabs["moth"] = _MonsterPrefab("moth", "moth_0")
assets.prefabs["siren"] = _MonsterPrefab("siren", "siren_0", (30, (150, 100, 55), (0, 2), 0.08))
assets.prefabs["spit"] = _MonsterPrefab("spit", "spit_0", (12, (40, 90, 40)))
assets.prefabs["heart"] = _MonsterPrefab("heart", "heart_0", (52, (90, 40, 30)))
assets.prefabs["eye"] = _MonsterPrefab("eye", "eye_0", (26, (80, 50, 25)))


def SpawnShip(scene, kind, position, target):
    entity = assets.Instantiate(kind, scene, position=position)
    entity.GetComponent(ShipComponent).heading = math.atan2(target[1] - position[1], target[0] - position[0])
    return entity

