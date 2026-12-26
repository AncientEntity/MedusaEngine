# Reading, writing and creating things from scene files (.scene). See engine/scenes/filescene.py for the scene itself.
#
# A scene file is JSON. Python objects are referenced by name:
#   Components, systems and sprite sheets:  "game.systems.playersystem:PlayerSystem"  (module:variable)
#   Prefabs:                                "game.prefabs:player"                      (module that defines it:prefab name)
#   Sprites:                                "game/art/crate.png" or "game.assets:dungeonTileSet[crate]" (sheet[sprite name])
# Property values are plain JSON, except for those handled in EncodeValue/DecodeValue.
import copy
import importlib
import inspect
import json
import os

import pygame

from engine.datatypes.assetmanager import assets
from engine.datatypes.sprites import AnimatedSprite, Sprite
from engine.ecs import Component

SCENE_FILE_VERSION = 1
SCENE_FILE_EXTENSION = ".scene"

unsavedScenes = {} # {path : data}. The editor puts scenes with unsaved changes here, they are used instead of the file.


def LoadSceneData(path):
    if path in unsavedScenes:
        return copy.deepcopy(unsavedScenes[path])
    with open(path, "r", encoding="utf-8") as sceneFile:
        data = json.load(sceneFile)
    if data.get("version", 0) > SCENE_FILE_VERSION:
        raise ValueError(f"{path} was made with a newer version of the engine")
    return data

def SaveSceneData(path, data):
    # Written to a temporary file first, so a crash can't leave a half written scene behind.
    temporaryPath = path + ".tmp"
    with open(temporaryPath, "w", encoding="utf-8") as sceneFile:
        json.dump(data, sceneFile, indent=2)
        sceneFile.write("\n")
    os.replace(temporaryPath, path)

# ---- References ----

def GetReference(classObject):
    return f"{classObject.__module__}:{classObject.__name__}"

def FindReference(reference):
    moduleName, name = reference.split(":", 1)
    return getattr(importlib.import_module(moduleName), name)

def InstantiatePrefab(reference, scene, position):
    moduleName, prefabName = reference.split(":", 1)
    importlib.import_module(moduleName) # Prefabs get registered when their module is imported.
    entity = assets.Instantiate(prefabName, scene, position=list(position))
    entity.position = list(position) # The prefab may have changed it.
    return entity

def LoadSpriteSurface(reference):
    if reference.endswith("]"):
        sheetReference, spriteName = reference[:-1].split("[", 1)
        return FindReference(sheetReference).sprites[spriteName]
    return pygame.image.load(reference)

# ---- Values ----

def EncodeValue(value):
    if isinstance(value, tuple):
        return {"$tuple": [EncodeValue(item) for item in value]}
    if isinstance(value, list):
        return [EncodeValue(item) for item in value]
    if isinstance(value, (pygame.Rect, pygame.FRect)):
        return {"$rect": list(value)}
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    raise TypeError(f"{type(value).__name__} can't be saved in a scene file")

def DecodeValue(value):
    if isinstance(value, list):
        return [DecodeValue(item) for item in value]
    if isinstance(value, dict):
        if "$tuple" in value:
            return tuple(DecodeValue(item) for item in value["$tuple"])
        if "$rect" in value:
            return pygame.Rect(value["$rect"])
        if "$sprite" in value:
            return Sprite(LoadSpriteSurface(value["$sprite"]))
        if "$animation" in value:
            return AnimatedSprite([LoadSpriteSurface(frame) for frame in value["$animation"]], value["fps"])
        raise ValueError(f"Unknown value in scene file: {value}")
    return value

# ---- Components and systems ----

def GetConstructorParameters(classObject):
    parameters = list(inspect.signature(classObject.__init__).parameters.values())[1:] # Without self
    return [parameter for parameter in parameters if parameter.kind not in (parameter.VAR_POSITIONAL, parameter.VAR_KEYWORD)]

# If the parameter is another component of the same entity (ie ButtonComponent's spriteRenderer).
def IsSiblingParameter(parameter):
    return isinstance(parameter.annotation, type) and issubclass(parameter.annotation, Component)

# properties are encoded. getSibling is a function that takes a component class and returns the entity's component.
def CreateObject(classObject, properties, getSibling=lambda componentClass: None):
    remaining = dict(properties)
    arguments = {}
    for parameter in GetConstructorParameters(classObject):
        if parameter.name in remaining:
            arguments[parameter.name] = DecodeValue(remaining.pop(parameter.name))
        elif IsSiblingParameter(parameter):
            arguments[parameter.name] = getSibling(parameter.annotation)
        elif parameter.name in getattr(classObject, "sceneDefaults", {}):
            arguments[parameter.name] = classObject.sceneDefaults[parameter.name]
        elif parameter.default is parameter.empty:
            arguments[parameter.name] = None

    created = classObject(**arguments)
    for name, value in remaining.items():
        SetProperty(created, name, DecodeValue(value))
    return created

def SetProperty(target, name, value):
    setter = getattr(target, "Set" + name[0].upper() + name[1:], None)
    if hasattr(target, name):
        setattr(target, name, value)
    elif callable(setter): # ie "color" with SetColor
        setter(value)
    elif hasattr(target, "_" + name): # ie "anchor" with _anchor
        setattr(target, "_" + name, value)
    else:
        raise AttributeError(f"{type(target).__name__} has no property named {name}")

def GetProperty(target, name):
    return getattr(target, name) if hasattr(target, name) else getattr(target, "_" + name, None)
