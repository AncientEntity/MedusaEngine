import copy
import json
import time

from engine.datatypes import scenefile

MERGE_TIME = 1 # Seconds


# Systems of the scene that a prefab is shown in while editing it.
PREFAB_SYSTEMS = [{"type": "engine.systems.renderer:RenderingSystem"}, {"type": "engine.systems.ui:UISystem"}]


# A scene or prefab file that is open in the editor. All edits go through Change, which makes them undoable.
# A prefab is edited as a scene with the prefab as its only entity.
class SceneDocument:
    maxUndo = 200

    def __init__(self, path, data=None):
        self.path = path
        self.isPrefab = path.endswith(scenefile.PREFAB_FILE_EXTENSION)
        self.savedData = None if data else self._Load() # None if it was never saved.
        self.data = data or copy.deepcopy(self.savedData)
        self._undo = []
        self._redo = []
        self._mergeKey = None
        self._changeTime = 0
        self._Publish()

    @staticmethod
    def CreateNew(path):
        return SceneDocument(path, {"version": scenefile.SCENE_FILE_VERSION,
                                    "systems": [{"type": "engine.systems.renderer:RenderingSystem"},
                                                {"type": "engine.systems.ui:UISystem"}],
                                    "entities": []})

    def _Load(self):
        if not self.isPrefab:
            return scenefile.LoadSceneData(self.path)
        return self.WrapPrefab(scenefile.LoadPrefabData(self.path))

    @staticmethod
    def WrapPrefab(prefabData):
        entity = {key: value for key, value in prefabData.items() if key != "version"}
        return {"version": scenefile.SCENE_FILE_VERSION, "systems": copy.deepcopy(PREFAB_SYSTEMS),
                "entities": [{"position": [0, 0], **copy.deepcopy(entity)}]}

    # What gets written to the file
    def _GetFileData(self):
        if not self.isPrefab:
            return self.data
        entity = {key: value for key, value in self.data["entities"][0].items() if key != "position"}
        return {"version": scenefile.SCENE_FILE_VERSION, **entity}

    # func modifies the data it is given. Quick changes after each other with the same mergeKey are undone together.
    def Change(self, func, mergeKey=None):
        previous = copy.deepcopy(self.data)
        func(self.data)
        if self.data == previous:
            return False
        if mergeKey is None or mergeKey != self._mergeKey or time.time() - self._changeTime > MERGE_TIME:
            self._undo = (self._undo + [previous])[-self.maxUndo:]
        self._mergeKey = mergeKey
        self._changeTime = time.time()
        self._redo = []
        self._Publish()
        return True

    def Undo(self):
        return self._Step(self._undo, self._redo)

    def Redo(self):
        return self._Step(self._redo, self._undo)

    def _Step(self, source, target):
        if not source:
            return False
        self._mergeKey = None
        target.append(self.data)
        self.data = source.pop()
        self._Publish()
        return True

    def Save(self):
        fileData = self._GetFileData()
        json.dumps(fileData) # Raises before touching the file if something can't be saved.
        scenefile.SaveSceneData(self.path, fileData)
        self.savedData = copy.deepcopy(self.data)
        self._mergeKey = None # So undo can return to what was saved.
        self._Publish()

    def IsUnsaved(self):
        return self.data != self.savedData

    # Makes the engine load this data, instead of what is in the file.
    def _Publish(self):
        scenefile.unsavedScenes[self.path] = self.data
        if self.isPrefab:
            scenefile.unsavedPrefabs[self.path] = self._GetFileData()
