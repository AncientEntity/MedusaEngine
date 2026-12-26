# Reading, writing and creating things from scene files (.scene) and prefab files (.prefab). See engine/scenes/filescene.py
# for the scene itself. Prefabs are created with assets.Instantiate or assets.NetInstantiate, using the path as the name.
#
# Both are JSON. A prefab file has the name and components of an entity, in the same format as an entity in a scene file. Python objects are referenced by name:
#   Components, systems and sprite sheets:  "game.systems.playersystem:PlayerSystem"  (module:variable)
#   Prefabs:                                "game/prefabs/player.prefab", or "module:name" for one registered in code
#   Sprites:                                "game/art/crate.png" or "game.assets:dungeonTileSet[crate]" (sheet[sprite name])
# Property values are plain JSON, except for those handled in EncodeValue/DecodeValue.
import copy
import importlib
import inspect
import json
import os
import posixpath

import pygame

from engine.datatypes.assetmanager import assets
from engine.datatypes.sprites import AnimatedSprite, Sprite
from engine.ecs import Component
from engine.logging import Log, LOG_WARNINGS

SCENE_FILE_VERSION = 1
SCENE_FILE_EXTENSION = ".scene"
PREFAB_FILE_EXTENSION = ".prefab"

unsavedScenes = {} # {path : data}. The editor puts scenes with unsaved changes here, they are used instead of the file.
unsavedPrefabs = {} # Same for prefabs.

# Prefabs can be created often while playing, so their files are only read once.
_prefabCache = {}
_surfaceCache = {}


def LoadSceneData(path):
    if path in unsavedScenes:
        return copy.deepcopy(unsavedScenes[path])
    return _ReadFile(path)

def LoadPrefabData(path):
    if path in unsavedPrefabs:
        return unsavedPrefabs[path]
    if path not in _prefabCache:
        # Clients and servers tell each other which prefabs to create, so don't let them read files from anywhere.
        if os.path.isabs(path) or ":" in path or "\\" in path or posixpath.normpath(path).startswith(".."):
            raise ValueError(f"Invalid prefab path: {path}")
        _prefabCache[path] = _ReadFile(path)
    return _prefabCache[path]

# Makes changed prefab and art files get read again.
def ClearCaches():
    _prefabCache.clear()
    _surfaceCache.clear()

def _ReadFile(path):
    with open(path, "r", encoding="utf-8") as openedFile:
        data = json.load(openedFile)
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
    prefabName = reference
    if ":" in reference:
        moduleName, prefabName = reference.split(":", 1)
        importlib.import_module(moduleName) # Prefabs get registered when their module is imported.
    entity = assets.Instantiate(prefabName, scene, position=list(position))
    entity.position = list(position) # The prefab may have changed it.
    return entity

def LoadSpriteSurface(reference):
    if reference.endswith("]"):
        sheetReference, spriteName = reference[:-1].split("[", 1)
        return FindReference(sheetReference).sprites[spriteName]
    if reference not in _surfaceCache:
        _surfaceCache[reference] = pygame.image.load(reference)
    return _surfaceCache[reference] # Sprites make their own copy.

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

# ---- Entities ----

# Adds the components of an entity in a scene or prefab file. Those that the entity already has from its prefab only get
# their properties changed. Returns them in the order of the file, with None for any that couldn't be created.
# attempt(description, func) returns the result of func, or None if it failed.
def AddComponents(componentsData, entity, scene, attempt):
    existing = {GetReference(type(component)): component for component in reversed(entity.components)}
    components = [None] * len(componentsData)

    # Components that need another component of the entity are created last.
    def NeedsSibling(index):
        componentClass = attempt(None, lambda: FindReference(componentsData[index]["type"]))
        return componentClass is not None and any(IsSiblingParameter(p) for p in GetConstructorParameters(componentClass))

    for i in sorted(range(len(componentsData)), key=NeedsSibling):
        reference, properties = componentsData[i]["type"], componentsData[i].get("properties", {})
        if reference in existing:
            components[i] = existing[reference]
            for name, value in properties.items():
                attempt(f"{entity.name}, {name}", lambda: SetProperty(components[i], name, DecodeValue(value)))
        else:
            components[i] = attempt(f"{entity.name}, {reference}", lambda: CreateObject(
                FindReference(reference), properties, entity.GetComponent))
            if components[i]:
                scene.AddComponent(components[i], entity)
    return components

# Fills an entity with what is in the prefab file. Used by assets.Instantiate and assets.NetInstantiate.
def CreatePrefabEntity(path, entity, scene):
    data = LoadPrefabData(path)
    entity.name = data.get("name") or posixpath.basename(path).removesuffix(PREFAB_FILE_EXTENSION)

    def Attempt(description, func):
        try:
            return func()
        except Exception as error:
            if description:
                message = f"{description}: {type(error).__name__}: {error}"
                getattr(scene, "loadErrors", []).append(f"{path}: {message}")
                Log(f"Problem in {path}: {message}", LOG_WARNINGS)
            return None
    AddComponents(data.get("components", []), entity, scene, Attempt)
    return entity
