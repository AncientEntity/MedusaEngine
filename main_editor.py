from engine.engine import *
import asyncio

from editor import editorgame
from game import bulletgame

if __name__ == "__main__":
    editorInstance = Engine(editorgame.EditorGame(bulletgame.BulletGame()))
    asyncio.run(editorInstance.Start())
