import copy
import os
import time

from build import buildsettings
from editor import theme
from editor.builder import Builder, TARGET_CLEAN
from editor.catalog import Catalog
from editor.embeddedengine import EmbeddedEngine, FILE_ENTITY
from editor.scenedocument import SceneDocument
from editor.systems.clicksystem import ClickSystem
from editor.systems.editoruisystem import EditorUISystem
from editor.systems.gameviewsystem import GameViewSystem
from engine.components.recttransformcomponent import RectTransformComponent
from engine.constants import MODE_EDIT
from engine.datatypes.scenefile import FindReference, GetReference, LoadPrefabData, PREFAB_FILE_EXTENSION, SCENE_FILE_EXTENSION
from engine.ecs import Scene
from engine.logging import Log, LOG_WARNINGS
from engine.scenes.filescene import FileScene
from engine.systems.renderer import RenderingSystem
from engine.systems.ui import UISystem

SCENES_FOLDER = "game/scenes"
PREFABS_FOLDER = "game/prefabs"

# Kinds of things that can be copied.
COPIED_ENTITIES = "entities"
COPIED_COMPONENT = "component"
COPIED_SYSTEM = "system"


# Holds what is being edited, and has the operations that change it. The systems only do UI and call these.
class EditorScene(Scene):
    def __init__(self):
        super().__init__()
        self.name = "Medusa Editor"

        rendering = RenderingSystem()
        rendering.overrideRenderScale = 1 # The editor's UI is laid out in window pixels.
        rendering.backgroundColor = theme.COLOR_BACKGROUND
        # GameViewSystem is last, as it draws the game on top of what RenderingSystem drew.
        self.systems = [rendering, UISystem(), ClickSystem(), EditorUISystem(), GameViewSystem()]

        self.embedded : EmbeddedEngine = None
        self.catalog : Catalog = None
        self.documents = {} # {path : SceneDocument}
        self.message = None # Shown in the status bar until something else happens.
        self._quitConfirmed = False
        self._playableScene = None # The last opened scene that isn't a prefab, which is what Play starts.

        self.preferences = None
        self.builder = Builder()
        self.buildSettings = dict(buildsettings.DEFAULTS)
        self.page = None # Shown instead of the inspector (see editor/pages.py).
        self._lastAutosave = time.time()

        self.selectedEntity = None
        self.selectedKey = None
        self.selectedSystem = None # Index in the scene file
        self._otherSelected = [] # Indices of the other entities, if multiple are selected.
        self._selectedComponent = None # (reference, index in the entity's components, or None if it is only in the prefab)

        self._copied = None # (kind, data)

    def Init(self):
        editedGame = self.game._game.editedGame
        self.preferences = self.game._game.preferences
        SceneDocument.maxUndo = int(self.preferences.Get("undoSteps"))
        self.embedded = EmbeddedEngine(editedGame)
        self.embedded.Init()
        self.game.onQuit += [self.embedded.Shutdown, self.builder.Cancel, self._RememberWindowSize]
        self.game._game.onQuitRequested = self.OnQuitRequested

        self.RefreshCatalog()
        startingScene = editedGame.startingScene
        if not isinstance(startingScene, str):
            startingScene = GetReference(startingScene)
        # A scene made in code can only be viewed and played, so only open it if there is nothing else.
        if self._GetScenePath(startingScene) is None and self.catalog.scenes:
            startingScene = self.catalog.scenes[0]
        if self.preferences.Get("reopenLastScene") and self.preferences.state.get("lastScene") in self.catalog.scenes:
            startingScene = self.preferences.state["lastScene"]
        self.OpenScene(startingScene)
        try:
            self.buildSettings = buildsettings.Load()
        except (OSError, ValueError) as error:
            self.message = f"Couldn't read {buildsettings.SETTINGS_FILE}: {error}"
        super().Init()

    def _RememberWindowSize(self):
        self.preferences.SetState("windowSize", list(self.game.display.get_size()))

    def RefreshCatalog(self):
        self.catalog = Catalog()
        self._catalogVersion = self.embedded.codeVersion
        if self.catalog.importErrors:
            self.message = self.catalog.importErrors[0]

    # Applies changes to the game's code. While playing this waits until the game is stopped.
    def UpdateCode(self):
        if self.preferences.Get("reloadCode") and self.embedded.mode == MODE_EDIT and self.embedded.codeReloader.HasChanged():
            self.ReloadCode()
        if self._catalogVersion != self.embedded.codeVersion:
            self.RefreshCatalog()

    def ReloadCode(self):
        if self.embedded.mode == MODE_EDIT and self.embedded.ReloadCode():
            self.message = "Reloaded the game's code"

    # Unsaved scenes would be lost, so the first attempt only warns.
    def OnQuitRequested(self):
        unsaved = [document.path for document in self.documents.values() if document.IsUnsaved()]
        if not unsaved or self._quitConfirmed:
            return True
        self._quitConfirmed = True
        self.message = f"Unsaved changes in {', '.join(unsaved)}. Close again to discard them, or save with Ctrl+S"
        return False

    # ---- Preferences ----

    def SetPreference(self, name, value):
        self.preferences.Set(name, value)
        self._ApplyPreferences()

    # Resets all of them if there is no name.
    def ResetPreference(self, name=None):
        self.preferences.Reset(name)
        self._ApplyPreferences()

    def _ApplyPreferences(self):
        self.message = None
        self._lastAutosave = time.time()
        SceneDocument.maxUndo = int(self.preferences.Get("undoSteps"))

    # ---- Building ----

    def SetBuildSetting(self, name, value):
        buildsettings.Validate(name, value)
        settings = {**self.buildSettings, name: value}
        try:
            buildsettings.Save(settings)
        except OSError as error:
            raise ValueError(f"Couldn't save {buildsettings.SETTINGS_FILE}: {error}")
        self.buildSettings = settings
        self.message = None

    def StartBuild(self, target, run=False):
        self.message = None
        unsaved = [document.path for document in self.documents.values() if document.IsUnsaved()]
        if unsaved and target != TARGET_CLEAN: # Builds are made from the files.
            if not self.preferences.Get("saveBeforeBuild"):
                self.message = f"Building without the unsaved changes in {', '.join(unsaved)}"
            elif not self.SaveAll():
                return
        try:
            self.builder.Start(target, self.buildSettings, run)
        except ValueError as error:
            self.message = str(error)

    # Called every frame.
    def UpdateBuilder(self):
        self.builder.Update()
        if self.builder.finishedMessage:
            self.message, worked = self.builder.finishedMessage
            self.builder.finishedMessage = None

    # ---- Scenes ----

    def GetScenes(self):
        scenes = set(self.catalog.scenes) | {path for path, document in self.documents.items()
                                             if not document.isPrefab and self._IsListedByPath(path)}
        if self._playableScene:
            scenes.add(self._playableScene)
        return sorted(scenes)

    # Scene files used by a class are listed as that class.
    def _IsListedByPath(self, path):
        return all(self._GetScenePath(scene) != path for scene in self.catalog.scenes if ":" in scene)

    # The path of the scene file that a scene uses, or None if it is made in code.
    def _GetScenePath(self, scene):
        if EmbeddedEngine.IsSceneFile(scene):
            return scene
        try:
            sceneClass = FindReference(scene)
        except Exception:
            return None
        return sceneClass.sceneFile if issubclass(sceneClass, FileScene) else None

    def GetDocument(self, scene):
        return self.documents.get(self._GetScenePath(scene))

    # The document of the open scene, or None if it is made in code.
    @property
    def document(self):
        return self.GetDocument(self.embedded.openScene) if self.embedded.openScene else None

    def OpenScene(self, scene):
        self.Select(None)
        self.selectedEntity = self.selectedKey = None # A prefab that was open stays selected otherwise.
        self.message = None
        self.page = None
        path = self._GetScenePath(scene)
        if path and path not in self.documents:
            try:
                self.documents[path] = SceneDocument(path)
            except Exception as error:
                self.message = f"Couldn't open {path}: {error}"
                Log(self.message, LOG_WARNINGS)
        self.embedded.OpenScene(scene)
        if self.IsEditingPrefab():
            self.Select(None)
        else:
            self._playableScene = scene
            self.preferences.SetState("lastScene", scene)

    def Play(self):
        if self.IsEditingPrefab() and self._playableScene:
            self.OpenScene(self._playableScene)
        self.embedded.Play()

    # Returns None if the name can't be used.
    def _GetNewPath(self, name, folder, extension):
        name = name.strip().removesuffix(extension)
        path = f"{folder}/{name}{extension}"
        if not name or not all(character.isalnum() or character in "_- " for character in name):
            self.message = "Names can only have letters, numbers, spaces, _ and -"
        elif path in self.documents or os.path.exists(path):
            self.message = f"{path} already exists"
        else:
            return path
        return None

    def CreateScene(self, name):
        path = self._GetNewPath(name, SCENES_FOLDER, SCENE_FILE_EXTENSION)
        if path:
            self.documents[path] = SceneDocument.CreateNew(path)
            self.OpenScene(path)

    # Saved right away, so that scenes can't refer to a prefab that doesn't exist. Returns its path if it was created.
    def _CreatePrefabFile(self, name, components):
        path = self._GetNewPath(name, PREFABS_FOLDER, PREFAB_FILE_EXTENSION)
        if not path:
            return None
        try:
            os.makedirs(PREFABS_FOLDER, exist_ok=True)
            document = SceneDocument(path, SceneDocument.WrapPrefab({"name": name.strip(), "components": components}))
            document.Save()
        except OSError as error:
            self.message = f"Couldn't save {path}: {error}"
            return None
        self.documents[path] = document
        self.RefreshCatalog()
        return path

    def CreatePrefab(self, name):
        path = self._CreatePrefabFile(name, [])
        if path:
            self.OpenScene(path)

    # Makes a prefab of the selected entity, and replaces the entity by it.
    def CreatePrefabFromSelected(self, name):
        if not self.CanEditEntities() or self.selectedIndex is None:
            return
        index = self.selectedIndex
        entity = self.document.data["entities"][index]
        path = self._CreatePrefabFile(name, copy.deepcopy(entity.get("components", [])))
        if path:
            self.Change(lambda data: data["entities"].__setitem__(index, {
                "position": entity["position"], "prefab": path, **({"name": entity["name"]} if entity.get("name") else {})}))
            self.message = f"Created {path}"

    def Save(self):
        if not self.document:
            self.message = "This scene is made in code, so it can't be saved"
            return
        try:
            self.document.Save()
            self.message = f"Saved {self.document.path}"
        except (OSError, TypeError, ValueError) as error:
            self.message = f"Couldn't save {self.document.path}: {error}"

    # Returns if everything was saved.
    def SaveAll(self):
        unsaved = [document for document in self.documents.values() if document.IsUnsaved()]
        for document in unsaved:
            try:
                document.Save()
            except (OSError, TypeError, ValueError) as error:
                self.message = f"Couldn't save {document.path}: {error}"
                return False
        self.message = f"Saved {', '.join(document.path for document in unsaved)}" if unsaved else "Everything is already saved"
        return True

    def UpdateAutosave(self):
        minutes = self.preferences.Get("autosaveMinutes")
        if minutes and self.embedded.mode == MODE_EDIT and time.time() - self._lastAutosave >= minutes * 60:
            self._lastAutosave = time.time()
            if any(document.IsUnsaved() for document in self.documents.values()):
                self.SaveAll()

    # ---- Editing ----

    def CanEdit(self):
        return self.document is not None and self.embedded.mode == MODE_EDIT

    def IsEditingPrefab(self):
        return self.document is not None and self.document.isPrefab

    # A prefab always is a single entity.
    def CanEditEntities(self):
        return self.CanEdit() and not self.document.isPrefab

    # func modifies the data of the scene file. reload can be False if the running scene already matches the change.
    def Change(self, func, reload=True, mergeKey=None):
        if self.CanEdit() and self.document.Change(func, mergeKey):
            self._AfterChange(reload)

    def Undo(self):
        self._Step(lambda document: document.Undo())

    def Redo(self):
        self._Step(lambda document: document.Redo())

    def _Step(self, step):
        if not self.CanEdit():
            return
        entityCount = len(self.document.data["entities"])
        if step(self.document):
            if len(self.document.data["entities"]) != entityCount:
                self.Select(None) # The indices might refer to other entities now.
            self._AfterChange()

    def _AfterChange(self, reload=True):
        self.message = None
        self._quitConfirmed = False
        if any(index >= len(self.document.data["entities"]) for index in self.selectedIndices):
            self.Select(None)
        if self.selectedSystem is not None and self.selectedSystem >= len(self.document.data["systems"]):
            self.selectedSystem = None
        if reload:
            self.embedded.ReloadOpenScene()
        self.RefreshSelection()

    # Goes in the middle of the view if there is no position.
    def AddFileEntity(self, prefab=None, position=None):
        if position is None:
            rendering = self.embedded.GetRendering()
            position = [round(value) for value in rendering.cameraPosition] if rendering else [0, 0]
        entity = {"position": list(position)}
        entity.update({"prefab": prefab} if prefab else {"name": "Entity"})
        self._InsertEntities([entity])

    def DuplicateSelected(self):
        if self.CanEditEntities() and self.selectedIndices:
            entities = self._CopyEntities(self.selectedIndices)
            self._MoveEntities(entities, self.preferences.Get("gridSize"), 0)
            self._InsertEntities(entities)

    def _InsertEntities(self, entities):
        if self.CanEditEntities() and entities:
            self.Change(lambda data: data["entities"].extend(entities))
            count = len(self.document.data["entities"])
            self.SelectIndices(range(count - len(entities), count))

    # Deletes the selected component if there is one, otherwise the selected entities.
    def DeleteSelected(self):
        if not self.CanEdit():
            return
        if self.selectedComponent:
            self._DeleteSelectedComponent()
        elif self.selectedSystem is not None:
            index, self.selectedSystem = self.selectedSystem, None
            self.Change(lambda data: data["systems"].pop(index))
        else:
            self.DeleteSelectedEntities()

    def DeleteSelectedEntities(self):
        if self.CanEditEntities() and self.selectedIndices:
            indices = self.selectedIndices
            self.Select(None)
            self.Change(lambda data: data.update(entities=[entity for i, entity in enumerate(data["entities"]) if i not in indices]))

    # Called when some of the selected entities were dragged to their current position.
    def CommitMove(self, entities):
        if self.CanEditEntities():
            positions = {index: list(entity.position) for index, entity in self.GetSelectedFileEntities().items() if entity in entities}
            self._SetPositions(positions)

    def _SetPositions(self, positions, mergeKey=None):
        def Move(data):
            for index, position in positions.items():
                data["entities"][index]["position"] = position
        self.Change(Move, reload=False, mergeKey=mergeKey)

    # With the arrow keys
    def MoveSelected(self, x, y):
        if self.CanEditEntities() and self.selectedIndices:
            positions = {}
            for index in self.selectedIndices:
                position = self.document.data["entities"][index].get("position", [0, 0])
                positions[index] = [position[0] + x, position[1] + y]
            for index, entity in self.GetSelectedFileEntities().items():
                entity.position = positions[index][:]
            self._SetPositions(positions, ("move", *positions))

    # ---- Copying ----

    def _CopyEntities(self, indices):
        return [copy.deepcopy(self.document.data["entities"][index]) for index in indices]

    @staticmethod
    def _MoveEntities(entities, x, y):
        for entity in entities:
            position = entity.get("position", [0, 0])
            entity["position"] = [position[0] + x, position[1] + y]

    # Copies what is selected: a component, system, or entities. Returns if it could be copied.
    def Copy(self):
        if not self.document:
            self.message = "This scene is made in code, so it can't be copied from"
        elif self.selectedComponent:
            self._copied = (COPIED_COMPONENT, self._GetSelectedComponentData())
            self.message = f"Copied {self._GetName(self._copied[1])}, select an entity to paste it in"
            return True
        elif self.selectedSystem is not None:
            self._copied = (COPIED_SYSTEM, copy.deepcopy(self.document.data["systems"][self.selectedSystem]))
            self.message = f"Copied {self._GetName(self._copied[1])}"
            return True
        elif self.IsEditingPrefab():
            self.message = "Click the name of a component to copy it"
        elif self.selectedIndices:
            self._copied = (COPIED_ENTITIES, self._CopyEntities(self.selectedIndices))
            self.message = "Copied " + self._DescribeEntities(self._copied[1])
            return True
        elif self.selectedEntity:
            self.message = "This entity is created by code or the map, so it can't be copied"
        else:
            self.message = "Nothing is selected"
        return False

    def Cut(self):
        if self.selectedComponent and self.selectedComponent[0] in self.GetPrefabTypes(self.selectedEntity):
            self.message = "This component is from the prefab, so it can't be removed"
        elif self.CanEdit() and self.Copy():
            self.DeleteSelected()
            self.message = "Cut " + (self._DescribeEntities(self._copied[1]) if self._copied[0] == COPIED_ENTITIES
                                     else self._GetName(self._copied[1]))

    # position is where the center of the entities goes, or None to keep their positions.
    def Paste(self, position=None):
        if not self.CanEdit():
            self.message = "This can't be edited"
            return
        kind, data = copy.deepcopy(self._copied) if self._copied else (None, None)
        if kind == COPIED_ENTITIES:
            self._PasteEntities(data, position)
        elif kind == COPIED_COMPONENT:
            self._PasteComponent(data)
        elif kind == COPIED_SYSTEM:
            self._PasteSystem(data)
        else:
            self.message = "Nothing was copied"

    def _PasteEntities(self, entities, position):
        if not self.CanEditEntities():
            self.message = "A prefab is a single entity, so entities can't be pasted in it"
            return
        if position:
            xs, ys = zip(*(entity.get("position", [0, 0]) for entity in entities))
            self._MoveEntities(entities, round(position[0] - (min(xs) + max(xs)) / 2), round(position[1] - (min(ys) + max(ys)) / 2))
        self._InsertEntities(entities)
        self.message = "Pasted " + self._DescribeEntities(entities)

    # If an entity already has the component, it only gets the copied properties.
    def _PasteComponent(self, component):
        indices = self.selectedIndices
        if not indices:
            self.message = f"Select an entity to paste {self._GetName(component)} in"
            return
        def Change(data):
            for index in indices:
                self._PasteProperties(data["entities"][index].setdefault("components", []), component)
        self.Change(Change)
        self.message = f"Pasted {self._GetName(component)}"

    def _PasteSystem(self, system):
        self.Change(lambda data: self._PasteProperties(data["systems"], system))
        self.message = f"Pasted {self._GetName(system)}"

    @staticmethod
    def _PasteProperties(items, copied):
        existing = next((item for item in items if item["type"] == copied["type"]), None)
        if not existing:
            items.append(copy.deepcopy(copied))
        elif copied.get("properties"):
            existing.setdefault("properties", {}).update(copy.deepcopy(copied["properties"]))

    @staticmethod
    def _GetName(data):
        return data["type"].split(":")[-1]

    @staticmethod
    def _DescribeEntities(entities):
        return "1 entity" if len(entities) == 1 else f"{len(entities)} entities"

    # ---- Components ----

    # None if it doesn't exist anymore.
    @property
    def selectedComponent(self):
        if not self._selectedComponent or self.selectedIndex is None or not self.document:
            return None
        reference, i = self._selectedComponent
        components = self.document.data["entities"][self.selectedIndex].get("components", [])
        if i is None:
            return self._selectedComponent if reference in self.GetPrefabTypes(self.selectedEntity) else None
        return self._selectedComponent if i < len(components) and components[i]["type"] == reference else None

    # Clicking it again deselects it.
    def SelectComponent(self, reference, i):
        self._selectedComponent = None if self.selectedComponent == (reference, i) else (reference, i)

    # Types of the components that the entity's prefab creates itself.
    def GetPrefabTypes(self, entity):
        return getattr(self.embedded.GetCurrentScene(), "prefabComponentTypes", {}).get(entity, set())

    # Includes the properties that are set by the prefab.
    def _GetSelectedComponentData(self):
        reference, i = self.selectedComponent
        entity = self.document.data["entities"][self.selectedIndex]
        properties = {}
        if reference in self.GetPrefabTypes(self.selectedEntity) and entity.get("prefab", "").endswith(PREFAB_FILE_EXTENSION):
            for component in LoadPrefabData(entity["prefab"]).get("components", []):
                if component["type"] == reference:
                    properties.update(component.get("properties", {}))
        if i is not None:
            properties.update(entity["components"][i].get("properties", {}))
        return copy.deepcopy({"type": reference, **({"properties": properties} if properties else {})})

    def _DeleteSelectedComponent(self):
        reference, i = self.selectedComponent
        if reference in self.GetPrefabTypes(self.selectedEntity):
            self.message = "This component is from the prefab, so it can't be removed"
            return
        index, self._selectedComponent = self.selectedIndex, None
        self.Change(lambda data: data["entities"][index]["components"].pop(i))

    # ---- Selection ----

    # Index of the selected entity in the scene file, None if it isn't from there.
    @property
    def selectedIndex(self):
        return self.selectedKey[1] if self.selectedKey and self.selectedKey[0] == FILE_ENTITY else None

    # Of all selected entities in the scene file, in the order of the file.
    @property
    def selectedIndices(self):
        return sorted({self.selectedIndex, *self._otherSelected}) if self.selectedIndex is not None else []

    # {index : entity}, without those that couldn't be created.
    def GetSelectedFileEntities(self):
        entities, selected = self.embedded.GetFileEntities(), self.selectedIndices
        return {index: entities[index] for index in selected if index in entities}

    def SelectIndices(self, indices):
        indices = list(indices)
        if not indices:
            self.Select(None)
            return
        self.SelectKey((FILE_ENTITY, indices[-1])) # The inspector shows the last one.
        self._otherSelected = indices[:-1]

    # Adds the entity to the selection, or removes it.
    def ToggleSelected(self, index):
        indices = self.selectedIndices
        if index in indices:
            indices.remove(index)
        else:
            indices.append(index)
        self.SelectIndices(indices)

    # Selects everything from the last selected entity to this one.
    def SelectRangeTo(self, index):
        start = self.selectedIndex if self.selectedIndex is not None else index
        self.SelectIndices([i for i in range(min(start, index), max(start, index) + 1) if i != start] + [start])

    def SelectAll(self):
        if self.CanEditEntities():
            self.SelectIndices(range(len(self.document.data["entities"])))

    # Moves the camera to the selected entities.
    def ShowSelected(self):
        rendering = self.embedded.GetRendering()
        entities = list(self.GetSelectedFileEntities().values()) or ([self.selectedEntity] if self.selectedEntity else [])
        entities = [entity for entity in entities if not entity.GetComponent(RectTransformComponent)] # UI doesn't move with the camera.
        if rendering and entities and self.embedded.mode == MODE_EDIT:
            rendering.cameraPosition = [sum(entity.position[axis] for entity in entities) / len(entities) for axis in (0, 1)]

    def Select(self, entity):
        self._otherSelected = []
        self._selectedComponent = None
        if entity:
            self.page = None
        if entity is None and self.IsEditingPrefab():
            self.selectedKey = (FILE_ENTITY, 0) # There is nothing else to select
            self.selectedEntity = self.embedded.FindEntity(self.selectedKey)
            self.selectedSystem = None
            return
        self.selectedEntity = entity
        self.selectedKey = self.embedded.GetEntityKey(entity) if entity else None
        self.selectedSystem = None

    def SelectKey(self, key):
        self.Select(self.embedded.FindEntity(key))
        self.page = None
        self.selectedKey = key # Also when it couldn't be created, so it can still be fixed or deleted.

    # Reloading the scene replaces every entity, so find the new version of the selected one.
    def RefreshSelection(self):
        if self.selectedEntity and self.selectedEntity not in self.GetGameEntities():
            self.selectedEntity = None
        if not self.selectedEntity and self.selectedKey:
            self.selectedEntity = self.embedded.FindEntity(self.selectedKey)

    def GetGameEntities(self):
        gameScene = self.embedded.GetCurrentScene()
        return gameScene.entities if gameScene else []
