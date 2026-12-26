import os

from engine.datatypes.scenefile import CreateObject, FindReference, GetReference, InstantiatePrefab, LoadSceneData, \
    IsSiblingParameter, GetConstructorParameters, SetProperty, DecodeValue
from engine.logging import Log, LOG_WARNINGS
from engine.scenes.levelscene import LevelScene


# A scene that is loaded from a scene file, as made by the editor. Load one with: game.LoadScene("game/scenes/x.scene")
#
# To add code to it make a subclass that sets sceneFile, and load that instead. Override LevelStart to do things when it
# starts (call super().LevelStart() first, as it creates the entities).
class FileScene(LevelScene):
    sceneFile = None

    def __init__(self):
        self.data = LoadSceneData(self.sceneFile)
        self.loadErrors = []

        mapData = self.data.get("map") or {}
        if mapData.get("file") and mapData.get("tileset"):
            objectMap = {name: self._PrefabFactory(prefab) for name, prefab in mapData.get("objects", {}).items()}
            super().__init__(mapData["file"], FindReference(mapData["tileset"]), objectMap)
        else:
            super().__init__(None, None, {})
        self.name = os.path.splitext(os.path.basename(self.sceneFile))[0]

        self.fileSystems = [] # In the order of the file. None if it couldn't be created.
        for systemData in self.data.get("systems", []):
            self.fileSystems.append(self._Try(systemData["type"], lambda: CreateObject(
                FindReference(systemData["type"]), systemData.get("properties", {}))))
        self.systems = [system for system in self.fileSystems if system]

        # Also in the order of the file. fileComponents has the components of each entity.
        self.fileEntities = []
        self.fileComponents = []
        self.prefabComponentTypes = {} # {entity : references of the components its prefab created}

    def LevelStart(self):
        for entityData in self.data.get("entities", []):
            description = entityData.get("name") or entityData.get("prefab") or "Entity"
            components = []
            self.fileComponents.append(components)
            self.fileEntities.append(self._Try(description, lambda: self._CreateFileEntity(entityData, components)))

    def _CreateFileEntity(self, entityData, components):
        position = list(entityData.get("position", [0, 0]))
        if entityData.get("prefab"):
            entity = InstantiatePrefab(entityData["prefab"], self, position)
            if entityData.get("name"):
                entity.name = entityData["name"]
        else:
            entity = self.CreateEntity(entityData.get("name") or "Entity", position, [])
        prefabComponents = {GetReference(type(component)): component for component in reversed(entity.components)}
        self.prefabComponentTypes[entity] = set(prefabComponents)

        componentsData = entityData.get("components", [])
        components.extend([None] * len(componentsData))

        # Components that need another component of the entity are created last.
        def NeedsSibling(index):
            componentClass = self._Try(None, lambda: FindReference(componentsData[index]["type"]))
            return componentClass is not None and any(IsSiblingParameter(p) for p in GetConstructorParameters(componentClass))

        for i in sorted(range(len(componentsData)), key=NeedsSibling):
            reference, properties = componentsData[i]["type"], componentsData[i].get("properties", {})
            if reference in prefabComponents:
                components[i] = prefabComponents[reference]
                for name, value in properties.items():
                    self._Try(f"{entity.name}, {name}", lambda: SetProperty(components[i], name, DecodeValue(value)))
            else:
                components[i] = self._Try(f"{entity.name}, {reference}", lambda: CreateObject(
                    FindReference(reference), properties, entity.GetComponent))
                if components[i]:
                    self.AddComponent(components[i], entity)
        return entity

    def _PrefabFactory(self, prefab):
        return lambda scene: InstantiatePrefab(prefab, scene, [0, 0])

    # One broken entity or component shouldn't stop the rest of the scene from loading.
    def _Try(self, description, func):
        try:
            return func()
        except Exception as error:
            if description:
                message = f"{description}: {type(error).__name__}: {error}"
                self.loadErrors.append(message)
                Log(f"Problem in {self.sceneFile}: {message}", LOG_WARNINGS)
            return None


# Returns a scene class for the file, for anything that needs a class instead of a path.
def SceneFromFile(path):
    return type("FileScene", (FileScene,), {"sceneFile": path, "__module__": __name__})
