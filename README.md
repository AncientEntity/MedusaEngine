# MedusaEngine

Medusa is a FOSS Python based game engine for creating 2D games in Python with Pygame. It's not intended to be packaged as a module but is meant to be embedded directly into your project files.

Game demos below

# Requirements
Python 3.11 or newer

requirements.txt: 
```
cx_Freeze==8.5.3
pygame-ce==2.5.6
pygbag==0.9.3
pyzmq==27.1.0
```
- Make sure to double check the individual licenses for each requirement to know what you can and cannot do with them.
- Cx_freeze is only required if you use build/buildwindows.py
- pygbag is only required if you use build/buildweb.py
- Currently multiplayer is not supported on a web build

# Project Setup
- Setup instructions are intended for PyCharm. Setup for other IDEs may vary.

1. `git clone https://github.com/AncientEntity/MedusaEngine.git`
2. Open the project in PyCharm
3. Configure a new Python Interpreter/Virtual Environment (venv) for the project (Python 3.11>=)
4. Run `pip install -r requirements.txt` while in the venv (Inside PyCharm Terminal it should default to the venv automatically)
5. Done! Try running the run configuration "run game" as there is an example game that should run.

# Project Structure
Below is the intended project structure but doesn't necessarily need to be followed.
- `/build`: This directory contains build scripts and build outputs for the project. If you need to compile or build the project, you'll find the necessary scripts and configurations here.

- `/engine`: This directory contains engine files. These files are responsible for the core functionality of the engine, such as rendering, physics, and audio.

- `/game`: This directory contains the game files. Here you'll find the assets, scripts, and other resources that make up the game itself.

- `/editor`: This directory contains the editor. It is a regular game made with the engine, that runs the game in `/game` inside of it. It isn't included in builds.

# Editor
Run `main_editor.py` (or the "run editor" run configuration). It can create and edit scenes and prefabs, and play, pause and stop scenes.

- Click a value in the inspector to change it. A white property is set in the scene file, and the x next to it resets it.
- F1 lists every shortcut. With nothing selected, the inspector shows the scene's Tiled map and systems.
- Changes to the game's code, maps and art are loaded automatically. While playing this waits until you stop. Changes to `/engine` and `/editor` need a restart.
- Scenes made in code aren't listed. If a game has no scene files, its starting scene can still be viewed and played.

## Scene view
- Click to select, Ctrl+click to add or remove, and drag from an empty spot to box select. Drag an entity to move everything that is selected, or drag its arrows to move along one axis.
- Drag with the right or middle mouse button to move the camera, scroll to zoom, and press F to show the selected entity.
- The toolbar toggles the grid, snapping to it (hold Alt to do the opposite), and the outlines of colliders.
- Drag a prefab from the list into the scene to add it.
- While the game is paused, Step (F7) runs a single frame.

## Copying
Ctrl+C, Ctrl+X and Ctrl+V work on entities, components and systems, also between scenes, and on text while typing. Click the name of a component to select it. Entities are pasted at the mouse, or where they came from with Ctrl+Shift+V. Pasting a component in an entity that already has it only sets the copied properties.

## Preferences
Ctrl+, opens the preferences, such as the grid size and autosave. They are saved in `config/editor.json`, which isn't in git.

## Building
Ctrl+B opens the build settings, and builds the game for Windows or web without closing the editor. The settings are saved in `buildsettings.json`, and are also used when running `build/buildwindows.py` or `build/buildweb.py` yourself. The output of the last build is in `build/build.log`.

## Scene files
Scene files (`.scene`) are JSON, and are loaded by path: `self.game.LoadScene("game/scenes/example.scene")`. `startingScene` can be a path as well.

To add code to a scene file, make a scene class for it:
```python
class ExampleScene(FileScene): # from engine.scenes.filescene
    sceneFile = "game/scenes/example.scene"

    def LevelStart(self):
        super().LevelStart() # Creates the entities
```

The editor finds components and systems in `components/`, `systems/`, `prefabs/` and `scenes/`. A component's properties are its constructor's arguments and its public attributes. Scene and prefab files refer to these by module and name, so update the files after renaming or moving one.

## Prefabs
Prefab files (`.prefab`) contain an entity, and are used by scene files or created from code. Changing a prefab changes every entity made from it, except for properties that were set on that entity.
```python
assets.Instantiate("game/prefabs/skeleton.prefab", currentScene, position=[0, 0])
assets.NetInstantiate("game/prefabs/skeleton.prefab", currentScene, position=[0, 0]) # Replicated in multiplayer
```
A prefab only has data, so behaviour belongs in a system. Prefabs registered in code (`assets.prefabs`) still work.

## Edit mode
Each `EntitySystem` chooses which modes it runs in, in its `__init__`:
```python
self.activeInPlayMode = True  # default
self.activeInEditMode = False # default
```
A system that isn't active in the current mode stays in the scene, but none of its functions get called. Use `self.IsEditMode()` and `self.IsPlayMode()` to check the current mode. While the game is paused, only systems that are also active in edit mode are updated.

# Demos & Gifs

Knighty McKnightFace Demo [(play here)](https://anciententity.itch.io/knighty-mcknightyface) (source lives in master branch)

![python_EA7pzBiGDy](https://github.com/AncientEntity/MedusaEngine/assets/22735861/2d6d4a19-3c53-4a3e-b414-f3aecea981dd)

Knighty McKnightFace Demo [(play here)](https://anciententity.itch.io/knighty-mcknightyface) (source lives in master branch)

![python_BFsRluECuz](https://github.com/AncientEntity/MedusaEngine/assets/22735861/7ff670b8-0db8-4f6b-bd8f-63489d57ac3c)

Tiny Factory Demo [(play here)](https://anciententity.itch.io/tiny-factory-remastered) (source lives in tiny-factory-remake branch)

![chrome_qQIUbQQSkM](https://github.com/AncientEntity/MedusaEngine/assets/22735861/21df0074-4c44-4731-b59e-3c6df15cf031)

A* Pathfinding Demo [(play here)](https://anciententity.itch.io/medusa-astar-demo) (source lives in tilemap-pathfinding branch)

![python_JWMPJNHslx](https://github.com/user-attachments/assets/3a5f0afc-5813-4d55-9ef9-80f314c2cf8d)

Topdown Demo [(play here)](https://anciententity.itch.io/topdown-shooter-demo) (source lives in topdown branch)

![undefined - Imgur](https://github.com/user-attachments/assets/ed102781-46b1-4dcc-b0a6-10706a2b1545)

Topdown Demo [(play here)](https://anciententity.itch.io/topdown-shooter-demo) (source lives in topdown branch)
![python_nd4VQ0PyAy](https://github.com/user-attachments/assets/8c8a05a9-c495-4945-97f7-31cf07bc24ec)


# ThirdParty Demo License Notice

Several Medusa demos contain third party assets with their own separate licenses.

- [16x16 Dungeon Tileset](https://0x72.itch.io/dungeontileset-ii) - MIT License
- [Brackey's Platform Bundle](https://brackeysgames.itch.io/brackeys-platformer-bundle) - CC0
- [Pixeloid Mono Font](https://www.dafont.com/pixeloid-mono.font) - [SIL Open Font License V1.1](https://openfontlicense.org/open-font-license-official-text/)

Any assets not listed above are custom, and follow Medusa Engine's MIT License.


