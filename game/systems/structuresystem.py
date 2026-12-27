import math
import random

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game import assets, prefabs
from game.components.battlecomponents import StructureComponent, CupComponent
from game.course import NONE, BLUE, RED, WIDTH
from game.systems.soundsystem import SoundSystem

NEST_DEW, CUP_DEW = 1.5, 0.35       # Dew per second
CLAIM_RADIUS = 28
CLAIM_TIME = 14.0                   # Seconds for one beetle to take a cup alone
CAP_TIME = 12                       # Seconds a newly taken cup is capped, so it can't be holed straight back
CLAIM_CROWD = 5                     # More than this many are no quicker
SPITTER_RANGE, NEST_RANGE = 58, 48
SPITTER_RELOAD, NEST_RELOAD = 0.95, 0.42
GUARDS, GUARD_TIME = 4, 6.0          # A nest hatches this many beetles for free, one at a time
RUSH_TIME = 300                     # When both sides start earning double


class StructureSystem(EntitySystem):
    """Cups, dew, plants, nests and tees."""
    def __init__(self):
        super().__init__([StructureComponent, CupComponent])
        self.all = []
        self.cups = []
        self.wave = 0.0
        self.rushed = False

    def OnNewComponent(self, component):
        (self.cups if isinstance(component, CupComponent) else self.all).append(component)

    def OnDeleteComponent(self, component):
        (self.cups if isinstance(component, CupComponent) else self.all).remove(component)

    def Update(self, currentScene : Scene):
        dt = currentScene.Delta()
        self.wave += dt
        if dt > 0 and currentScene.phase == "play":
            self.Earn(currentScene, dt)
        for cup in self.cups:
            self.Claim(currentScene, cup, dt)
            cup.pin.shut = max(cup.pin.shut - dt, 0)
            renderer = cup.parentEntity.GetComponent(SpriteRenderer)
            renderer.sprite = assets.Frames("flag_" + assets.TEAM_NAMES[cup.owner], 22, 32)[int(self.wave * 6 + cup.pin.x) % 4]
        for structure in self.all[:]:
            self.Guard(currentScene, structure, dt)

    def Earn(self, scene, dt):
        if not self.rushed and scene.clock > RUSH_TIME:
            self.rushed = True
            SoundSystem.Play("rush")
            scene.Announce("DEW RUSH", "Everyone earns double from now on")
        for team, commander in scene.commanders.items():
            cups = sum(cup.owner == team for cup in self.cups)
            commander.rate = (NEST_DEW + CUP_DEW * cups) * commander.income * (2 if self.rushed else 1)
            commander.dew = min(commander.dew + commander.rate * dt, 200)

    def Claim(self, scene, cup, dt):
        """Beetles standing round a cup take it, slowly, if no enemy is there to argue."""
        x, y = cup.pin.x, cup.pin.y
        crowd = {BLUE: 0, RED: 0}
        for beetle in scene.beetles.Near(x, y, CLAIM_RADIUS):
            if beetle.health > 0 and math.dist(beetle.parentEntity.position, (x, y)) < CLAIM_RADIUS:
                crowd[beetle.team] += 1
        cup.contested = crowd[BLUE] > 0 and crowd[RED] > 0
        if cup.contested:
            return
        team = BLUE if crowd[BLUE] else RED if crowd[RED] else NONE
        if team == NONE or team == cup.owner:
            cup.progress = max(cup.progress - dt * 0.25, 0)
            return
        if cup.claimant != team:
            cup.progress -= dt * 0.8
            if cup.progress <= 0:
                cup.claimant, cup.progress = team, 0.0
            return
        cup.progress += min(crowd[team], CLAIM_CROWD) * dt / CLAIM_TIME
        if cup.progress >= 1:
            self.TakeCup(scene, cup, team)

    def TakeCup(self, scene, cup, team, holed=False):
        before = cup.owner
        cup.owner = cup.pin.owner = team
        cup.progress = 0.0
        cup.claimant = NONE
        cup.pin.shut = CAP_TIME
        scene.Mow(cup.pin.x, cup.pin.y, 15, team)
        scene.effects.Ring(cup.pin.x, cup.pin.y, 4, 26, assets.TEAM_COLORS[team], 0.5)
        if not holed:
            scene.effects.Say(cup.pin.x, cup.pin.y - 30, "Cup taken" if team == BLUE else "Cup lost" if before == BLUE else "Rival takes a cup",
                              assets.GOOD if team == BLUE else assets.BAD)
            SoundSystem.Play("star" if team == BLUE else "lose_cup", 0.7)
        elif before == BLUE:
            SoundSystem.Play("lose_cup", 0.8)

    def Guard(self, scene, structure, dt):
        structure.age += dt
        structure.flash = max(structure.flash - dt, 0)
        structure.alarm = max(structure.alarm - dt, 0)
        structure.spit = max(structure.spit - dt, 0)
        structure.reload -= dt
        team = assets.TEAM_NAMES[structure.team]
        if structure.kind == "tee":
            return
        x, y = structure.parentEntity.position
        nest = structure.kind == "nest"
        if structure.reload <= 0 and structure.health > 0 and dt > 0 and scene.phase == "play":
            foes = scene.combat.EnemiesNear(structure.team, x, y, NEST_RANGE if nest else SPITTER_RANGE)
            if foes:
                foe = min(foes, key=lambda b: math.dist(b.parentEntity.position, (x, y)))
                structure.reload = NEST_RELOAD if nest else SPITTER_RELOAD
                structure.spit = 0.18
                fx, fy = foe.parentEntity.position
                scene.effects.Spit(x, y - (14 if nest else 12), fx, fy, (214, 160, 240) if not nest else assets.GOLD)
                SoundSystem.Play("spit", 0.4, 0.08)
                scene.combat.HurtBeetle(scene, foe, 1)
            else:
                structure.reload = 0.15
        if nest:
            structure.pin.shut = max(structure.pin.shut - dt, 0)
        if nest and scene.phase == "play" and dt > 0:
            structure.hatch -= dt
            if structure.hatch <= 0:
                structure.hatch = GUARD_TIME
                friends = [b for b in scene.beetles.Near(x, y, 60) if b.team == structure.team]
                if len(friends) < GUARDS and len(scene.combat.Beetles(structure.team)) < GUARDS + 3:
                    side = 1 if x < WIDTH / 2 else -1
                    beetle = prefabs.CreateBeetle(scene, structure.team, x + side * 20, y + 4, 0 if side > 0 else math.pi)
                    beetle.order = (x + side * 32, y + random.uniform(-16, 16))
        if not nest:
            renderer = structure.parentEntity.GetComponent(SpriteRenderer)
            frames = assets.White if structure.flash > 0 else assets.Frames
            renderer.sprite = frames("spitter_" + team, 23, 27)[1 if structure.spit > 0 else 0]
            renderer.offset[1] = -8 + (math.sin(self.wave * 3 + x) > 0) - max(8 - structure.age * 40, 0) * -1
