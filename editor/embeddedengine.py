import os
import time
import traceback
from contextlib import contextmanager

import pygame

import engine.logging
from editor.codereloader import CodeReloader
from engine.constants import MODE_EDIT, MODE_PLAY, NET_CLIENT, NET_HOST, NET_NONE
from engine.datatypes.scenefile import ClearCaches, FindReference, GetReference
from engine.datatypes.viewport import Viewport
from engine.engine import Engine
from engine.input import Input
from engine.logging import Log, LOG_INFO, LOG_WARNINGS
from engine.networking.networkstate import NetworkState
from engine.scenes.filescene import FileScene
from engine.systems.renderer import RenderingSystem
from engine.tools.gameclock import GameClock

STEP_TIME = 1 / 60 # Seconds that pass when stepping a frame.
FILE_ENTITY = "$file" # First part of the key of entities that are in the scene file.


# Runs a game inside of another running engine. It draws to a surface instead of the window, and is ticked by its host.
# To the game it looks like the regular engine.
#
# Scenes are identified by a string, so they stay the same when the game's code is reloaded. It is the path of a scene or
# prefab file, or a reference to a scene class ("module:Class").
class EmbeddedEngine(Engine):
    def __init__(self, game):
        hostEngine = Engine._instance
        super().__init__(game)
        Engine._instance = hostEngine

        self.mode = MODE_EDIT
        self.openScene = None # The scene being edited. Playing starts from it, and stopping returns to it.
        self.lastError = None
        self.reloadError = None # Why the newest code can't be loaded, None if it is loaded.
        self.viewport = Viewport(self._game.windowSize)

        self._editCameras = {} # {scene : (camera position, zoom)}
        self._entityKeys = {} # {entity : entity key}

        self._stopRequested = False
        self._stepRequested = False
        self.codeReloader = CodeReloader()
        self.codeVersion = 0 # Goes up each time the game's code is reloaded.

        # Engine globals that belong to the game, swapped in while it runs.
        self._renderingInstance = None
        self._windowResizedHooks = {}

    def LoadGame(self):
        self.gameName = self._game.name

    def Init(self):
        if self._game.useNetworking:
            self.NetworkCreateProcess()
        self.CreateDisplay()
        self._lastTickStart = time.time()
        self.running = True

    def CreateDisplay(self):
        self.SetDisplayMode(self._game.windowSize, False)

    def SetDisplayMode(self, resolution, isFullscreen : bool):
        self.display = pygame.Surface(self._game.windowSize if isFullscreen else resolution)
        self.viewport.displaySize = self.display.get_size()

    @contextmanager
    def _AsActiveEngine(self):
        previous = (Engine._instance, RenderingSystem.instance, Input.onWindowResized, Input.viewport)
        previousErrorBox = engine.logging.CreateErrorBox
        engine.logging.CreateErrorBox = lambda message: None # Errors are shown in the status bar instead.
        Engine._instance = self
        RenderingSystem.instance = self._renderingInstance
        Input.onWindowResized = self._windowResizedHooks
        Input.viewport = self.viewport
        try:
            yield
        finally:
            self._renderingInstance = RenderingSystem.instance
            Engine._instance, RenderingSystem.instance, Input.onWindowResized, Input.viewport = previous
            engine.logging.CreateErrorBox = previousErrorBox

    # ---- Controls ----

    def OpenScene(self, scene):
        self.openScene = scene
        self.lastError = self.reloadError
        self._SwitchMode(MODE_EDIT)

    # Loads the open scene again, after its scene file was edited.
    def ReloadOpenScene(self):
        self.OpenScene(self.openScene)

    def Play(self):
        if self.mode == MODE_PLAY or not self.openScene:
            return
        if (self.reloadError or self.codeReloader.HasChangedNow()) and not self.ReloadCode():
            return # Playing the old code would be confusing.
        self.lastError = None
        self._SwitchMode(MODE_PLAY)

    # Replaces the game's code with what is on disk, and loads the open scene again. Returns if it worked.
    def ReloadCode(self):
        self.reloadError = None
        with self._AsActiveEngine():
            self._UnloadScene()
            ClearCaches()
            try:
                newGame = self.codeReloader.Reload(self._game)
            except (Exception, SystemExit) as error:
                self.reloadError = "Can't load the new code: " + self._DescribeError(error)
                Log("Couldn't reload the game's code:\n" + "".join(traceback.format_exception(error)), LOG_WARNINGS)
            else:
                self._game = newGame
                self.gameName = newGame.name
                self._transportName = newGame.transportName
                self._transportClass = newGame.transportClass
                self.CreateDisplay()
                self.codeVersion += 1
                Input.Init(newGame.inputActions)
                Log("Reloaded the game's code", LOG_INFO)
        self.ReloadOpenScene()
        return self.reloadError is None

    def Stop(self):
        if self.mode != MODE_EDIT:
            self._SwitchMode(MODE_EDIT)

    def SetPaused(self, paused : bool):
        if self.mode != MODE_PLAY or paused == self.paused:
            return
        self.paused = paused
        if self._currentScene:
            self._currentScene.paused = paused
        GameClock.SetPaused(paused)
        if pygame.mixer.get_init():
            pygame.mixer.pause() if paused else pygame.mixer.unpause()

    # Runs a single frame while paused.
    def Step(self):
        self._stepRequested = self.mode == MODE_PLAY and self.paused

    # The game asking to quit only stops playing.
    def Quit(self):
        self._stopRequested = True

    # Called when the editor itself closes.
    def Shutdown(self):
        with self._AsActiveEngine():
            self._UnloadScene()
        if self._networkProcess:
            self.NetworkShutdownProcess()

    # ---- Running ----

    def Tick(self):
        with self._AsActiveEngine():
            try:
                self._TickGame()
            except (Exception, SystemExit) as error:
                self._HandleGameError(error)
        if self._stopRequested:
            self._stopRequested = False
            self.Stop()

    def _TickGame(self):
        isStepping, self._stepRequested = self._stepRequested and self.paused, False
        if isStepping:
            self.SetPaused(False)
            GameClock.Advance(STEP_TIME)
        tickStart = time.time()
        self.deltaTime = 0 if self.paused else min(tickStart - self._lastTickStart, self.maxDeltaTime)
        if isStepping:
            self.deltaTime = STEP_TIME
        self._lastTickStart = tickStart
        self.frameStartTime = GameClock.Now()

        if self._queuedScene:
            self._LoadQueuedScene()
        if self.mode == MODE_PLAY:
            self.NetworkTick()
        if self._currentScene:
            self._currentScene.Update()
        if isStepping:
            self.SetPaused(True)

    def _SwitchMode(self, mode):
        with self._AsActiveEngine():
            self._UnloadScene()
            self.mode = mode
            self.paused = False
            self._stopRequested = False
            GameClock.SetPaused(mode == MODE_EDIT) # Animations and particles stand still in edit mode.
            try:
                self.LoadScene(self.openScene if self.IsSceneFile(self.openScene) else FindReference(self.openScene))
                self._LoadQueuedScene()
            except (Exception, SystemExit) as error:
                self._HandleGameError(error)

    def _HandleGameError(self, error):
        if isinstance(error, SystemExit): # The game called exit()
            self._stopRequested = True
            return

        self.lastError = self._DescribeError(error)
        Log("Game error:\n" + "".join(traceback.format_exception(error)), LOG_WARNINGS)
        if self.mode == MODE_PLAY:
            self._stopRequested = True
        self._queuedScene = None
        self._UnloadScene()

    def _DescribeError(self, error):
        if isinstance(error, SyntaxError): # The traceback only has the line that imported the file.
            return f"{type(error).__name__}: {error.msg} ({os.path.basename(error.filename or '?')}:{error.lineno})"
        location = traceback.extract_tb(error.__traceback__)[-1]
        return f"{type(error).__name__}: {error} ({os.path.basename(location.filename)}:{location.lineno})"

    @staticmethod
    def IsSceneFile(scene):
        return ":" not in scene

    @staticmethod
    def GetSceneId(sceneInstance):
        if type(sceneInstance).__module__ == FileScene.__module__:
            return sceneInstance.sceneFile
        return GetReference(type(sceneInstance))

    def _UnloadScene(self):
        scene = self._currentScene
        self._currentScene = None
        self._queuedScene = None
        self._entityKeys = {}
        if scene:
            if self.mode == MODE_EDIT and self._renderingInstance in scene.systems:
                self._editCameras[self.GetSceneId(scene)] = (list(self._renderingInstance.cameraPosition), self._renderingInstance._zoom)
            try:
                scene.Disable()
            except Exception:
                Log("Game error while closing the scene:\n" + traceback.format_exc(), LOG_WARNINGS)
        self._windowResizedHooks.clear()
        RenderingSystem.instance = None
        if self.mode == MODE_PLAY:
            if pygame.mixer.get_init():
                pygame.mixer.stop()
                pygame.mixer.music.stop()
            self._ResetNetworking()

    def _LoadQueuedScene(self):
        super()._LoadQueuedScene()
        scene = self._currentScene

        # Entities from a scene file are identified by their index in it.
        # Any other is identified by its name, and how many entities before it have the same name.
        nameCounts = {}
        fileEntities = getattr(scene, "fileEntities", [])
        for i, entity in enumerate(fileEntities):
            if entity:
                self._entityKeys[entity] = (FILE_ENTITY, i)
        for entity in scene.entities:
            if entity in self._entityKeys:
                continue
            index = nameCounts.get(entity.name, 0)
            nameCounts[entity.name] = index + 1
            self._entityKeys[entity] = (entity.name, index)

        sceneId = self.GetSceneId(scene)
        if self.mode == MODE_EDIT and sceneId in self._editCameras and RenderingSystem.instance:
            position, zoom = self._editCameras[sceneId]
            RenderingSystem.instance.cameraPosition = position[:]
            if zoom != 1:
                self.SetZoom(zoom)

        if getattr(scene, "loadErrors", None):
            self.lastError = scene.loadErrors[0]

    def _ResetNetworking(self):
        if NetworkState.identity & NET_CLIENT:
            self.NetworkClientDisconnect()
        if NetworkState.identity & NET_HOST:
            self.NetworkHostStop()
        NetworkState.identity = NET_NONE
        NetworkState.clientId = -1
        NetworkState.rpcQueue.clear()
        for hooks in (NetworkState.serverOnTransportOpen, NetworkState.onClientConnect, NetworkState.onClientDisconnect,
                      NetworkState.onConnectSuccess, NetworkState.onConnectFail, NetworkState.onDisconnect):
            hooks.clear()
        Input._networkActionState.clear()
        self.clientInitialized = False
        self.connections.clear()
        self.connectionsReference.clear()
        self._queuedNetworkEvents.clear()

    # ---- Editing ----

    def GetEntityKey(self, entity):
        return self._entityKeys.get(entity)

    def FindEntity(self, key):
        for entity, entityKey in self._entityKeys.items():
            if entityKey == key:
                return entity if entity.IsAlive() else None
        return None

    # {index in the scene file : entity}, without those that were deleted or couldn't be created.
    def GetFileEntities(self):
        return {key[1]: entity for entity, key in self._entityKeys.items() if key[0] == FILE_ENTITY and entity.IsAlive()}

    # Only for edit mode, it isn't used when playing.
    def SetZoom(self, zoom):
        rendering = self.GetRendering()
        if rendering:
            rendering._zoom = zoom
            rendering.InitializeScreenData()

    def GetRendering(self):
        return self._currentScene.GetSystemByClass(RenderingSystem) if self._currentScene else None
