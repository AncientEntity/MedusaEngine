---
name: medusa-run-and-test
description: Run and check a MedusaEngine game without a window - scripted key and mouse input, screenshots, crash detection, and automated multiplayer tests with a real server and clients. Use after changing engine/ or game/ code, when asked to run, test or screenshot the game, or to reproduce a crash or networking bug.
---

# Running and testing

There is no test suite. Two scripts here run the real engine loop and exit with code 1 on failure:

| Script | Use for |
|---|---|
| `scripts/smoke.py` | One game: does it crash, how does it look, does input work |
| `scripts/nettest.py` | A server and several clients: replication, RPCs, joins |

Run them with the project's virtual environment, usually `venv/Scripts/python.exe` on Windows. They find the repo root themselves. Logs go to a temporary folder instead of `logging/`.

## smoke.py

```bash
venv/Scripts/python.exe .claude/skills/medusa-run-and-test/scripts/smoke.py \
  --frames 150 --state \
  --at 40 keydown d --at 100 keyup d --at 140 shot shot.png
```

- `--scene game.scenes.sidescrollingscene:SideScrollingScene` picks a scene. The default is the game's `startingScene`.
- `--frames N`: about 60 per second, in real time.
- `--state` prints the entities and positions at the end.
- `--headless` runs as a dedicated server, with no rendering, UI or audio systems.
- `--at FRAME ACTION VALUE`, repeatable:
  - `keydown KEY` / `keyup KEY`: pygame key names such as `d`, `space`, `left`
  - `mouse X,Y`: **window pixels**, from the top left
  - `mousedown 0` / `mouseup 0`: 0 is the left button
  - `shot FILE.png`: saves the window. Write it outside the repo, then look at the image.

It prints `SMOKE OK`, or a traceback and `SMOKE FAILED`. **`SMOKE OK` only means nothing crashed.** To confirm a feature works, take a screenshot or compare `--state` output.

To click a button, move the mouse there, wait a few frames so the hover state updates, then press: `--at 20 mouse 400,300 --at 25 mousedown 0 --at 30 mouseup 0`.

Saved key binds in `config/binds.cfg` apply here too. If an action doesn't respond to its default key, check there.

## nettest.py

```bash
venv/Scripts/python.exe .claude/skills/medusa-run-and-test/scripts/nettest.py [scenario.py] [--clients 2] [--seconds 8] [--verbose]
```

It starts one dedicated server and the clients as separate processes, connects them on a free local port, and runs a scenario. With no file it runs `scripts/example_scenario.py`, a quick check that networking works at all.

To test something specific, copy the example to a temporary folder and edit it. A scenario is a Python file that:

- sets `startingScene` to a `Scene` class. The script does the hosting and connecting.
- reads its role from `os.environ["MEDUSA_ROLE"]`: `host`, `client1`, `client2`, ...
- prints `CHECK ok <name>` or `CHECK FAIL <name>`

The run fails if any check fails, a process crashes or hangs, or **a role prints no checks at all**.

- It can import from `game/`, so test real prefabs and systems where possible. Code that needs rendering won't work, because every role runs headless.
- Check that the test can fail: break the expected value once and confirm that it does.
- The server starts first, so its clock is ahead. Leave a few seconds before checking, and keep checks before `--seconds` runs out.
- Use at least 2 clients. Many ownership bugs don't show with one.
- Use `--verbose` to see the engine's own logs.

## Testing part of the engine

For a single system you can skip the engine loop. Run this from the repo root:

```python
import os
os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame
pygame.init()
display = pygame.display.set_mode((800, 600))   # before creating any Sprite

class FakeEngine:
    deltaTime = 1 / 60
    frameStartTime = 0
FakeEngine.display = display

scene = Scene()
scene.game = FakeEngine()
scene.systems = [RenderingSystem(), MySystem()]
scene.Init()
scene.Update()   # one frame
```

## Running it for real

- `python main.py`: a normal window, for a person to play. The scripts can't judge feel, sound, smoothness or real display behaviour, so say what still needs a human check.
- `python main.py headless`: a dedicated server. It runs until stopped.
- Avoid launching the real game from an automated run. On an error, the engine opens a message box and waits for a click.

## When something fails

- `'NoneType' object has no attribute 'cameraPosition'` with `--headless`: game code used `RenderingSystem.instance`, which doesn't exist on a server. That only matters if the game is meant to run as one.
- `PermissionError` or `FileNotFoundError` from `engine/logging.py` at startup: too many copies of the game are running from one folder. Each deletes old files from `logging/`, and they collide. The scripts here avoid this.
- `KeyError` from `scene.components[...]`: see `medusa-entity-systems`.
