# Finds everything in the engine and game that can be used in a scene file, and which properties it has.
import importlib
import inspect
import json
import os
import re
import sys

import pygame

from engine.datatypes import scenefile
from engine.datatypes.assetmanager import assets
from engine.datatypes.sprites import Sprite
from engine.datatypes.spritesheet import SpriteSheet
from engine.ecs import Component, EntitySystem
from engine.logging import Log, LOG_WARNINGS
from engine.scenes.filescene import FileScene

# Only these get imported, as other folders might have scripts that do something when imported.
IMPORTED_PATHS = ("engine/components", "engine/systems", "game/components", "game/systems", "game/prefabs", "game/prefabs.py",
                  "game/scenes", "game/assets.py")
# Base classes, and TilemapRenderer as its tilemap comes from the scene's map.
EXCLUDED_CLASSES = ("RendererComponent", "UIComponent", "TilemapRenderer")

# Property kinds, decides how it is shown and edited.
KIND_BOOL = "bool"
KIND_NUMBER = "number"
KIND_TEXT = "text"
KIND_VECTOR = "vector" # A list or tuple of numbers
KIND_RECT = "rect"
KIND_SPRITE = "sprite"
KIND_ANY = "any" # The default is None, so it could be anything.


class Property:
    def __init__(self, name, default, kind):
        self.name = name
        self.default = default
        self.kind = kind


