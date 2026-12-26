"""Builds the entities of a night."""
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.datatypes.assetmanager import assets
from game.hushpuppies.assets import Art
from game.hushpuppies.components.actors import CatComponent, DepthComponent, DogComponent, ItemComponent
from game.hushpuppies.components.kitchen import DoorComponent, StationComponent
from game.hushpuppies.constants import TILE, TileCentre
from game.hushpuppies.content.grid import FURNITURE


def Renderer(name=None):
    """A renderer that takes bare surfaces, which are shared and cost nothing to swap."""
    renderer = SpriteRenderer(None)
    renderer.sprite = Art(name) if name else None
    return renderer


def CreateCat(entity, currentScene):
    entity.name = "Cat"
    body, held = Renderer("cat0_down_walk0"), Renderer()
    body.offset = [0, -7]
    held.offset = [0, -20]
    cat = CatComponent(body, held)
    currentScene.AddComponents([body, held, cat, DepthComponent([body, held])], entity)
    return entity


assets.prefabs["cat"] = CreateCat


def CreateDog(currentScene, breed, sleeper, route):
    body = Renderer(f"dog_{breed}_idle0")
    body.offset = [0, -5]
    dog = DogComponent(breed, route, sleeper, body)
    currentScene.CreateEntity("Dog " + breed, TileCentre(*route[0]), [body, dog, DepthComponent([body])])
    return dog


def CreateItem(currentScene, item, start, end, duration):
    body = Renderer(item.sprite)
    body.offset = [0, -3]
    component = ItemComponent(item, body, start[:], end[:], duration)
    currentScene.CreateEntity("Item " + item.name, start[:], [body, component, DepthComponent([body], bias=-2)])
    return component


def CreateStation(currentScene, kind, tile, ingredient):
    art = {"crate": "crate", "hatch": None, "stove": "stove", "fan": "fan_off"}.get(kind, kind)
    body = Renderer(art)
    if body.sprite:     # Stand it on the bottom of its tile
        body.offset = [0, TILE // 2 - body.sprite.get_height() / 2]
    station = StationComponent(kind, tile, body, ingredient)
    renderers = [body]
    if kind == "crate":
        label = Renderer("food_" + ingredient)
        label.offset = [0, -4]
        renderers.append(label)
    elif kind in ("counter", "board"):
        station.itemRenderer = Renderer()
        station.itemRenderer.offset = [0, -8]
        renderers.append(station.itemRenderer)
    currentScene.CreateEntity("Station " + kind, TileCentre(*tile),
                              renderers + [station, DepthComponent(renderers, static=True)])
    return station


def CreateFurniture(currentScene, char, tile, isLeft, isRight):
    """Shelves, tables and so on. Tables and sofas join up with their neighbours."""
    name = FURNITURE[char]
    if char == "Q":
        name += "_l" if not isLeft else "_r" if not isRight else "_m"
    body = Renderer(name)
    body.offset = [0, TILE // 2 - body.sprite.get_height() / 2]
    currentScene.CreateEntity("Furniture " + name, TileCentre(*tile), [body, DepthComponent([body], static=True)])


def CreateDoor(currentScene, tile, isOpen, isVertical):
    side = "v" if isVertical else "h"
    body = Renderer(f"door_{side}_shut")
    body.offset = [0, TILE // 2 - body.sprite.get_height() / 2]
    door = DoorComponent(tile, isOpen, body, isVertical)
    currentScene.CreateEntity("Door", TileCentre(*tile), [body, door, DepthComponent([body], bias=-6, static=True)])
    return door
