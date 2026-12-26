from editor.scenes.editorscene import EditorScene
from editor.preferences import Preferences
from engine.constants import SPLASH_DISABLED
from engine.game import Game


# The editor is a regular game, which runs another game inside of it (see EmbeddedEngine).
class EditorGame(Game):
    def __init__(self, editedGame : Game):
        super().__init__()
        self.editedGame = editedGame

        self.name = f"Medusa Editor - {editedGame.name}"
        self.startingScene = EditorScene
        self.startingSplashMode = SPLASH_DISABLED
        self.preferences = Preferences()
        self.windowSize = self._GetWindowSize()
        self.resizableWindow = True

        self.inputActions = editedGame.inputActions # Input is global, so the edited game reads its actions from here.
        self.useNetworking = False # The edited game has its own network process.

        self.onQuitRequested = None # Set by EditorScene

    def _GetWindowSize(self):
        size = self.preferences.state.get("windowSize")
        if self.preferences.Get("rememberWindowSize") and isinstance(size, list) and len(size) == 2 \
                and all(isinstance(length, int) and 400 <= length <= 10000 for length in size):
            return tuple(size)
        return 1340, 720

    def OnQuitRequested(self):
        return self.onQuitRequested() if self.onQuitRequested else True
