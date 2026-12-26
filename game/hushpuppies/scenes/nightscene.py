"""One night in one house."""
import pygame

from engine.datatypes.assetmanager import assets
from engine.components.rendering.spriterenderer import SpriteRenderer
from game.hushpuppies import controls, prefabs, sound
from game.hushpuppies.components.actors import CatComponent, DogComponent
from game.hushpuppies.components.kitchen import StationComponent
from game.hushpuppies.constants import (DEPTH_CONES, DEPTH_FLOOR, DEPTH_FX, DEPTH_HUD, DEPTH_SMELL, DEPTH_WALLS,
                            HUD_H, COLS, ROWS, TILE, AMBER, CREAM, MIST, RED, TileAt, TileCentre)
from game.hushpuppies.content.grid import Grid
from game.hushpuppies.content.levels import ENDLESS, ENDLESS_DOGS, NIGHTS
from game.hushpuppies.savedata import save
from game.hushpuppies.scenes.jamscene import JamScene
from game.hushpuppies.systems.catsystem import CatSystem
from game.hushpuppies.systems.depthsystem import DepthSystem
from game.hushpuppies.systems.dogsystem import DogSystem
from game.hushpuppies.systems.fxsystem import FxSystem
from game.hushpuppies.systems.hudsystem import HudSystem
from game.hushpuppies.systems.kitchensystem import KitchenSystem
from game.hushpuppies.systems.menusystem import Button, Menu
from game.hushpuppies.systems.nightsystem import NightSystem
from game.hushpuppies.systems.overlaysystem import OverlaySystem
from game.hushpuppies.systems.smellsystem import SmellSystem
from game.hushpuppies.ui import housepainter
from game.hushpuppies.ui.menus import HelpMenu, VolumeSliders
from game.hushpuppies.ui.nightcards import DrawIntro, DrawResult

ENDLESS_NIGHT = -1


