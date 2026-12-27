"""Records the gameplay shown on each cabinet's screen, by playing the real game with scripted keys and no window.
Run from the repo root with the project's venv, then shrink the results with make_art.py (needs Pillow):
    python game/arcade/tools/make_clips.py [key ...]"""
import importlib
import os
import subprocess
import sys

sys.path.insert(0, os.path.abspath(".claude/skills/medusa-run-and-test/scripts"))
import harness

SIZE = (216, 120)
FRAMES, EVERY = 40, 6   # 4 seconds at 10 frames a second

# start: frame recording begins. crop: part of the window to show. keys: (frame, key, frames held), or (frame, x, y) to click.
# aim: (frame, x, y) points for the mouse to glide between.
# scene: module:Class to start in, inside the game's folder. onBeat: (frame, key) to tap the key on every beat from then on.
SCRIPTS = {
    "flipcrawl": dict(start=430, crop=(270, 570, 660, 367), keys=[(60, "return", 5), (230, "return", 5), (400, "space", 5)]
                      + [(470 + i * 34, "a" if i % 2 else "d", 14) for i in range(8)]),
    "deckhand": dict(start=440, crop=(200, 60, 1100, 611), keys=[(60, 720, 386), (450, "space", 50), (570, "space", 34), (640, "space", 60)]),
    "hushpuppies": dict(start=520, crop=(0, 190, 1080, 600), keys=[(60, "return", 5), (230, "return", 5), (420, "return", 5), (520, "w", 45), (550, "a", 85),
                                         (640, "s", 60), (705, "e", 5), (715, "d", 60)]),
    "tilldeath": dict(start=330, crop=(160, 200, 1000, 556), keys=[(60, "return", 5), (330, "d", 62), (350, "space", 12), (396, "x", 5), (415, "d", 40),
                                       (425, "space", 14), (480, "r", 5)]),
    "deadheat": dict(start=850, crop=(200, 100, 880, 489), keys=[(60, "return", 5), (230, "return", 5), (400, "return", 5), (640, "w", 140),
                                      (800, "space", 5), (815, "w", 300), (880, "d", 22), (960, "a", 30), (1040, "d", 20)]),
    "leadthemhome": dict(start=1140, crop=(120, 80, 990, 550), keys=[(90, 246, 378), (330, 600, 624)],
                         aim=[(420, 700, 400), (900, 850, 330), (1140, 900, 300), (1220, 640, 420), (1300, 420, 330), (1380, 700, 480)]),
    "keeptime": dict(start=1000, crop=(340, 90, 780, 433), keys=[(90, 378, 306), (270, "1", 5)]
                     + [(290 + i * 24, 192 + 56 * c + 28, 84 + 56 * r + 28) for i, (c, r) in enumerate(
                         [(4, 3), (6, 5), (8, 3), (10, 5), (12, 3), (5, 6), (7, 2), (9, 6), (11, 2)])] + [(560, "return", 5)]),
    "tinyfactory": dict(start=240, crop=(20, 212, 486, 270), keys=[]),   # The factory behind the title screen
    "jellylinks": dict(start=204, crop=(200, 170, 960, 533), scene="scenes.holescene:HoleScene", keys=[(220, "space", 5), (262, "space", 5)]),
    "noisecomplaint": dict(start=420, crop=(290, 160, 640, 356), scene="scenes.fightscene:FightScene", keys=[(150, "d", 110)], onBeat=(300, "j")),
    "undermost": dict(start=90, crop=(440, 230, 810, 450), keys=[]),   # The town behind the title screen
}


def Record(key):
    harness.Setup()
    import pygame
    script = SCRIPTS[key]
    mouse = {"position": (0, 0), "down": False}
    pygame.mouse.get_pos = lambda: mouse["position"]
    pygame.mouse.get_pressed = lambda *a, **k: (mouse["down"], False, False)
    actions = {}
    for frame, a, b in script["keys"]:
        if isinstance(a, str):
            actions.setdefault(frame, []).append((pygame.KEYDOWN, a))
            actions.setdefault(frame + b, []).append((pygame.KEYUP, a))
        else:
            actions.setdefault(frame, []).append(("move", (a, b)))
            actions.setdefault(frame + 8, []).append(("press", True))
            actions.setdefault(frame + 14, []).append(("press", False))
    strip = pygame.Surface((SIZE[0], SIZE[1] * FRAMES))
    count = 0

    game = importlib.import_module(f"game.{key}.bulletgame").BulletGame()
    if "scene" in script:
        module, name = script["scene"].split(":")
        game.startingScene = getattr(importlib.import_module(f"game.{key}.{module}"), name)
    lastBeat = 0

    def TapOnBeat(frame, beatKey):
        nonlocal lastBeat
        from game.noisecomplaint.rhythm import conductor
        if int(conductor.beat) != lastBeat:
            lastBeat = int(conductor.beat)
            actions.setdefault(frame, []).append((pygame.KEYDOWN, beatKey))
            actions.setdefault(frame + 5, []).append((pygame.KEYUP, beatKey))

    def OnFrame(engine, frame):
        nonlocal count
        if "onBeat" in script and frame >= script["onBeat"][0]:
            TapOnBeat(frame, script["onBeat"][1])
        for (start, x, y), (end, x2, y2) in zip(script.get("aim", []), script.get("aim", [])[1:]):
            if start <= frame <= end:
                t = (frame - start) / (end - start)
                mouse["position"] = (int(x + (x2 - x) * t), int(y + (y2 - y) * t))
        for kind, value in actions.get(frame, []):
            if kind == "move":
                mouse["position"] = value
            elif kind == "press":
                mouse["down"] = value
            else:
                pygame.event.post(pygame.event.Event(kind, key=pygame.key.key_code(value)))
        if frame >= script["start"] and (frame - script["start"]) % EVERY == 0:
            crop = script.get("crop") or engine.display.get_rect()
            strip.blit(pygame.transform.smoothscale(engine.display.subsurface(crop), SIZE), (0, count * SIZE[1]))
            count += 1
        return count == FRAMES

    harness.RunEngine(game, OnFrame)
    pygame.image.save(strip, f"game/arcade/art/clip_{key}.png")
    print("Recorded", key)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--one":
        key = sys.argv.pop()
        sys.argv.pop()
        Record(key)
    else:   # A process each, as they all run in real time.
        jobs = [subprocess.Popen([sys.executable, __file__, "--one", key]) for key in sys.argv[1:] or SCRIPTS]
        sys.exit(max(job.wait() for job in jobs))
