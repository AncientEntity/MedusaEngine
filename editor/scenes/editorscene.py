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
from engine.datatypes.scenefile import FindReference, GetReference, SCENE_FILE_EXTENSION
from engine.ecs import Scene
from engine.logging import Log, LOG_WARNINGS
from engine.scenes.filescene import FileScene
from engine.systems.renderer import RenderingSystem
from engine.systems.ui import UISystem

SCENES_FOLDER = "game/scenes"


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
        self.OpenScene(startingScene if isinstance(startingScene, str) else GetReference(startingScene))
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
        return sorted(set(self.catalog.scenes) | {path for path in self.documents if self._IsListedByPath(path)})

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
        return self.GetDocument(self.embedded.openScene)

    def OpenScene(self, scene):
        self.Select(None)
        self.message = None
        path = self._GetScenePath(scene)
        if path and path not in self.documents:
            try:
                self.documents[path] = SceneDocument(path)
            except Exception as error:
                self.message = f"Couldn't open {path}: {error}"
                Log(self.message, LOG_WARNINGS)
        self.embedded.OpenScene(scene)

    def CreateScene(self, name):
        name = name.strip().removesuffix(SCENE_FILE_EXTENSION)
        path = f"{SCENES_FOLDER}/{name}{SCENE_FILE_EXTENSION}"
        if not name or not all(character.isalnum() or character in "_- " for character in name):
            self.message = "A scene's name can only have letters, numbers, spaces, _ and -"
        elif path in self.documents or os.path.exists(path):
            self.message = f"{path} already exists"
        else:
            self.documents[path] = SceneDocument.CreateNew(path)
            self.OpenScene(path)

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
        if self.CanEdit() and self.selectedIndex is not None:
            entity = copy.deepcopy(self.document.data["entities"][self.selectedIndex])
            entity["position"] = [entity["position"][0] + 16, entity["position"][1]]
            self._InsertEntity(entity)

    def _InsertEntity(self, entity):
        if self.CanEdit():
            self.Change(lambda data: data["entities"].append(entity))
            self.SelectKey((FILE_ENTITY, len(self.document.data["entities"]) - 1))

    def DeleteSelected(self):
        if self.CanEdit() and self.selectedIndex is not None:
            index = self.selectedIndex
            self.Select(None)
            self.Change(lambda data: data["entities"].pop(index))

    # Called when the selected entity was dragged to its current position.
    def CommitMove(self):
        if self.CanEdit() and self.selectedIndex is not None and self.selectedEntity:
            index, position = self.selectedIndex, list(self.selectedEntity.position)
            self.Change(lambda data: data["entities"][index].update(position=position), reload=False)

    # ---- Selection ----

    # Index of the selected entity in the scene file, None if it isn't from there.
    @property
    def selectedIndex(self):
        return self.selectedKey[1] if self.selectedKey and self.selectedKey[0] == FILE_ENTITY else None

    def Select(self, entity):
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