class NightScene(JamScene):
    nightIndex = 0      # Which night to load. Set before LoadScene, which takes no arguments.
    skipIntro = False   # Set by a restart

    def __init__(self):
        super().__init__()
        self.index = NightScene.nightIndex
        self.isEndless = self.index == ENDLESS_NIGHT
        self.level = ENDLESS if self.isEndless else NIGHTS[self.index]
        self.name = "Night: " + self.level.name
        self.grid = Grid(self.level)
        self.coat = save.coat

        self.night = NightSystem(self.level)
        self.smell = SmellSystem()
        self.fx = FxSystem()
        self.kitchen = KitchenSystem()
        self.pausable = [CatSystem(), self.kitchen, self.smell, DogSystem(), self.night]
        self.systems = self.pausable + [self.fx, OverlaySystem(), DepthSystem(), HudSystem(), self.menus, self.wipe,
                                        self.rendering]
        self.cat = None
        self.fanOn = False
        self.isIntro = True
        self.announcement = None        # [words, age]
        self.hasFocus = False
        self.resultMenu = None
        self.resultDelay = 0.0
        self.waitingDogs = []           # All-nighter dogs that haven't turned up yet

    def Init(self):
        self.PaintHouse()
        self.hazeCanvas = self.Canvas("Haze", DEPTH_SMELL, False, (COLS * TILE, ROWS * TILE), (0, HUD_H / 2))
        self.groundCanvas = self.Canvas("Cones", DEPTH_CONES, False)
        self.fxCanvas = self.Canvas("Effects", DEPTH_FX, False)
        self.hudCanvas = self.Canvas("Hud", DEPTH_HUD)
        self.BuildHouse()
        super().Init()
        if NightScene.skipIntro:
            NightScene.skipIntro = False
            self.StartNight()
        else:
            self.menus.Open(Menu([Button("Sneak in", self.StartNight)], centre=(0, 88), width=110, panel=False, dim=150,
                                 draw=lambda canvas, menu: DrawIntro(canvas, menu, self), onBack=self.ToMenu))

    # ---- Building ----

    def PaintHouse(self):
        floor, walls = housepainter.PaintHouse(self.grid)
        for name, surface, depth in (("Floor", floor, DEPTH_FLOOR), ("Walls", walls, DEPTH_WALLS)):
            renderer = SpriteRenderer(None, depth)
            renderer.sprite = surface       # Bare, because a Sprite would give the floor an alpha channel to blend
            self.CreateEntity(name, [0, HUD_H / 2], [renderer])

    def BuildHouse(self):
        grid = self.grid
        for kind, tile, ingredient in grid.stations:
            prefabs.CreateStation(self, kind, tile, ingredient)
        for y in range(ROWS):
            for x in range(COLS):
                char = grid.Char((x, y))
                if char in prefabs.FURNITURE and char != "C":
                    prefabs.CreateFurniture(self, char, (x, y), grid.Char((x - 1, y)) == char,
                                            grid.Char((x + 1, y)) == char)
        for tile, isOpen in grid.doors.items():
            isVertical = (tile[0], tile[1] - 1) in grid.walls
            prefabs.CreateDoor(self, tile, isOpen, isVertical)

        awake = ENDLESS_DOGS[0][1] if self.isEndless else 99
        for number, (breed, sleeper, route) in enumerate(self.level.dogs):
            route = [grid.Shift(tile) for tile in route]
            if number < awake:
                self.SpawnDog(breed, sleeper, route)
            else:
                self.waitingDogs.append((number, breed, sleeper, route))

        self.cat = assets.Instantiate("cat", self, position=TileCentre(*grid.start)).GetComponent(CatComponent)

    def SpawnDog(self, breed, sleeper, route):
        return prefabs.CreateDog(self, breed, sleeper, route)

    def SpawnItem(self, item, start, end, duration):
        return prefabs.CreateItem(self, item, start, end, duration)

    # ---- Things that happen ----

    def MakeNoise(self, tile, reach, ignore=None, at=None):
        """A noise that travels up to reach tiles through the house. Dogs go to at, or to where it came from."""
        self.fx.Ring(TileCentre(*tile), reach * TILE * 0.8, MIST)
        distance, _ = self.grid.Flood(tile, reach)
        dogs = self.GetSystemByClass(DogSystem)
        for dog in self.components[DogComponent]:
            if dog is not ignore and TileAt(dog.parentEntity.position) in distance:
                dogs.Hear(self, dog, at or tile)

    def EnterBox(self, box):
        cat = self.cat
        cat.box = box
        cat.exit = cat.parentEntity.position[:]
        cat.parentEntity.position[:] = TileCentre(*box.tile)
        box.wobble = 1.0
        sound.Play("box", 0.7)

    def LeaveBox(self):
        cat = self.cat
        cat.box.wobble = 1.0
        cat.box = None
        cat.parentEntity.position[:] = cat.exit
        sound.Play("box", 0.5)

    def CatchCat(self, dog):
        """A dog got the cat. It drops what it's carrying, loses a life, and is thrown out."""
        cat = self.cat
        if cat.goneTimer > 0 or cat.safeTimer > 0 or self.night.isOver:
            return
        position = cat.parentEntity.position[:]
        if cat.box:
            self.LeaveBox()
            position = cat.parentEntity.position[:]
        self.fx.Burst(position, 30, CREAM, 90)
        self.fx.Burst(position, 14, RED, 70)
        for _ in range(8):
            self.fx.Puff(position, MIST)
        self.fx.Say(position, "MROWW!", RED)
        self.fx.Shake(7)
        self.HitStop(0.16)
        sound.Play("caught", 1.0)
        sound.Duck(1.0)
        if cat.item:
            self.SpawnItem(cat.item, position, position[:], 0.3)
            cat.item = None
        cat.goneTimer = 1.3
        cat.speed = 0
        cat.chop = 0
        self.night.LoseLife()
        dogs = self.GetSystemByClass(DogSystem)
        for other in self.components[DogComponent]:
            if other.state in ("chase", "search", "investigate"):
                dogs.Resume(self, other)
                other.awareness = 0
        if self.night.lives <= 0:
            self.night.Lose("caught")

    def RespawnCat(self):
        if self.night.isOver:
            return
        cat = self.cat
        cat.parentEntity.position[:] = TileCentre(*self.grid.start)
        cat.goneTimer = 0
        cat.safeTimer = 2.5
        cat.facing = [0, 1]
        self.fx.Burst(cat.parentEntity.position, 12, AMBER, 50)
        sound.Play("meow", 0.6)

    def Announce(self, words):
        self.announcement = [words, 0.0]

    # ---- Flow ----

    def StartNight(self):
        self.menus.CloseAll()
        self.isIntro = False
        sound.Play("start", 0.7)

    def RecordWin(self, paws, time, score):
        return save.RecordNight(self.index, paws, time, score, len(NIGHTS))

    def Restart(self):
        NightScene.skipIntro = True
        self.GoTo(NightScene)

    def NextNight(self):
        NightScene.nightIndex = self.index + 1
        self.GoTo(NightScene)

    def ToMenu(self):
        from game.hushpuppies.scenes.titlescene import TitleScene
        self.GoTo(TitleScene)

    def Pause(self):
        if self.isPaused or self.isIntro or self.night.isOver or self.IsBusy():
            return
        self.isPaused = True
        sound.Loop("sizzle", 0)
        sound.Play("ui_ok", 0.5)
        self.menus.Open(Menu([Button("Resume", self.Resume), Button("Restart night", self.Restart)] + VolumeSliders() +
                             [Button("How to play", lambda: self.menus.Open(HelpMenu(self.menus))),
                              Button("Quit to menu", self.ToMenu)],
                             title="PAUSED", onBack=self.Resume, dim=140))

    def Resume(self):
        self.menus.CloseAll()
        self.isPaused = False

    def NightOver(self):
        """Called by NightSystem once the result is known."""
        result = self.night.result
        items = []
        if result["win"] and self.index + 1 < len(NIGHTS):
            items.append(Button("Next night", self.NextNight))
        items.append(Button("Play again" if result["win"] or self.isEndless else "Try again", self.Restart))
        items.append(Button("Menu", self.ToMenu))
        self.resultDelay = 1.3
        self.resultMenu = Menu(items, centre=(0, 78), width=110, panel=False, dim=165, onBack=self.ToMenu,
                               draw=lambda canvas, menu: DrawResult(canvas, menu, self))

    def Update(self):
        hadFocus, self.hasFocus = self.hasFocus, pygame.key.get_focused()
        if self.menus.current is None and (controls.Pressed(controls.PAUSE) or (hadFocus and not self.hasFocus)):
            self.Pause()
        super().Update()
        if self.announcement and not self.isPaused:
            self.announcement[1] += self.realDelta
            if self.announcement[1] > 2.6:
                self.announcement = None
        if self.night.isOver and self.resultMenu:
            self.resultDelay -= self.realDelta
            if self.resultDelay <= 0:
                self.menus.Open(self.resultMenu)
                self.resultMenu = None

    def UpdateMusic(self):
        if self.night.isOver:
            sound.SetMusic(bass=0.5 if self.night.result["win"] else 0.25)
        elif self.isIntro:
            sound.SetMusic(bass=0.7)
        else:
            dogs = self.components[DogComponent]
            isChase = any(dog.state == "chase" for dog in dogs)
            isTense = any(dog.state in ("track", "investigate", "search") for dog in dogs) or self.night.clock < 30
            isCooking = any(s.contents and not s.isBurnt for s in self.components[StationComponent])
            level = 0.45 if self.isPaused else 1.0
            sound.SetMusic(bass=0.85 * level, sizzle=(0.75 if isCooking else 0.0) * level,
                           melody=(0.6 if isCooking or isTense else 0.25) * level,
                           danger=(1.0 if isChase else 0.45 if isTense else 0.0) * level)