class Catalog:
    def __init__(self):
        self.importErrors = []
        self._properties = {}
        self._ImportModules()

        self.components = self._FindClasses(Component)
        self.systems = [system for system in self._FindClasses(EntitySystem) if self._HasNoRequiredArguments(system)]
        self.scenes = self._FindScenes()
        # Prefab files, and those that are registered in code.
        self.prefabFiles = self._FindFiles(scenefile.PREFAB_FILE_EXTENSION)
        self.prefabs = self.prefabFiles + sorted(f"{prefab.__module__}:{name}" for name, prefab in assets.prefabs.items())
        self.sheets = self._FindSheets() # {reference : SpriteSheet}
        self.maps = self._FindFiles(".tmj")
        self.sprites = self._FindSprites() # [(text, encoded value)]

    # ---- Finding ----

    def _ImportModules(self):
        for path in IMPORTED_PATHS:
            files = [path] if path.endswith(".py") else self._FindFiles(".py", path)
            for filePath in files:
                if not os.path.exists(filePath) or filePath.endswith("__init__.py"):
                    continue
                moduleName = filePath[:-3].replace("/", ".")
                try:
                    importlib.import_module(moduleName)
                except Exception as error:
                    self.importErrors.append(f"{filePath}: {type(error).__name__}: {error}")
                    Log(f"Couldn't import {filePath}: {error}", LOG_WARNINGS)

    def _GetModules(self):
        return [(name, module) for name, module in sorted(sys.modules.items(), key=lambda item: (len(item[0]), item[0]))
                if name.startswith(("engine.", "game.")) and module]

    def _FindClasses(self, baseClass):
        found = []
        for moduleName, module in self._GetModules():
            for value in list(vars(module).values()):
                if isinstance(value, type) and issubclass(value, baseClass) and value.__module__ == moduleName \
                        and moduleName not in ("engine.ecs", "engine.scenes.splashscene") and value.__name__ not in EXCLUDED_CLASSES:
                    found.append(value)
        return sorted(set(found), key=lambda value: value.__name__)

    # Scenes are referred to by the path of their file, or by a reference to their class if it adds code to a scene file.
    # Scenes that are entirely made in code aren't listed.
    def _FindScenes(self):
        classes = [scene for scene in self._FindClasses(FileScene) if scene.__module__.startswith("game.")]
        ownedFiles = [scene.sceneFile for scene in classes]
        files = [path for path in self._FindFiles(scenefile.SCENE_FILE_EXTENSION) if path not in ownedFiles]
        return files + [scenefile.GetReference(scene) for scene in classes]

    def _FindFiles(self, extension, folder="game"):
        found = []
        for currentFolder, subFolders, fileNames in os.walk(folder):
            found += [os.path.join(currentFolder, name).replace("\\", "/") for name in fileNames if name.endswith(extension)]
        return sorted(found)

    def _FindSheets(self):
        found, seen = {}, set()
        for moduleName, module in self._GetModules(): # Shortest module name first, so game.assets goes before those importing it.
            for name, value in list(vars(module).items()):
                if isinstance(value, SpriteSheet) and id(value) not in seen:
                    seen.add(id(value))
                    found[f"{moduleName}:{name}"] = value
        return found

    def _FindSprites(self):
        found = [(path.split("/")[-1], {"$sprite": path}) for path in self._FindFiles(".png")]
        for reference, sheet in self.sheets.items():
            animations = {}
            for name in sheet.sprites:
                frame = re.fullmatch(r"(.+)_f(\d+)", str(name))
                if frame:
                    animations.setdefault(frame[1], []).append((int(frame[2]), f"{reference}[{name}]"))
                found.append((str(name), {"$sprite": f"{reference}[{name}]"}))
            for name, frames in animations.items():
                if len(frames) > 1:
                    found.append((f"{name} (animation)", {"$animation": [frame for index, frame in sorted(frames)], "fps": 6}))
        return found

    def _HasNoRequiredArguments(self, classObject):
        return all(parameter.default is not parameter.empty for parameter in scenefile.GetConstructorParameters(classObject))

    # Names of the point objects in a map, which can be replaced by prefabs.
    def GetMapObjectNames(self, mapPath):
        try:
            with open(mapPath, "r", encoding="utf-8") as mapFile:
                layers = json.load(mapFile)["layers"]
        except (OSError, ValueError, KeyError):
            return []
        return sorted({mapObject["name"] for layer in layers for mapObject in layer.get("objects", [])
                       if mapObject["name"] and not mapObject.get("width")})

    # ---- Properties ----

    def GetProperties(self, classObject):
        if classObject not in self._properties:
            self._properties[classObject] = self._FindProperties(classObject)
        return self._properties[classObject]

    def GetProperty(self, classObject, name):
        return next((prop for prop in self.GetProperties(classObject) if prop.name == name), None)

    def _FindProperties(self, classObject):
        try:
            sample = scenefile.CreateObject(classObject, {}, lambda componentClass: scenefile.CreateObject(componentClass, {}))
        except Exception as error: # Only the constructor's arguments are known then.
            Log(f"Couldn't create a {classObject.__name__} to find its properties: {error}", LOG_WARNINGS)
            sample = None

        hidden = {name for base in classObject.__mro__ for name in getattr(base, "sceneHidden", ())}
        found = {}
        def Add(name, value, annotation=None):
            kind = self._GetKind(value, annotation)
            if kind and name not in found and name not in hidden and not re.match(r"_|on[A-Z]", name):
                found[name] = Property(name, value, kind)

        for parameter in scenefile.GetConstructorParameters(classObject):
            if not scenefile.IsSiblingParameter(parameter):
                default = None if parameter.default is parameter.empty else parameter.default
                default = getattr(classObject, "sceneDefaults", {}).get(parameter.name, default)
                value = scenefile.GetProperty(sample, parameter.name) if sample else None
                Add(parameter.name, default if value is None else value, parameter.annotation)
        for name, value in vars(sample).items() if sample else []:
            if not (value == [] and isinstance(sample, EntitySystem)): # Systems use those to keep track of components.
                Add(name, value)
            # Private, but with a setter. ie _color and SetColor
            if name.startswith("_") and len(name) > 1 and callable(getattr(sample, "Set" + name[1].upper() + name[2:], None)):
                Add(name[1:], value)
        # Properties with a setter, ie PhysicsComponent.velocity
        for base in classObject.__mro__:
            for name, value in vars(base).items():
                if isinstance(value, property) and value.fset and sample:
                    current = getattr(sample, name)
                    Add(name, list(current) if isinstance(current, list) else current)
        return list(found.values())

    def _GetKind(self, value, annotation):
        if isinstance(value, bool):
            return KIND_BOOL
        if isinstance(value, (int, float)):
            return KIND_NUMBER
        if isinstance(value, str) or annotation is str:
            return KIND_TEXT
        if isinstance(value, Sprite) or (inspect.isclass(annotation) and issubclass(annotation, Sprite)):
            return KIND_SPRITE
        if isinstance(value, (pygame.Rect, pygame.FRect)):
            return KIND_RECT
        if isinstance(value, (list, tuple)) and all(isinstance(item, (int, float)) for item in value):
            return KIND_VECTOR
        return KIND_ANY if value is None else None
