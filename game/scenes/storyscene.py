from engine.ecs import Scene
from game.core.session import session
from game.systems.curtain import CurtainSystem
from game.systems.jukebox import JukeboxSystem, Music
from game.systems.menusystem import MenuSystem
from game.systems.stage import StageSystem
from game.systems.storysystem import StorySystem


class StoryScene(Scene):
    """Between floors, and at the end. session.story says which"""
    def __init__(self):
        super().__init__()
        self.name = "Story"
        self.systems = [StageSystem(), JukeboxSystem(), MenuSystem(), StorySystem(), CurtainSystem()]
        Music("music_up" if session.story == "gameover" else "music_tea")
