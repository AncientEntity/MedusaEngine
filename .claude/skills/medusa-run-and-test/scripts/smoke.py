"""Run the game without a window: send input, take screenshots, and report crashes. See SKILL.md for usage."""
import argparse
import importlib
import sys
import traceback
from collections import Counter

import harness


def ParseArgs():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", help="module:Class, default is the game's startingScene")
    parser.add_argument("--frames", type=int, default=120, help="60 frames is about a second")
    parser.add_argument("--headless", action="store_true", help="run as a dedicated server (no rendering or UI)")
    parser.add_argument("--state", action="store_true", help="print the entities at the end")
    parser.add_argument("--at", nargs=3, action="append", default=[], metavar=("FRAME", "ACTION", "VALUE"),
                        help="keydown/keyup KEY, mouse X,Y, mousedown/mouseup BUTTON (0 is left), shot FILE.png")
    return parser.parse_args()


def Main():
    args = ParseArgs()
    sys.argv = [sys.argv[0]] + (["headless"] if args.headless else [])  # The engine looks for this.
    shotPaths = {}
    for frame, action, value in args.at:  # Resolved before harness changes the working directory.
        if action == "shot":
            from pathlib import Path
            shotPaths[value] = str(Path(value).resolve())
    harness.Setup()

    import pygame
    from game.bulletgame import BulletGame

    game = BulletGame()
    if args.scene:
        module, name = args.scene.split(":")
        game.startingScene = getattr(importlib.import_module(module), name)

    mouse = {"position": (0, 0), "buttons": [False, False, False]}
    pygame.mouse.get_pos = lambda: mouse["position"]
    pygame.mouse.get_pressed = lambda *a, **k: tuple(mouse["buttons"])

    actions = {}
    for frame, action, value in args.at:
        actions.setdefault(int(frame), []).append((action, value))

    def OnFrame(engine, frame):
        for action, value in actions.get(frame, []):
            if action in ("keydown", "keyup"):
                eventType = pygame.KEYDOWN if action == "keydown" else pygame.KEYUP
                pygame.event.post(pygame.event.Event(eventType, key=pygame.key.key_code(value)))
            elif action == "mouse":
                mouse["position"] = tuple(int(v) for v in value.split(","))
            elif action in ("mousedown", "mouseup"):
                mouse["buttons"][int(value)] = action == "mousedown"
            elif action == "shot":
                pygame.image.save(engine.display, shotPaths[value])
                print(f"Saved {shotPaths[value]}")
            else:
                raise ValueError(f"Unknown action: {action}")

        if frame < args.frames:
            return False
        if args.state:
            entities = engine.GetCurrentScene().entities
            print(f"Scene: {engine.GetCurrentScene().name}, {len(entities)} entities")
            for name, count in Counter(entity.name for entity in entities).items():
                position = next(entity.position for entity in entities if entity.name == name)
                print(f"  {count} x {name}, first at {[round(v, 1) for v in position]}")
        return True

    try:
        harness.RunEngine(game, OnFrame)
    except Exception:
        traceback.print_exc()
        print("SMOKE FAILED")
        sys.exit(1)
    print("SMOKE OK")


if __name__ == "__main__":
    Main()
