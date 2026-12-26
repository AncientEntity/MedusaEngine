import copy
import os

from editor import theme
from editor.catalog import Catalog
from editor.embeddedengine import EmbeddedEngine, FILE_ENTITY
from editor.scenedocument import SceneDocument
from editor.systems.clicksystem import ClickSystem
from editor.systems.editoruisystem import EditorUISystem
from editor.systems.gameviewsystem import GameViewSystem
from engine.constants import MODE_EDIT
from engine.datatypes.scenefile import FindReference, GetReference, PREFAB_FILE_EXTENSION, SCENE_FILE_EXTENSION
from engine.ecs import Scene
from engine.logging import Log, LOG_WARNINGS
from engine.scenes.filescene import FileScene
from engine.systems.renderer import RenderingSystem
from engine.systems.ui import UISystem

SCENES_FOLDER = "game/scenes"
PREFABS_FOLDER = "game/prefabs"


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

        self.selectedEntity = None
        self.selectedKey = None
        self.selectedSystem = None # Index in the scene file

    def Init(self):
        editedGame = self.game._game.editedGame
        self.embedded = EmbeddedEngine(editedGame)
        self.embedded.Init()
        self.game.onQuit.append(self.embedded.Shutdown)
        self.game._game.onQuitRequested = self.OnQuitRequested

        self.RefreshCatalog()
        startingScene = editedGame.startingScene
        if not isinstance(startingScene, str):
            startingScene = GetReference(startingScene)
        # A scene made in code can only be viewed and played, so only open it if there is nothing else.
        if self._GetScenePath(startingScene) is None and self.catalog.scenes:
            startingScene = self.catalog.scenes[0]
        self.OpenScene(startingScene)
        super().Init()

    def RefreshCatalog(self):
        self.catalog = Catalog()
        self._catalogVersion = self.embedded.codeVersion
        if self.catalog.importErrors:
            self.message = self.catalog.importErrors[0]

    # Applies changes to the game's code. While playing this waits until the game is stopped.
    def UpdateCode(self):
        if self.embedded.mode == MODE_EDIT and self.embedded.codeReloader.HasChanged():
            if self.embedded.ReloadCode():
                self.message = "Reloaded the game's code"
        if self._catalogVersion != self.embedded.codeVersion:
            self.RefreshCatalog()

    # Unsaved scenes would be lost, so the first attempt only warns.
    def OnQuitRequested(self):
        unsaved = [document.path for document in self.documents.values() if document.IsUnsaved()]
        if not unsaved or self._quitConfirmed:
            return True
        self._quitConfirmed = True
        self.message = f"Unsaved changes in {', '.join(unsaved)}. Close again to discard them, or save with Ctrl+S"
        return False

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
        self.selectedEntity = self.selectedKey = self.selectedSystem = None
        self.message = None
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

    # ---- Editing ----

    def CanEdit(self):
        return self.document is not None and self.embedded.mode == MODE_EDIT

    def IsEditingPrefab(self):
        return self.document is not None and self.document.isPrefab

    # A prefab always is a single entity.
    def CanEditEntities(self):
        return self.CanEdit() and not self.document.isPrefab

    # func modifies the data of the scene file. reload can be False if the running scene already matches the change.
    def Change(self, func, reload=True):
        if self.CanEdit() and self.document.Change(func):
            self._AfterChange(reload)

    def Undo(self):
        if self.CanEdit() and self.document.Undo():
            self._AfterChange()

    def Redo(self):
        if self.CanEdit() and self.document.Redo():
            self._AfterChange()

    def _AfterChange(self, reload=True):
        self.message = None
        self._quitConfirmed = False
        if self.selectedIndex is not None and self.selectedIndex >= len(self.document.data["entities"]):
            self.Select(None)
        if self.selectedSystem is not None and self.selectedSystem >= len(self.document.data["systems"]):
            self.selectedSystem = None
        if reload:
            self.embedded.ReloadOpenScene()
        self.RefreshSelection()

    def AddFileEntity(self, prefab=None):
        rendering = self.embedded.GetRendering()
        camera = rendering.cameraPosition if rendering else (0, 0)
        entity = {"position": [round(camera[0]), round(camera[1])]}
        entity.update({"prefab": prefab} if prefab else {"name": "Entity"})
        self._InsertEntity(entity)

    def DuplicateSelected(self):
        if self.CanEditEntities() and self.selectedIndex is not None:
            entity = copy.deepcopy(self.document.data["entities"][self.selectedIndex])
            entity["position"] = [entity["position"][0] + 16, entity["position"][1]]
            self._InsertEntity(entity)

    def _InsertEntity(self, entity):
        if self.CanEditEntities():
            self.Change(lambda data: data["entities"].append(entity))
            self.SelectKey((FILE_ENTITY, len(self.document.data["entities"]) - 1))

    def DeleteSelected(self):
        if self.CanEditEntities() and self.selectedIndex is not None:
            index = self.selectedIndex
            self.Select(None)
            self.Change(lambda data: data["entities"].pop(index))

    # Called when the selected entity was dragged to its current position.
    def CommitMove(self):
        if self.CanEditEntities() and self.selectedIndex is not None and self.selectedEntity:
            index, position = self.selectedIndex, list(self.selectedEntity.position)
            self.Change(lambda data: data["entities"][index].update(position=position), reload=False)

    # ---- Selection ----

    # Index of the selected entity in the scene file, None if it isn't from there.
    @property
    def selectedIndex(self):
        return self.selectedKey[1] if self.selectedKey and self.selectedKey[0] == FILE_ENTITY else None

    def Select(self, entity):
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
