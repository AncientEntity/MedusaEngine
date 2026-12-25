import time

from engine.ecs import EntitySystem, Scene


class GameClock:
    """Time as the game world sees it, so that pausing and hit-stop only have to change it here."""
    dt = 0.0      # World time. Zero while paused.
    rawDt = 0.0   # Real time, for menus, fades and music
    time = 0.0    # World seconds since the scene started
    paused = False
    fixedDt = None  # Set by tests to run faster than real time

    _freeze = 0.0

    @staticmethod
    def Freeze(seconds):
        """A very short stop, to give a hit some weight."""
        GameClock._freeze = max(GameClock._freeze, seconds)


class ClockSystem(EntitySystem):
    """Has to be the first system in a scene."""
    def __init__(self):
        super().__init__([])
        self._last = None

    def OnEnable(self, currentScene: Scene):
        GameClock.dt = GameClock.rawDt = GameClock.time = GameClock._freeze = 0.0
        GameClock.paused = False
        self._last = time.perf_counter()

    def Update(self, currentScene: Scene):
        # Not engine.deltaTime: that is measured with time.time(), which moves in 16ms steps on Windows.
        now = time.perf_counter()
        GameClock.rawDt = GameClock.fixedDt or min(0.05, now - self._last)
        self._last = now

        if GameClock.paused:
            GameClock.dt = 0.0
        elif GameClock._freeze > 0:
            GameClock._freeze -= GameClock.rawDt
            GameClock.dt = 0.0
        else:
            GameClock.dt = GameClock.rawDt
        GameClock.time += GameClock.dt
