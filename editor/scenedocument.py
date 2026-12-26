import copy
import json

from engine.datatypes import scenefile

MAX_UNDO = 200


# A scene file that is open in the editor. All edits go through Change, which makes them undoable.
class SceneDocument:
    def __init__(self, path, data=None):
        self.path = path
        self.savedData = None if data else scenefile.LoadSceneData(path) # None if it was never saved.
        self.data = data or copy.deepcopy(self.savedData)
        self._undo = []
        self._redo = []
        self._Publish()

    @staticmethod
    def CreateNew(path):
        return SceneDocument(path, {"version": scenefile.SCENE_FILE_VERSION,
                                    "systems": [{"type": "engine.systems.renderer:RenderingSystem"},
                                                {"type": "engine.systems.ui:UISystem"}],
                                    "entities": []})

    # func modifies the data it is given.
    def Change(self, func):
        previous = copy.deepcopy(self.data)
        func(self.data)
        if self.data == previous:
            return False
        self._undo = self._undo[-MAX_UNDO:] + [previous]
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
        target.append(self.data)
        self.data = source.pop()
        self._Publish()
        return True

    def Save(self):
        json.dumps(self.data) # Raises before touching the file if something can't be saved.
        scenefile.SaveSceneData(self.path, self.data)
        self.savedData = copy.deepcopy(self.data)
        self._Publish()

    def IsUnsaved(self):
        return self.data != self.savedData

    # Makes the engine load this data, instead of what is in the file.
    def _Publish(self):
        scenefile.unsavedScenes[self.path] = self.data
