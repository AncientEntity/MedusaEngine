"""Shared by smoke.py and nettest.py. Runs the real Engine loop with a callback at the start of every frame."""
import asyncio
import atexit
import builtins
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def _ImportEngineLogging():
    """engine.logging deletes old files from ./logging when imported. Give each test process its own folder, so tests
    don't delete the user's logs, or crash trying to delete a file another test process has open."""
    folder = tempfile.mkdtemp(prefix="medusa-test-")
    atexit.register(shutil.rmtree, folder, ignore_errors=True)  # Runs after engine.logging closes its file.
    os.chdir(folder)
    try:
        import engine.logging
    finally:
        os.chdir(ROOT)  # Asset paths are relative to the repo root.
    # The real one opens a message box, which would wait forever for a click.
    engine.logging.CreateErrorBox = lambda message: None


def Setup():
    """Call before importing anything from engine or game."""
    sys.path.insert(0, str(ROOT))
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"

    realPrint = builtins.print
    def QuietPrint(*args, **kwargs):  # Sprite sheets print a line per sprite.
        if not (args and str(args[0]).startswith("[SpriteSheet]")):
            realPrint(*args, **kwargs)
    builtins.print = QuietPrint

    _ImportEngineLogging()


def RunEngine(game, onFrame):
    """onFrame(engine, frame) runs before each frame, and returns True to stop."""
    from engine.constants import SPLASH_DISABLED
    from engine.engine import Engine
    from engine.input import Input

    game.startingSplashMode = SPLASH_DISABLED
    game.vsync = False  # The dummy display has no vsync, so limit by targetFps instead.
    instance = Engine(game)

    realTick = Input.InputTick
    frame = 0
    def Tick():
        nonlocal frame
        if onFrame(instance, frame):
            instance.running = False
        frame += 1
        realTick()
    Input.InputTick = staticmethod(Tick)

    try:
        asyncio.run(instance.Start())
    finally:
        if getattr(instance, "_networkProcess", None):
            process = instance._networkProcess
            instance.NetworkShutdownProcess()
            process.join(3)


# The engine's network process imports the script that started it, and so this file, before it imports the engine.
if "--multiprocessing-fork" in sys.orig_argv:
    _ImportEngineLogging()
