import math

from engine.ecs import EntitySystem, Scene
from game.tilldeath.assets import (BONE, BONE_DARK, EARTH, GREEN, GREEN_LIGHT, MAUVE, ORANGE, SCREEN_HEIGHT, SCREEN_WIDTH, STRAW,
                         WHITE, YELLOW, Art, Scaled)
from game.tilldeath.components.fieldcomponents import CarriedComponent, PlotComponent
from game.tilldeath.entities import CreateSprite
from game.tilldeath.logic.farming import (COMPOST_RADIUS, KINDS, NAMES, RIPE, VALUES, ApplyCrops, Composts, PickRect, PlantRect, Touches)
from game.tilldeath.logic.movement import HEIGHT, TILE, Mover, Terrain
from game.tilldeath.save import save
from game.tilldeath.sound import audio

import pygame

PLAY, DYING, NIGHTFALL, WON, LOST = "play", "dying", "night", "won", "lost"
DYING_TIME = 0.42
NIGHT_TIME = 1.0
DAY_BONUS = 2
CART_REACH = 14


class FieldSystem(EntitySystem):
    """The rules of a field: seeds, days, deaths, nights, the quota, and winning or losing. Other systems read their state from here."""
    def __init__(self, level, levelIndex=None, demo=None):
        super().__init__([PlotComponent])
        self.level = level
        self.levelIndex = levelIndex
        self.demo = demo                        # DemoControls when this field is only the menu's background.
        self.terrain = Terrain(level["rows"], [Mover(*mover) for mover in level.get("movers", ())])
        self.seeds = {kind: level["seeds"].get(kind, 0) for kind in KINDS}
        self.totalSeeds = sum(self.seeds.values())
        self.quota = level["quota"]
        upgrades = not demo
        self.days = level["days"] + (save.Upgrade("calendar") if upgrades else 0)
        self.compostRadius = COMPOST_RADIUS * (1.5 if upgrades and save.Upgrade("marrow") else 1)
        self.sproutsInstantly = bool(upgrades and save.Upgrade("thumb"))
        self.glides = bool(upgrades and save.Upgrade("feather"))

        self.state = PLAY
        self.stateTime = 0.0
        self.day = 1
        self.lifeTime = 0.0                     # Seconds since this life began. Hazards follow it.
        self.totalTime = 0.0
        self.paused = False
        self.delivered = []                     # (kind, prize)
        self.deathPosition = None
        self.nightAlpha = 0.0
        self.plots = []
        self.farmer = None
        self.results = None
        self.onEnd = None                       # Called with True on a win, False on a loss.
        self._growing = []                      # (plot, stages) still to grow tonight.
        self._growDelay = 0.0
        self._night = None
        self._scene = None
        self._effects = None

    def OnEnable(self, currentScene : Scene):
        self._scene = currentScene
        self._effects = currentScene.effects
        self._effects.terrain = self.terrain
        self._effects.painters.append(self._PaintNight)
        cover = pygame.Surface((SCREEN_WIDTH + 20, SCREEN_HEIGHT + 20)).convert()
        cover.fill((24, 14, 52))
        self._night = CreateSprite(currentScene, "Night", cover, (SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2), 4)[1]
        self._night.enabled = False

    def OnNewComponent(self, component):
        self.plots.append(component)
        self.plots.sort(key=lambda plot: plot.index)

    def OnDeleteComponent(self, component):
        self.plots.remove(component)

    # ---------------------------------------------------------------------------------------- questions
    @property
    def playing(self):
        return self.state == PLAY and not self.paused

    @property
    def quotaMet(self):
        return len(self.delivered) >= self.quota

    @property
    def daysLeft(self):
        return self.days - self.day

    def AtCart(self, body):
        x, y = self.terrain.cart
        return Touches(body, (x - CART_REACH, y - 20, x + CART_REACH, y))

    def RipeNear(self, body):
        near = [plot for plot in self.plots if plot.kind and plot.stage >= RIPE
                and Touches(body, PickRect(plot.kind, plot.stage, plot.tile))]
        return min(near, key=lambda plot: abs(plot.tile[0] * TILE + 8 - body.x), default=None)

    def GrowingNear(self, body):
        near = [plot for plot in self.plots if plot.kind and plot.stage < RIPE
                and Touches(body, PickRect(plot.kind, plot.stage, plot.tile))]
        return min(near, key=lambda plot: abs(plot.tile[0] * TILE + 8 - body.x), default=None)

    def EmptyNear(self, body):
        near = [plot for plot in self.plots if not plot.kind and Touches(body, PlantRect(plot.tile))]
        return min(near, key=lambda plot: abs(plot.tile[0] * TILE + 8 - body.x), default=None)

    def WouldCompost(self, plot, body):
        return plot.kind and plot.stage < RIPE and Composts(plot.tile, (body.x, body.y), self.compostRadius)

    def SeedToPlant(self, farmer):
        """The chosen seed, or the next kind along if those have run out."""
        if farmer.selected is None or not self.seeds[farmer.selected]:
            farmer.selected = next((kind for kind in KINDS if self.seeds[kind]), None)
        return farmer.selected

    def RefreshCrops(self):
        ApplyCrops(self.terrain, {plot.index: (plot.kind, plot.stage) for plot in self.plots if plot.kind})

    # ---------------------------------------------------------------------------------------- farming
    def SwapSeed(self, farmer):
        owned = [kind for kind in KINDS if self.seeds[kind]]
        if len(owned) < 2:
            audio.Play("deny", 0.7)
            return
        current = self.SeedToPlant(farmer)
        farmer.selected = owned[(owned.index(current) + 1) % len(owned)]
        audio.Play("swap")
        self._effects.Popup(NAMES[farmer.selected], farmer.body.x, farmer.body.y - 26, BONE, 0.6)

    def Plant(self, farmer, plot):
        kind = self.SeedToPlant(farmer)
        if kind is None:
            return False
        self.seeds[kind] -= 1
        plot.kind = kind
        plot.stage = 1 if self.sproutsInstantly else 0
        plot.compost = 0
        plot.pop = 0.3
        self.RefreshCrops()
        x, y = plot.tile[0] * TILE + 8, plot.tile[1] * TILE
        self._effects.Burst(x, y - 2, [EARTH, BONE_DARK, GREEN], 14, 55, 260, 0.45, 2, up=45)
        audio.Play("plant")
        return True

    def Uproot(self, plot):
        self.seeds[plot.kind] += 1
        x, y = plot.tile[0] * TILE + 8, plot.tile[1] * TILE
        self._effects.Popup("Seed back", x, y - 18, BONE, 0.8)
        self._effects.Burst(x, y - 4, [GREEN, GREEN_LIGHT, EARTH], 12, 60, 240, 0.45, 2, up=30)
        plot.kind, plot.stage, plot.compost = None, 0, 0
        self.RefreshCrops()
        audio.Play("plant", 0.7)

    def Pick(self, farmer, plot):
        body = farmer.body
        kind, prize = plot.kind, plot.prize
        color = YELLOW if prize else {"P": ORANGE, "B": GREEN_LIGHT, "M": (255, 176, 184), "H": (216, 69, 63)}[kind]
        x, ground = plot.tile[0] * TILE + 8, plot.tile[1] * TILE
        _, top, _, _ = PickRect(kind, plot.stage, plot.tile)
        for height in range(0, ground - top, 14):
            self._effects.Burst(x, ground - height, [color, GREEN, GREEN_LIGHT], 7, 90, 220, 0.5, 2, up=20, spread=6)
        carried = CarriedComponent(kind, prize, plot, plot.compost)
        icon = Art(f"icon_{kind}{'g' if prize else ''}")
        farmer.carrying.append(CreateSprite(self._scene, "Carried Crop", icon, (body.x, body.y - 8), 9, components=(carried,))[0])
        plot.kind, plot.stage, plot.compost = None, 0, 0
        self.RefreshCrops()
        if kind == "H":
            body.Dash(body.facing)
            audio.Play("dash")
            self._effects.Shake(3)
        else:
            body.Hop()
            audio.Play("pick")
            self._effects.Shake(1.5)
        self._effects.Ring(body.x, body.y - 4, 16, color, 0.25)
        self._effects.HitStop(0.045)
        farmer.squash = -0.35

    def Deliver(self, farmer):
        """Everything being carried hops into the cart."""
        met = self.quotaMet
        for i, entity in enumerate(farmer.carrying):
            carried = entity.GetComponent(CarriedComponent)
            carried.goal = (self.terrain.cart[0] - 1, self.terrain.cart[1] - 18)
            carried.age = -0.07 * i
            self.delivered.append((carried.kind, carried.prize))
            worth = VALUES[carried.kind] * (2 if carried.prize else 1)
            self._effects.Popup(f"+{worth}", self.terrain.cart[0], self.terrain.cart[1] - 26 - i * 11, YELLOW if carried.prize else WHITE, 1.2)
        farmer.carrying = []
        audio.Play("deliver")
        self._effects.Burst(self.terrain.cart[0], self.terrain.cart[1] - 18, [STRAW, YELLOW, WHITE], 18, 80, 200, 0.6, 2, up=50)
        if len(self.delivered) >= self.totalSeeds:
            self.Win()
        elif self.quotaMet and not met:
            audio.Play("bell")
            self._effects.Popup("QUOTA MET", self.terrain.cart[0], self.terrain.cart[1] - 44, STRAW, 1.8, 2)

    # ---------------------------------------------------------------------------------------- dying and growing
    def Die(self, farmer, rested=False):
        if self.state != PLAY:
            return
        body = farmer.body
        effects = self._effects
        farmer.alive = False
        self._SetState(DYING)
        self.deathPosition = (body.x, body.y)
        x, y = body.x, body.y - HEIGHT / 2
        audio.Play("die")
        effects.Shake(3 if rested else 6)
        effects.HitStop(0.03 if rested else 0.07)
        effects.Debris(Art("bit_skull"), x, y - 5, body.vx * 0.4 + 20 * body.facing, -190)
        effects.Debris(Art(f"hat_{save.data['hat']}"), x, y - 10, -30 * body.facing, -250)
        for i in range(5):
            effects.Debris(Art("bit_bone"), x, y, body.vx * 0.3 + (i - 2) * 45, -120 - 35 * (i % 3))
        effects.Burst(x, y, [BONE, BONE_DARK, MAUVE], 22, 110, 300, 0.6, 2, up=30)
        composted = [plot for plot in self.plots if self.WouldCompost(plot, body)]
        effects.Ring(x, y, self.compostRadius, GREEN_LIGHT if composted else MAUVE, 0.4)
        if composted:
            audio.Play("compost")
            for plot in composted:
                plot.compost += 1
                plotX, plotY = plot.tile[0] * TILE + 8, plot.tile[1] * TILE - 6
                effects.Popup("Compost!", plotX, plotY - 16, GREEN_LIGHT, 0.9)
                for i in range(12):
                    t = 0.25 + i * 0.02
                    effects.Spark(x, y, (plotX - x) / t, (plotY - y) / t, GREEN_LIGHT if i % 2 else BONE, t, 2)
        self._growing = [(plot, 2 if plot in composted else 1) for plot in self.plots if plot.kind]
        for i, entity in enumerate(farmer.carrying):
            carried = entity.GetComponent(CarriedComponent)
            plot = carried.plot
            carried.goal = (plot.tile[0] * TILE + 8, plot.tile[1] * TILE - 8)
            carried.age = -0.05 * i
            if plot.kind:                       # Something else was planted there since, so only the seed survives.
                self.seeds[carried.kind] += 1
            else:                               # Back in its plot, still ripe: a failed delivery costs a day, not a harvest.
                plot.kind, plot.stage, plot.compost, plot.pop = carried.kind, RIPE, carried.compost, 0.4
        if farmer.carrying:
            effects.Popup("Back to the soil", x, y - 26, WHITE, 1.3)
        farmer.carrying = []
        if not self.demo:
            save.data["deaths"] += 1

    def _GrowTonight(self, plot, stages):
        old = plot.stage
        plot.stage = min(RIPE, plot.stage + stages)
        plot.grownTonight = plot.stage - old
        x, y = plot.tile[0] * TILE + 8, plot.tile[1] * TILE
        if plot.stage == old:
            return
        plot.pop = 0.4
        audio.Play(f"grow{plot.stage}")
        self._effects.Burst(x, y - 4, [GREEN, GREEN_LIGHT, YELLOW], 8 + 6 * plot.stage, 70, 120, 0.6, 2, up=40, spread=6)
        if plot.stage == RIPE:
            audio.Play("ripe")
            self._effects.Ring(x, y - 14, 26, YELLOW, 0.4)
            self._effects.Popup("Golden!" if plot.prize else "Ripe!", x, y - 40, YELLOW if plot.prize else WHITE, 0.9)

    def _Dawn(self):
        farmer = self.farmer
        farmer.alive = True
        body = type(farmer.body)(*self.terrain.grave)
        body.grounded = True
        farmer.body = body
        farmer.trail = []
        farmer.riseTime = 0.28
        self.lifeTime = 0.0
        self.RefreshCrops()
        self._SetState(PLAY)
        audio.Play("dawn")
        self._effects.Burst(body.x, body.y - 2, [EARTH, BONE_DARK], 14, 60, 260, 0.45, 2, up=50)
        if self.demo:
            self.demo.NewLife(self.day)

    # ---------------------------------------------------------------------------------------- endings
    def _SetState(self, state):
        self.state = state
        self.stateTime = 0.0

    def Win(self):
        self._SetState(WON)
        if self.demo:
            return
        harvest = sum(VALUES[kind] * (2 if prize else 1) for kind, prize in self.delivered)
        spared = max(0, self.days - self.day)
        value = harvest + spared * DAY_BONUS
        stars = [True, len(self.delivered) >= self.totalSeeds, self.day <= self.level["par"]]
        before = save.Field(self.levelIndex)
        firstTime = not before["stars"][0]
        record = not firstTime and self.totalTime < before["time"]
        save.data["crops"] += len(self.delivered)
        gained = save.RecordField(self.levelIndex, stars, value, min(self.day, self.days), self.totalTime)
        self.results = dict(harvest=harvest, spared=spared, value=value, stars=stars, gained=gained, first=firstTime, record=record)
        audio.Play("win")
        for i in range(5):
            self._effects.Burst(60 + i * 90, 60, [STRAW, ORANGE, GREEN_LIGHT, WHITE], 16, 120, 130, 1.5, 2)

    def _Lose(self):
        self._SetState(LOST)
        audio.Play("lose")
        save.Save()

    def Update(self, currentScene : Scene):
        self._effects.timeScale = 0.0 if self.paused else 1.0
        if self.paused:
            return
        dt = 0 if self._effects.stopped else self.game.deltaTime
        self.stateTime += dt
        for plot in self.plots:
            plot.pop = max(0.0, plot.pop - dt)
            plot.wobble = max(0.0, plot.wobble - dt)

        night = 0.0
        if self.state == PLAY:
            self.totalTime += dt
        elif self.state == DYING:
            night = min(1.0, self.stateTime / DYING_TIME)
            if self.stateTime >= DYING_TIME:
                self._SetState(NIGHTFALL)
                self._growDelay = 0.12
                self.day += 1
                if self.day > self.days:
                    if self.quotaMet:
                        self.Win()
                    elif self.demo:
                        currentScene.Restart()
                    else:
                        self._Lose()
        elif self.state == NIGHTFALL:
            night = 1.0
            self._growDelay -= dt
            if self._growing and self._growDelay <= 0:
                self._GrowTonight(*self._growing.pop(0))
                self._growDelay = 0.13
            if self._growing:
                self.stateTime = min(self.stateTime, NIGHT_TIME - 0.35)     # Leave time to see the last one grow.
            elif not self.demo and currentScene.controls.hurry:             # Impatient farmers can hurry the moon along.
                self.stateTime += dt * 2
            if self.stateTime >= NIGHT_TIME:
                self._Dawn()
        elif self.state == LOST:
            night = 1.0
        self.nightAlpha += max(-dt * 3.5, min(dt * 5, night - self.nightAlpha))
        self._night.enabled = self.nightAlpha > 0.01
        if self._night.enabled:
            self._night.sprite.set_alpha(int(178 * self.nightAlpha))

        if self.state in (WON, LOST):
            if self.stateTime > (1.0 if self.state == WON else 0.9) and self.onEnd:
                callback, self.onEnd = self.onEnd, None
                callback(self.state == WON)
            if self.state == WON and self.demo and self.stateTime > 1.6:
                currentScene.Restart()

        if self.demo:
            return
        # Music thickens as the field gets going, and thins out to the bare banjo when a day is lost.
        ripening = any(plot.kind and plot.stage >= RIPE for plot in self.plots) or self.farmer.carrying
        audio.SetStems((1.0, 1.0 if self.state in (PLAY, WON) else 0.35, 1.0 if ripening or self.state == WON else 0.0))
        audio.Duck(0.35 if self.state in (WON, LOST) and self.stateTime < 2 else 1.0)

    def _PaintNight(self, canvas):
        """The skull moon crossing the sky."""
        if self.nightAlpha < 0.05 or self.state not in (DYING, NIGHTFALL):
            return
        time = self.stateTime + (DYING_TIME if self.state == NIGHTFALL else 0)
        progress = time / (DYING_TIME + NIGHT_TIME)
        moon = Scaled(Art("day_left"), 3, 3)
        x = -20 + progress * (SCREEN_WIDTH + 40)
        y = 74 - math.sin(progress * math.pi) * 44
        canvas.blit(moon, (x - moon.get_width() / 2, y - moon.get_height() / 2))
