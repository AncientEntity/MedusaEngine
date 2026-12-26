from pygame import K_w, K_s, K_a, K_d

from engine.constants import SPLASH_BUILDONLY
from engine.datatypes.inputaction import InputAction
from engine.ecs import Scene
from engine.networking.transport.networktcptransport import NetworkTCPTransport


class Game:
    def __init__(self):
        self.name = "Empty Game"
        self.startingScene : Scene = None
        self.startingSplashMode = SPLASH_BUILDONLY
        self.icon = None

        self.windowSize : tuple(int) = (800,600)
        self.startFullScreen = False
        self.resizableWindow = False # Will not be enabled on web platform
        self.vsync = True # Overrides self.targetFps except on headless where there is nothing to vsync to.
        self.targetFps = 60  # Will be overriden by self.targetFps, except on headless where there is nothing to vsync to.

        self.webCanvasPixelated = True # Determine if the web canvas of a web build is pixelated or not.
        self.webWarningOnClose = False # If True, it will trigger an "Are you sure?" in the browser before the tab closes.

        self.inputActions = {
            'up' : InputAction("up", K_w, True),
            'down' : InputAction("down", K_s, True),
            'left' : InputAction("left", K_a, True),
            'right' : InputAction("right", K_d, True),
        }

        # Multiplayer
        self.useNetworking = True # If False the network process is never started.
        self.transportName = "tcp"
        self.transportClass = NetworkTCPTransport

    # Called when the window is being closed. Return False to stay open.
    def OnQuitRequested(self):
        return True
