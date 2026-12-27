import math
import random

import pygame

from engine.components.rendering.particlecomponent import ParticleEmitterComponent
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.datatypes.sprites import Sprite
from engine.ecs import EntitySystem
from engine.input import Input
from game.components.actor import ActorComponent, FurnitureComponent, SonComponent, TenantComponent
from game.components.canvas import CanvasRenderer
from game.components.menucomponent import MenuComponent, MenuItem
from game.core import art, pixelfont, roomart
from game.core.levels import FLOORS, ROOMS
from game.core.session import FULL_FLASK, ROOM_PAY, ROOMS_PER_FLOOR, SONS, STAMP_PAY, STAMPS, session
from game.core.sim import BUMP, CAUGHT, CLOCK, DOWN, LEFT, RIGHT, UP, WAIT, WARDROBE, WON, Canonical, Level
from game.systems.curtain import CurtainSystem
from game.systems.jukebox import Danger, Play
from game.systems.lampsystem import LampSystem
from game.systems.menusystem import AnyKey, MenuSystem, SettingsItems
from game.systems.motionsystem import MotionSystem
from game.systems.stage import StageSystem

TILE = 24
DOCKET = 126
KEYS = {UP: (pygame.K_w, pygame.K_UP), DOWN: (pygame.K_s, pygame.K_DOWN), LEFT: (pygame.K_a, pygame.K_LEFT), RIGHT: (pygame.K_d, pygame.K_RIGHT)}
FACING = {UP: "up", DOWN: "down", LEFT: "left", RIGHT: "right"}
VECTOR = {UP: (0, -1), DOWN: (0, 1), LEFT: (-1, 0), RIGHT: (1, 0)}
LABELS = {"armchair": "Armchair", "crate": "Tea chest", "drawers": "Drawers", "trunk": "Trunk", "gramophone": "Gramophone"}
HOLD_DELAY = 0.24       # Before a held key starts repeating, so that a tap is always one step
HOLD_FACE = 0.45        # Time to see what happened before the face
OFFERS_SKIP = 3         # Tries before the skip is pointed out


