from editor.scenes.editorscene import EditorScene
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
        self.windowSize = (1340, 720)
        self.resizableWindow = True

        self.inputActions = editedGame.inputActions # Input is global, so the edited game reads its actions from here.
        self.useNetworking = False # The edited game has its own network process.

        self.onQuitRequested = None # Set by EditorScene

    def OnQuitRequested(self):
        return self.onQuitRequested() if self.onQuitRequested else True
