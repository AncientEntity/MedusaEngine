import time


# Wall clock time that stops while the game is paused. Identical to time.time() if the game is never paused.
# Use this instead of time.time() for anything that should freeze with the game (animations, timed events, ...).
class GameClock:
    _pausedDuration = 0
    _pausedAt = None

    @staticmethod
    def Now():
        currentTime = time.time() if GameClock._pausedAt is None else GameClock._pausedAt
        return currentTime - GameClock._pausedDuration

    # Skips ahead, used by the editor to step through frames.
    @staticmethod
    def Advance(seconds):
        GameClock._pausedDuration -= seconds

    @staticmethod
    def SetPaused(paused : bool):
        if paused == GameClock.IsPaused():
            return
        if paused:
            GameClock._pausedAt = time.time()
        else:
            GameClock._pausedDuration += time.time() - GameClock._pausedAt
            GameClock._pausedAt = None

    @staticmethod
    def IsPaused():
        return GameClock._pausedAt is not None
