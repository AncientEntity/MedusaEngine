from engine.ecs import Scene
from game.core.levels import FLOORS
from game.core.session import ROOMS_PER_FLOOR, session
from game.systems.curtain import CurtainSystem
from game.systems.jukebox import JukeboxSystem, Music
from game.systems.lampsystem import LampSystem
from game.systems.menusystem import MenuSystem
from game.systems.motionsystem import MotionSystem
from game.systems.roomsystem import RoomSystem
from game.systems.stage import StageSystem


class RoomScene(Scene):
    """The room that session.run is up to"""
    def __init__(self):
        super().__init__()
        self.name = "Room"
        theme = FLOORS[session.run.room // ROOMS_PER_FLOOR]["theme"]
        room = RoomSystem()
        self.systems = [StageSystem(), JukeboxSystem(), MenuSystem(), room, MotionSystem(room), LampSystem(theme), CurtainSystem()]
        Music(f"music_{theme}")
