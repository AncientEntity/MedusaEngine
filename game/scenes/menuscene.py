from engine.ecs import Scene
from game.systems.curtain import CurtainSystem
from game.systems.jukebox import JukeboxSystem, Music
from game.systems.menusystem import MenuSystem
from game.systems.stage import StageSystem
from game.systems.titlesystem import TitleSystem


class MenuScene(Scene):
    def __init__(self):
        super().__init__()
        self.name = "Main Menu"
        self.systems = [StageSystem(), JukeboxSystem(), MenuSystem(), TitleSystem(), CurtainSystem()]
        Music("music_menu")
