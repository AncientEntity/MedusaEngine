import importlib
import importlib.util
import os
import sys
import time

from engine.datatypes.assetmanager import assets

GAME_FOLDER = "game"
WATCHED_EXTENSIONS = (".py", ".tmj", ".png", ".ogg", ".wav", ".mp3", ".ttf")
CHECK_INTERVAL = 0.5


# Notices when files of the game change, and replaces the game's loaded modules with new ones.
class CodeReloader:
    def __init__(self):
        self._loadedFiles = self._ScanFiles()
        self._previousScan = self._loadedFiles
        self._nextCheckTime = 0

    # Waits for files to stay the same between two checks, as they might still be getting written.
    def HasChanged(self):
        if time.time() >= self._nextCheckTime:
            self._nextCheckTime = time.time() + CHECK_INTERVAL
            scan = self._ScanFiles()
            isStable = scan == self._previousScan
            self._previousScan = scan
            return isStable and scan != self._loadedFiles
        return False

    def HasChangedNow(self):
        return self._ScanFiles() != self._loadedFiles

    # Returns a new instance of the game. If the new code can't be imported the old code is kept, and the error is raised.
    def Reload(self, game):
        self._loadedFiles = self._ScanFiles()
        oldModules = {name: module for name, module in sys.modules.items() if self._IsGameModule(name)}
        oldPrefabs = dict(assets.prefabs)
        try:
            self._RemoveGameModules()
            for name, prefab in oldPrefabs.items():
                if self._IsGameModule(prefab.__module__):
                    assets.prefabs.pop(name)
            importlib.invalidate_caches()
            newGame = getattr(importlib.import_module(type(game).__module__), type(game).__name__)()
            # Scene files load components and systems by name, so import those now to find errors in them.
            for name in oldModules:
                if name not in sys.modules and importlib.util.find_spec(name): # No spec if the file was deleted.
                    importlib.import_module(name)
            return newGame
        except (Exception, SystemExit):
            self._RemoveGameModules()
            sys.modules.update(oldModules)
            assets.prefabs = oldPrefabs
            raise

    def _RemoveGameModules(self):
        for name in [name for name in sys.modules if self._IsGameModule(name)]:
            sys.modules.pop(name)

    def _IsGameModule(self, name):
        return name == GAME_FOLDER or name.startswith(GAME_FOLDER + ".")

    def _ScanFiles(self):
        files = {}
        for folder, subFolders, fileNames in os.walk(GAME_FOLDER):
            if "__pycache__" in subFolders:
                subFolders.remove("__pycache__")
            for fileName in fileNames:
                if fileName.endswith(WATCHED_EXTENSIONS):
                    path = os.path.join(folder, fileName)
                    try:
                        info = os.stat(path)
                    except OSError:
                        continue # Deleted since os.walk found it.
                    files[path] = (info.st_mtime_ns, info.st_size)
        return files