class RoomSystem(EntitySystem):
    """One room: reads the keys, applies the rules from game.core.sim, and shows what happened."""
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.number = session.run.room
        self.room = ROOMS[self.number]
        self.theme = FLOORS[self.number // ROOMS_PER_FLOOR]["theme"]
        self.level = Level(self.room["map"], self.room.get("chime", 9))
        self.origin = (DOCKET + (480 - DOCKET - self.level.width * TILE) // 2, 12 + (252 - self.level.height * TILE) // 2)
        self.route = {}
        state = self.level.start
        for index, action in enumerate(self.room["solution"]):
            self.route[Canonical(state)] = index
            state, _ = self.level.Step(state, action)

        self.scene = None
        self.phase = "play"         # play, caught, lost, leave, cleared
        self.clock = 0.0            # Seconds in this phase
        self.paused = False
        self.state = self.level.start
        self.history = []           # (state, whether it was followed by a shove)
        self.steps = 0
        self.tries = 1
        self.losses = 0
        self.askedDad = False
        self.drankTea = False
        self.hint = []
        self.queue = []
        self.held = None
        self.heldTime = 0.0
        self.ripples = []           # [cell, age, colour]
        self.words = []             # [text, x, y, age, colour]
        self.heart = 0.0
        self.caption = ""
        self.captionTime = 0.0
        self.seenNotes = set()
        self.background = None
        self.lights = []
        self.actors = []
        self.tenants = []
        self.son = None
        self.dust = None
        self.stampsShown = 0
        self.earned = []
        self.lostName = ""
        self.lostHow = ""
        self.doorWasOpen = False
        self.justResumed = False

    # ------------------------------------------------------------ setting up
    def OnEnable(self, currentScene):
        self.scene = currentScene
        self.background, self.lights = roomart.Build(self.level, self.theme, self.number)
        currentScene.CreateEntity("Room", [0, 0], [CanvasRenderer(self.DrawRoom, 0)])
        currentScene.CreateEntity("Signs", [0, 0], [CanvasRenderer(self.DrawSigns, 600)])
        currentScene.CreateEntity("Docket", [0, 0], [CanvasRenderer(self.DrawDocket, 800)])
        currentScene.CreateEntity("Overlay", [0, 0], [CanvasRenderer(self.DrawOverlay, 1200)])

        names = self.room["things"]
        used = 0
        for index, (kind, cell, _) in enumerate(self.level.start[1]):
            if kind == CLOCK:
                name, label = "clock", "Clock"
            elif kind == WARDROBE:
                name, label = "wardrobe", "The tenant"
            else:
                name = names[used % len(names)]
                label = LABELS[name]
                used += 1
            self.actors.append(currentScene.CreateEntity(label, [0, 0], [SpriteRenderer(None), ActorComponent(cell, 36), FurnitureComponent(index, kind, name, label)]))
        for index, (cell, _) in enumerate(self.level.start[2]):
            self.tenants.append(currentScene.CreateEntity("Tenant", [0, 0], [SpriteRenderer(None), ActorComponent(cell, 48), TenantComponent(index)]))
        self.son = currentScene.CreateEntity("Son", [0, 0], [SpriteRenderer(None), ActorComponent(self.level.start[0], 32, 2), SonComponent()])

        emitter = ParticleEmitterComponent()
        speck = pygame.Surface((2, 2))
        speck.fill((214, 188, 150))
        emitter.sprite = Sprite(speck)
        emitter.doSpawning = False
        emitter.lifeTimeRange = [0.2, 0.55]
        emitter.gravity = [0, 30]
        emitter.spawnBounds = pygame.Rect(-8, -2, 8, 2)
        emitter.drawOrder = 480
        def Scatter(particle):
            particle.velocity = [random.uniform(-34, 34), random.uniform(-26, -4)]
        emitter.particleInitializeFunction = Scatter
        self.dust = currentScene.CreateEntity("Dust", [0, 0], [emitter])

        currentScene.GetSystemByClass(MotionSystem).son = session.run.sons[0]
        self.Place(snap=True)
        self.Note("start")

    def Pixel(self, cell):
        """Centre of a cell in stage pixels"""
        x, y = self.level.Position(cell)
        return self.origin[0] + x * TILE + TILE // 2, self.origin[1] + y * TILE + TILE // 2

    def Stand(self, actor):
        x, y = self.Pixel(actor.cell)
        return [x - 240, y + TILE // 2 - actor.height / 2 - 1 - actor.lift - 160]

    def Slide(self, entity, cell, snap=False, time=0.12):
        actor = entity.GetComponent(ActorComponent)
        if actor.cell == cell and actor.target is not None and not snap:
            return
        actor.cell = cell
        target = self.Stand(actor)
        actor.origin = target if snap or actor.target is None else entity.position[:]
        actor.target = target
        actor.progress = 1.0 if snap else 0.0
        actor.nudge = (0, 0)
        actor.time = time
        entity.position = actor.origin[:]

    # Moves everything to where the state says it is
    def Place(self, snap=False, time=0.12):
        player, items, tenants = self.state
        self.Slide(self.son, player, snap, time)
        for entity, (kind, cell, data) in zip(self.actors, items):
            self.Slide(entity, cell, snap, time)
            entity.GetComponent(FurnitureComponent).full = kind == WARDROBE and data == 1
        for entity, (cell, target) in zip(self.tenants, tenants):
            component = entity.GetComponent(TenantComponent)
            component.hunting = target != -1
            entity.GetComponent(SpriteRenderer).enabled = cell != -1
            if cell == -1:
                continue
            old = entity.GetComponent(ActorComponent).cell
            if cell != old and not snap:
                dx, dy = (a - b for a, b in zip(self.level.Position(cell), self.level.Position(old)))
                component.facing = "side" if dx else "back" if dy < 0 else "front"
                component.flip = dx < 0
            self.Slide(entity, cell, snap, time + 0.03)

    def Reset(self):
        self.state = self.level.start
        self.history = []
        self.steps = 0
        self.hint = []
        self.queue = []
        self.ripples = []
        self.drankTea = False
        self.tries += 1
        self.phase = "play"
        self.clock = 0
        self.doorWasOpen = False
        self.scene.GetSystemByClass(MotionSystem).son = session.run.sons[0]
        self.son.GetComponent(SonComponent).facing = "down"
        self.son.GetComponent(SpriteRenderer).enabled = True
        for entity in self.tenants:
            tenant = entity.GetComponent(TenantComponent)
            tenant.groping = 0
            tenant.facing = "front"
        self.Place(snap=True)

    # ------------------------------------------------------------ playing
    @property
    def name(self):
        return SONS[session.run.sons[0]]

    @property
    def open(self):
        return self.level.MarksDone(self.state[1])

    @property
    def endlessTea(self):
        return session.settings["gentle"]

    def Say(self, text):
        self.caption = text
        self.captionTime = 0

    def Note(self, key):
        """The first time something happens in a room, Dad may have a word to say about it"""
        if key in self.room["notes"] and key not in self.seenNotes:
            self.seenNotes.add(key)
            self.Say(self.room["notes"][key])

    def Act(self, action):
        events = []
        following, status = self.level.Step(self.state, action, events)
        son = self.son.GetComponent(SonComponent)
        actor = self.son.GetComponent(ActorComponent)
        if action != WAIT:
            son.facing = FACING[action]
        if status == BUMP:
            self.Bump(action, actor)
            return
        self.history.append((self.state, any(e[0] == "push" for e in events)))
        self.steps += 1
        son.stride += 1
        if self.hint and self.hint[0][1] == action:
            self.hint.pop(0)
        else:
            self.hint = []
        self.state = following
        if status == WON:
            self.Leave()
            return
        shoved = False
        for event in events:
            shoved |= event[0] == "push"
            self.Show(event)
        if action != WAIT and not shoved:
            Play("step", 0.8, 3)
        self.Place()
        if any(kind == CLOCK for kind, _, _ in self.state[1]):
            Play("tick", 0.6)
        if self.open and not self.doorWasOpen:
            Play("unlock")
            self.Note("done")
        self.doorWasOpen = self.open
        if status == CAUGHT:
            index = events[-1][1]
            self.lostHow = "It walked right into him." if following[2][index][0] == following[0] else "It reached out from beside the noise, and there he was."
            self.Caught()

    def Bump(self, action, actor):
        if actor.progress < 1:
            return
        actor.origin = actor.target
        actor.progress = 0
        actor.nudge = VECTOR[action]
        Play("bump")
        target = self.state[0] + self.level.offsets[action]
        if target == self.level.door:
            self.Say("The door is bolted until every chalk mark has something on it.")
        elif any(cell == target for cell, _ in self.state[2]):
            self.Say(f"{self.name} would rather not.")

    def Word(self, text, cell, colour):
        self.words = [w for w in self.words if w[3] < 0.02]     # Only what happened this turn, one above the other
        x, y = self.Pixel(cell)
        self.words.append([text, x, y - 26 - 11 * len(self.words), 0.0, colour])

    def Show(self, event):
        stage = self.scene.GetSystemByClass(StageSystem)
        kind = event[0]
        if kind == "push":
            _, index, cell, loud = event
            self.son.GetComponent(SonComponent).shoving = 0.2
            x, y = self.Pixel(cell)
            self.dust.position = [x - 240, y - 160 + 9]
            for _ in range(9 if loud else 3):
                self.dust.GetComponent(ParticleEmitterComponent).NewParticle()
            if loud:
                Play("shove", 0.9, 3)
                stage.Shake(1.6)
                self.ripples.append([cell, 0.0, art.LAMP])
                self.Word(random.choice(("SCRRK", "GRRNK", "SKREEK", "KRRRT")), cell, art.LAMP)
                self.Note("shove")
            else:
                Play("shoverug")
                self.Word("hush", cell, art.MAUVE)
                self.Note("rug")
            if self.level.marks.get(cell) == ("red" if self.state[1][index][0] == WARDROBE else "mark") and (self.state[1][index][0] != WARDROBE or self.state[1][index][2]):
                Play("mark")
                self.ripples.append([cell, 0.0, art.BONE])
        elif kind == "creak":
            Play("creak")
            self.ripples.append([event[1], 0.0, art.LAMP])
            self.Word("CREEEAK", event[1], art.LAMP)
            self.Note("creak")
        elif kind == "chime":
            Play("chime")
            stage.Shake(2)
            self.ripples.append([event[2], 0.0, art.LAMP])
            self.Word("BONG", event[2], art.LAMP)
            self.Note("chime")
        elif kind == "hear":
            Play("hear")
            self.Word("?", self.state[2][event[1]][0] if self.state[2][event[1]][0] != -1 else self.state[0], art.PALE)
            self.Note("hear")
        elif kind == "grope":
            Play("grope")
            self.tenants[event[1]].GetComponent(TenantComponent).groping = 0.7
            self.ripples.append([event[2], 0.0, art.ROSE])
            self.Note("grope")
        elif kind == "shut":
            Play("shut")
            stage.Shake(6)
            self.actors[event[1]].GetComponent(ActorComponent).rattle = 0.9
            self.Word("SLAM", event[3], art.ROSE)
            self.Note("shut")

    def Tea(self):
        if not self.history:
            self.Say("Nothing to take back yet.")
            return
        run = session.run
        if run.tea <= 0 and not self.endlessTea:
            self.Say("The flask is empty. R starts the room again, and that costs nothing.")
            Play("bump")
            return
        if not self.endlessTea:
            run.tea -= 1
        while self.history:
            self.state, shoved = self.history.pop()
            self.steps -= 1
            if shoved:
                break
        self.drankTea = True
        self.hint = []
        self.queue = []
        self.doorWasOpen = self.open
        Play("sip")
        self.Say("A sip of tea, and that last shove never happened.")
        self.Place(time=0.25)
        session.SaveRun()

    def AskDad(self):
        index = self.route.get(Canonical(self.state))
        if index is None:
            self.Say("\"That's not how I'd have started. Press R and I'll talk you through it.\"")
            Play("bump")
            return
        self.askedDad = True
        self.hint = []
        state = self.state
        for action in self.room["solution"][index:]:
            events = []
            self.hint.append((state[0], action))
            state, _ = self.level.Step(state, action, events)
            if any(event[0] == "push" for event in events):
                break
        Play("uipick")
        self.Say("\"Do it like this, son.\" Follow the arrows to the next shove.")

    def Caught(self):
        self.phase = "caught"
        self.clock = 0
        self.losses += 1
        self.scene.GetSystemByClass(StageSystem).Shake(6)
        run = session.run
        self.lostName = self.name
        if not session.settings["gentle"]:
            run.lost.append(run.sons.pop(0))
            session.SaveRun()
        Play("grope")
        Play("caught", 1.0 if session.settings["frights"] else 0.35)

    def Leave(self):
        self.phase = "leave"
        self.clock = 0
        self.steps = max(1, self.steps)
        Play("step", 0.8, 3)
        self.Slide(self.son, self.level.door, time=0.3)
        run = session.run
        self.earned = [self.steps <= self.Prompt(), not self.askedDad and not self.drankTea, self.losses == 0]
        run.stamps[str(self.number)] = self.earned
        run.pay += ROOM_PAY + STAMP_PAY * sum(self.earned)
        session.RecordStamps(self.number, self.earned)
        self.Finish()

    def Prompt(self):
        return math.ceil(len(self.room["solution"]) * 1.25)

    # Marks the room as behind us in the save, whichever way it was left
    def Finish(self):
        run = session.run
        run.room = self.number + 1
        session.reached = max(session.reached, min(run.room, len(ROOMS) - 1))
        session.SaveRun()

    def Next(self):
        run = session.run
        if run.overtime:
            session.menuPage = "jobs"
            self.GoTo("menu")
        elif run.room >= len(ROOMS):
            session.story = "ending"
            self.GoTo("story")
        elif run.room % ROOMS_PER_FLOOR == 0:
            session.story = f"break{run.room // ROOMS_PER_FLOOR}"
            self.GoTo("story")
        else:
            self.GoTo("room")

    def GoTo(self, where):
        from game.scenes import Scenes
        self.scene.GetSystemByClass(CurtainSystem).Close(lambda: self.game.LoadScene(Scenes()[where]), self.Pixel(self.state[0]) if self.phase != "lost" else None)

    # ------------------------------------------------------------ pausing
    def Pause(self):
        self.paused = True
        Danger(0)
        self.OpenPause()

    def Resume(self):
        self.paused = False
        self.justResumed = True     # The key that closed the menu is not also a move
        self.scene.GetSystemByClass(MenuSystem).Close(self.scene)

    def OpenPause(self):
        menus = self.scene.GetSystemByClass(MenuSystem)
        def Restart():
            self.Resume()
            Play("knock")
            self.Reset()
        def Skip():
            self.Resume()
            self.phase = "leave"
            self.clock = -99    # No results to show
            session.run.stamps[str(self.number)] = [False] * 3
            self.Finish()
            self.Next()
        def Quit():
            self.Resume()
            self.phase = "leave"
            self.clock = -99
            session.menuPage = "main"
            session.SaveRun()
            self.GoTo("menu")
        def Settings():
            menus.Open(self.scene, MenuComponent(SettingsItems(menus, self.OpenPause), 303, 84, 176, "SETTINGS", self.OpenPause))
        menus.Open(self.scene, MenuComponent([
            MenuItem("Resume", self.Resume),
            MenuItem("Start room again", Restart),
            MenuItem("Settings", Settings),
            MenuItem("Skip this room", Skip, note="Leave it for the day shift. No pay"),
            MenuItem("Main menu", Quit, note="Your night is saved"),
        ], 303, 104, 176, "TEA BREAK", self.Resume))

    # ------------------------------------------------------------ every frame
    def Update(self, currentScene):
        step = self.game.deltaTime
        curtain = currentScene.GetSystemByClass(CurtainSystem)
        self.PlaceLights(currentScene)
        if self.paused:
            return
        if self.justResumed:
            self.justResumed = False
            return
        self.clock += step
        self.captionTime += step
        for ripple in self.ripples:
            ripple[1] += step
        self.ripples = [r for r in self.ripples if r[1] < 0.8][-3:]
        for word in self.words:
            word[3] += step
        self.words = [w for w in self.words if w[3] < 0.9]
        if curtain.closing:
            Danger(0)
            return

        if self.phase == "play":
            self.Heartbeat(step)
            if AnyKey(pygame.K_ESCAPE, pygame.K_p):
                Play("uipick")
                self.Pause()
                return
            self.ReadKeys(step)
        elif self.phase == "caught":
            Danger(0)
            if self.clock > (1.7 if session.settings["frights"] else 0.7):
                self.phase = "lost"
                self.clock = 0
        elif self.phase == "lost":
            if self.clock > 0.5 and self.Confirmed():
                self.AfterLoss()
        elif self.phase == "leave":
            Danger(0)
            if self.clock > 0.55:
                self.phase = "cleared"
                self.clock = 0
        elif self.phase == "cleared":
            shown = min(3, int((self.clock - 0.35) / 0.32) + 1) if self.clock > 0.35 else 0
            if shown > self.stampsShown:
                if self.earned[shown - 1]:
                    Play("stamp")
                    currentScene.GetSystemByClass(StageSystem).Shake(2)
                else:
                    Play("uimove")
                self.stampsShown = shown
            if shown == 3 and self.Confirmed():
                Play("uipick")
                self.Next()

    def Confirmed(self):
        return AnyKey(pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER) or self.scene.GetSystemByClass(MenuSystem).clicked

    def AfterLoss(self):
        run = session.run
        if run.sons:
            Play("knock")
            self.Reset()
        elif run.overtime:
            session.menuPage = "jobs"
            self.GoTo("menu")
        else:
            run.BackToCheckpoint()
            session.SaveRun()
            session.story = "gameover"
            self.GoTo("story")

    def ReadKeys(self, step):
        if AnyKey(pygame.K_z):
            self.Tea()
            return
        if AnyKey(pygame.K_r):
            Play("knock")
            self.Reset()
            return
        if AnyKey(pygame.K_h):
            self.AskDad()
            return
        if AnyKey(pygame.K_SPACE):
            self.queue.append(WAIT)
        for action, keys in KEYS.items():
            if AnyKey(*keys):
                self.queue.append(action)
                self.held = action
                self.heldTime = 0
        self.queue = self.queue[-2:]
        if self.held and any(Input.KeyPressed(key) for key in KEYS[self.held]):
            self.heldTime += step
        else:
            self.held = next((a for a, keys in KEYS.items() if any(Input.KeyPressed(k) for k in keys)), None)
            self.heldTime = 0
        if self.son.GetComponent(ActorComponent).progress < 1:
            return
        if self.queue:
            self.Act(self.queue.pop(0))
        elif self.held and self.heldTime > HOLD_DELAY and self.level.Step(self.state, self.held)[1] != BUMP:
            self.Act(self.held)

    def Heartbeat(self, step):
        nearest = None
        px, py = self.level.Position(self.state[0])
        for cell, target in self.state[2]:
            if cell != -1 and target != -1:
                x, y = self.level.Position(cell)
                distance = abs(x - px) + abs(y - py)
                nearest = distance if nearest is None else min(nearest, distance)
        if nearest is None:
            Danger(0)
            self.heart = 0.2
            return
        Danger(max(0.45, min(1.0, 1.15 - nearest * 0.09)))
        self.heart -= step
        if self.heart <= 0:
            self.heart = max(0.42, min(1.1, 0.28 + nearest * 0.13))
            Play("heart", max(0.35, 1 - nearest * 0.09))

    # ------------------------------------------------------------ drawing
    def PlaceLights(self, currentScene):
        lights = [(name, self.origin[0] + x, self.origin[1] + y) for name, x, y in self.lights]
        if self.son.GetComponent(SpriteRenderer).enabled:
            lights.append(("warm", 240 + round(self.son.position[0]), 160 + round(self.son.position[1])))
        for entity, (cell, _) in zip(self.tenants, self.state[2]):
            if cell != -1:
                lights.append(("cold", 240 + round(entity.position[0]), 164 + round(entity.position[1])))
        for kind, cell, data in self.state[1]:
            if kind == WARDROBE and data:
                lights.append(("red", *self.Pixel(cell)))
        if self.open:
            x, y = self.Pixel(self.level.door)
            lights.append(("small", x, y))
            lights.append(("small", x, y - 16))
        currentScene.GetSystemByClass(LampSystem).lights = lights

    def DrawRoom(self, target, stage):
        shift = stage.cameraPosition
        ox, oy = self.origin[0] - shift[0], self.origin[1] - shift[1]
        target.blit(self.background, (ox, oy))
        furniture = {cell for kind, cell, _ in self.state[1] if kind != WARDROBE}
        full = {cell for kind, cell, data in self.state[1] if kind == WARDROBE and data}
        for cell, mark in self.level.marks.items():
            done = cell in (full if mark == "red" else furniture)
            x, y = self.level.Position(cell)
            target.blit(art.Get(("markred" if mark == "red" else "mark") + ("_done" if done else "")), (ox + x * TILE, oy + y * TILE))
        x, y = self.level.Position(self.level.door)
        target.blit(art.Get("door_open" if self.open else "door_shut"), (ox + x * TILE, oy + y * TILE))

    def DrawSigns(self, target, stage):
        now = pygame.time.get_ticks() / 1000
        if self.phase in ("play", "caught"):
            for index, (cell, goal) in enumerate(self.state[2]):
                if cell != -1:
                    self.DrawIntention(target, cell, goal, now)
        for cell, age, colour in self.ripples:
            x, y = self.Pixel(cell)
            for late in (0, 0.14):
                t = (age - late) / 0.62
                if 0 < t < 1:
                    radius = int(8 + 70 * (1 - (1 - t) ** 2))
                    ring = pygame.Rect(0, 0, radius * 2, int(radius * 1.5))
                    ring.center = (x, y + 4)
                    pygame.draw.ellipse(target, tuple(int(c * (1 - t) + b * t) for c, b in zip(colour, art.DUSK)), ring, 1 + (t < 0.4))
        for step, (cell, action) in enumerate(self.hint):
            x, y = self.Pixel(cell)
            if action == WAIT:
                pixelfont.Draw(target, "wait", x, y + 2 - step % 3 * 9, art.LAMP, 1, "center", art.INK)
                continue
            dx, dy = VECTOR[action]
            pulse = round(math.sin(now * 6 - step * 0.8) * 1.5)
            cx, cy = x + dx * (12 + pulse), y + dy * (12 + pulse) + 4
            points = [(cx + dx * 5, cy + dy * 5), (cx - dx * 3 + dy * 5, cy - dy * 3 + dx * 5), (cx - dx * 3 - dy * 5, cy - dy * 3 - dx * 5)]
            pygame.draw.polygon(target, art.INK, [(px + 1, py + 1) for px, py in points])
            pygame.draw.polygon(target, art.LAMP, points)
        for kind, cell, data in self.state[1]:
            if kind == CLOCK:
                x, y = self.Pixel(cell)
                urgent = data <= 2
                pygame.draw.rect(target, art.INK, (x - 7, y - 33, 14, 11))
                pygame.draw.rect(target, art.ROSE if urgent and int(now * 6) % 2 else art.BONE, (x - 7, y - 33, 14, 11), 1)
                pixelfont.Draw(target, str(data), x, y - 32, art.ROSE if urgent else art.BONE, 1, "center")
        for text, x, y, age, colour in self.words:
            lift = 12 * (1 - (1 - min(1, age / 0.5)) ** 3)
            half = pixelfont.Width(text) // 2
            pixelfont.Draw(target, text, max(DOCKET + half + 4, min(476 - half, x)), max(2, y - lift), colour, 1, "center", art.INK)

    def DrawIntention(self, target, cell, goal, now):
        """Footprints to where a tenant is going, and hands where it will reach out"""
        if goal == -1:
            return
        path = self.level.TenantPath(cell, goal, self.state[1])
        cupboards = {c for kind, c, data in self.state[1] if kind == WARDROBE and not data}
        previous = cell
        for step, place in enumerate(path):
            if place == previous:
                break
            x, y = self.Pixel(place)
            px, py = self.Pixel(previous)
            horizontal = py == y
            colour = art.PALE if (int(now * 5) - step) % 4 else art.ROSE
            for side in (-1, 1):
                fx, fy = (x + side * 3, y + 4 + side * 3) if horizontal else (x + side * 3, y + 4 + side * 2)
                pygame.draw.rect(target, art.INK, (fx - 1, fy, 4, 4))
                pygame.draw.rect(target, colour, (fx - 1, fy - 1, 3, 3))
            previous = place
            if place in cupboards:
                return
        end = path[-1] if path else cell
        pulse = int(now * 4) % 2
        for place in self.level.neighbours[end]:
            x, y = self.Pixel(place)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    cx, cy = x + sx * (10 - pulse), y + sy * (10 - pulse)
                    pygame.draw.line(target, art.ROSE, (cx, cy), (cx - sx * 4, cy))
                    pygame.draw.line(target, art.ROSE, (cx, cy), (cx, cy - sy * 4))

    def DrawDocket(self, target, stage):
        run = session.run
        ink, faint = art.UMBER, (150, 108, 80)
        target.blit(art.Get("docket"), (0, 0))
        pixelfont.Draw(target, "GRUBB & SONS", 62, 11, (128, 34, 48), 1, "center")
        pixelfont.Draw(target, "Night Removals", 62, 22, ink, 1, "center")
        pygame.draw.line(target, faint, (10, 34), (114, 34))
        pixelfont.Draw(target, f"ROOM {self.number + 1} OF {len(ROOMS)}", 10, 40, faint)
        y = pixelfont.DrawWrapped(target, self.room["name"], 10, 51, 106, ink)
        y += 5
        pixelfont.Draw(target, "TO REMOVE", 10, y, faint)
        y += 12
        for entity, (kind, cell, data) in zip(self.actors, self.state[1]):
            mark = self.level.marks.get(cell)
            done = mark == "red" and data if kind == WARDROBE else mark == "mark"
            pygame.draw.rect(target, ink, (11, y, 8, 8), 1)
            if done:
                pygame.draw.lines(target, (178, 48, 60), False, [(12, y + 3), (14, y + 6), (20, y - 2)], 2)
            pixelfont.Draw(target, entity.GetComponent(FurnitureComponent).label, 24, y - 1, faint if done else ink)
            y += 12

        pygame.draw.line(target, faint, (10, 163), (114, 163))
        pixelfont.Draw(target, "STEPS", 10, 169, faint)
        pixelfont.Draw(target, f"{self.steps}", 46, 169, ink)
        pixelfont.Draw(target, f"prompt {self.Prompt()}", 114, 169, faint, 1, "right")
        pixelfont.Draw(target, "INSIDE", 10, 183, faint)
        pixelfont.Draw(target, SONS[run.sons[0]] if run.sons and self.phase not in ("caught", "lost") else "...", 114, 183, ink, 1, "right")
        crew = [*sorted(run.sons + [s for s in run.lost if (s >= 5) == run.nephews])]
        for slot, son in enumerate(crew[:5]):
            there = son in run.sons
            target.blit(art.Get(f"cap_{son}" if there else "cap_none"), (12 + slot * 21, 194))
        pygame.draw.line(target, faint, (10, 216), (114, 216))
        target.blit(art.Get("flask"), (11, 220))
        if self.endlessTea:
            pixelfont.Draw(target, "Endless tea", 32, 227, ink)
        else:
            for sip in range(FULL_FLASK):
                box = pygame.Rect(32 + sip * 13, 226, 10, 9)
                pygame.draw.rect(target, (186, 104, 58) if sip < run.tea else (206, 180, 132), box)
                pygame.draw.rect(target, ink, box, 1)
        y = 248
        for key, use in (("Z", "Tea: undo"), ("R", "Room again"), ("H", "Ask Dad"), ("SPC", "Stand still"), ("ESC", "Pause")):
            width = pixelfont.Width(key) + 6
            pygame.draw.rect(target, ink, (10, y - 1, width, 11))
            pixelfont.Draw(target, key, 13, y, (232, 212, 168))
            pixelfont.Draw(target, use, 38, y, ink)
            y += 13

        if self.caption and self.phase == "play":
            lines = pixelfont.Wrap(self.caption, 316)
            height = len(lines) * 11 + 9
            art.Panel(target, (140, 312 - height, 330, height), art.NIGHT, art.UMBER)
            pixelfont.DrawWrapped(target, self.caption, 147, 317 - height, 316, art.BONE, letters=int(self.captionTime * 70))
        if self.phase == "cleared":
            self.DrawResults(target)

    def DrawResults(self, target):
        t = min(1, self.clock / 0.25)
        y = round(74 - 40 * (1 - t) ** 2)
        art.Panel(target, (195, y, 216, 142))
        pixelfont.Draw(target, "ROOM CLEARED", 303, y + 9, art.LAMP, 2, "center", art.INK)
        details = (f"{self.steps} steps, {self.Prompt()} or fewer", "No tea, no asking Dad", "Nobody was lost")
        for index, (stamp, detail) in enumerate(zip(STAMPS, details)):
            row = y + 38 + index * 21
            got = index < self.stampsShown and self.earned[index]
            box = pygame.Rect(207, row, 64, 15)
            colour = art.ROSE if got else (76, 62, 84)
            pygame.draw.rect(target, colour, box, 2 if got else 1)
            pixelfont.Draw(target, stamp, box.centerx, row + 4, colour, 1, "center")
            pixelfont.Draw(target, detail, 279, row + 4, art.BONE if got else art.MAUVE)
        pay = ROOM_PAY + STAMP_PAY * sum(self.earned[:self.stampsShown])
        pixelfont.Draw(target, f"Pay: {pay} shillings", 303, y + 106, art.BONE, 1, "center")
        if self.stampsShown == 3 and int(self.clock * 2.5) % 3:
            pixelfont.Draw(target, "ENTER to go on", 303, y + 124, art.LAMP, 1, "center")

    def DrawOverlay(self, target, stage):
        if self.phase == "caught" and self.clock > HOLD_FACE:
            target.fill(art.INK)
            if session.settings["frights"]:
                t = min(1, (self.clock - HOLD_FACE) / 1.1)
                size = int(190 + 250 * t ** 0.5)
                face = pygame.transform.scale(art.Get("face"), (size, size))
                jitter = 5 if session.settings["shake"] else 0
                target.blit(face, (240 - size // 2 + random.randint(-jitter, jitter), 160 - size // 2 + random.randint(-jitter, jitter)))
        elif self.phase == "lost":
            target.fill(art.INK)
            lost = SONS.index(self.lostName)
            gentle = session.settings["gentle"]
            fall = min(1, self.clock / 0.4)
            cap = pygame.transform.scale_by(art.Get(f"cap_{lost}"), 3)
            pygame.draw.ellipse(target, art.NIGHT, (180, 138, 120, 22))
            target.blit(cap, (216, 90 - 60 * (1 - fall) ** 2))
            run = session.run
            if gentle:
                lines = (f"{self.lostName} got out through the window.", "He says he is fine. He is not fine.")
            elif run.sons:
                follower = SONS[run.sons[0]]
                lines = (f"{self.lostName} did not come out.", f"Dad sent in {follower}." if len(run.sons) > 1 else f"Dad sent in {follower}. There is nobody after {follower}.")
            else:
                lines = (f"{self.lostName} did not come out.", "Dad looked round, and there was nobody left to send.")
            pixelfont.Draw(target, lines[0], 240, 176, art.BONE, 2, "center")
            pixelfont.Draw(target, self.lostHow, 240, 200, art.MAUVE, 1, "center")
            if self.clock > 0.5:
                pixelfont.Draw(target, lines[1], 240, 218, art.BONE, 1, "center")
                if int(self.clock * 2.5) % 3:
                    pixelfont.Draw(target, "ENTER", 240, 246, art.LAMP, 1, "center")
                if self.tries >= OFFERS_SKIP and run.sons:
                    pixelfont.Draw(target, "Stuck? H in the room asks Dad. You can skip a room from the pause menu.", 240, 290, (92, 78, 100), 1, "center")
