import math

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game import assets, prefabs
from game.components.battlecomponents import BallComponent, BeetleComponent, CupComponent
from game.course import Roll, STEP, ROLLING, RESTED, SUNK, DROWNED, RUNNER_GLIDE, BLOCK_SLOW, BLUE
from game.holes import RUNNER, BROOD, SPITTER, THUNDER, BALL_ORDER
from game.systems.soundsystem import SoundSystem

COSTS = {RUNNER: 12, BROOD: 25, SPITTER: 30, THUNDER: 35}
BALL_NAMES = {RUNNER: "Runner", BROOD: "Brood", SPITTER: "Spitter", THUNDER: "Thunder"}
ABOUT = {RUNNER: "Rolls far. Becomes a tee you can play on from.",
         BROOD: "Hatches four beetles where it stops.",
         SPITTER: "Grows a plant that spits at enemies.",
         THUNDER: "Blows up where it stops, or on the first enemy it meets."}
RELOAD = 0.9                # Seconds between swings
BROOD_SIZE = 4
MAX_BEETLES = 36            # Per side
BLAST_RADIUS = 32
NEST_HOLE_DAMAGE = 20       # Holing a ball in the enemy nest
PLUG_TIME = 18              # Seconds a nest stays shut after that
SINK_REWARD = 8            # Dew for holing a cup
MAX_TEES, MAX_SPITTERS = 8, 6


def Glide(kind):
    return RUNNER_GLIDE if kind == RUNNER else 1.0


class BallSystem(EntitySystem):
    """Hits balls, rolls them, and turns them into something where they stop."""
    def __init__(self):
        super().__init__([BallComponent])
        self._time = 0.0

    def CanShoot(self, commander, kind=None):
        return commander.cooldown <= 0 and commander.dew >= COSTS[kind or commander.kind]

    def Shoot(self, scene, commander, tee, angle, power, kind=None, chip=None):
        kind = kind or commander.kind
        chip = commander.chip if chip is None else chip
        if not self.CanShoot(commander, kind):
            return False
        commander.dew -= COSTS[kind]
        commander.strokes += 1
        commander.cooldown = RELOAD
        commander.swing, commander.swingAngle, commander.tee, commander.pull = 0.45, angle, tuple(tee), 0.0
        roll = Roll(tee[0], tee[1], angle, power, chip, commander.team, Glide(kind))
        prefabs.CreateBall(scene, roll, kind, commander)
        SoundSystem.Play("chip" if chip else "swing", 0.55 + 0.45 * power)
        scene.effects.Burst(tee[0], tee[1], [(74, 138, 73), (50, 113, 67), (92, 64, 56)], 6 + int(power * 8), 45, 70)
        return True

    def Update(self, currentScene : Scene):
        dt = currentScene.Delta()
        for commander in currentScene.commanders.values():
            commander.cooldown = max(commander.cooldown - dt, 0)
            commander.swing = max(commander.swing - dt, 0)
        self._time = min(self._time + dt, 0.1)
        while self._time >= STEP:       # Fixed steps, so that a ball always does what the aiming line said
            self._time -= STEP
            for ball in currentScene.components[BallComponent][:]:
                self.Step(currentScene, ball)
        for ball in currentScene.components[BallComponent]:
            self.Show(ball, dt)

    def Step(self, scene, ball):
        roll = ball.roll
        if roll.state != ROLLING:
            return
        scene.course.StepBall(roll)
        self.React(scene, ball)

        if roll.air <= 0 and roll.state == ROLLING:
            radius = 9 if ball.kind == RUNNER else 6
            if not ball.lastMown or (roll.x - ball.lastMown[0]) ** 2 + (roll.y - ball.lastMown[1]) ** 2 > 9:
                if ball.lastMown:
                    scene.effects.Burst(roll.x, roll.y, [(110, 176, 96), (74, 138, 73)], 1, 26, 46, 0.5)
                ball.lastMown = (roll.x, roll.y)
                scene.Mow(roll.x, roll.y, radius, roll.team)
            self.Bowl(scene, ball)
        if roll.state != ROLLING:
            self.Finish(scene, ball)

    def React(self, scene, ball):       # Sounds and dust for whatever it just bumped into
        roll = ball.roll
        if roll.bumps == "land":
            SoundSystem.Play("land", 0.8)
            scene.effects.Burst(roll.x, roll.y, [(74, 138, 73), (160, 210, 130)], 10, 60, 60)
            scene.effects.Ring(roll.x, roll.y, 2, 12, (246, 234, 204), 0.25)
        elif roll.bumps in ("wall", "rock"):
            SoundSystem.Play("bounce", 0.7)
            scene.effects.Burst(roll.x, roll.y, [(176, 180, 186), (128, 130, 146)], 6, 50, 40, 0.4)
        elif roll.bumps == "mushroom":
            SoundSystem.Play("boing", 0.7)
            scene.BounceMushroom(roll.x, roll.y)
            scene.effects.Burst(roll.x, roll.y, [(255, 224, 240), (204, 92, 168)], 9, 60, 60)
        elif roll.bumps == "lip" and not ball.lipped:
            ball.lipped = True
            SoundSystem.Play("lip")
            scene.effects.Say(roll.x, roll.y - 14, "Too fast!", assets.CREAM, 10, 0.8)

    def Bowl(self, scene, ball):        # Runs into enemies
        roll = ball.roll
        speed = roll.Speed()
        if speed < 25:
            return
        combat = scene.combat
        for beetle in combat.EnemiesNear(roll.team, roll.x, roll.y, 9):
            if beetle in ball.hit:
                continue
            ball.hit.add(beetle)
            if ball.kind == THUNDER:
                roll.state = RESTED
                return
            nx, ny = beetle.parentEntity.position[0] - roll.x, beetle.parentEntity.position[1] - roll.y
            length = math.hypot(nx, ny) or 1
            beetle.knock = [roll.vx * 0.6 + nx / length * 40, roll.vy * 0.6 + ny / length * 40]
            combat.HurtBeetle(scene, beetle, 1 + int(speed / 50))
            roll.Slow(BLOCK_SLOW)
            SoundSystem.Play("bounce", 0.8)
            scene.effects.Shake(1.5)
        for structure in combat.StructuresNear(roll.team, roll.x, roll.y, 4):
            if structure in ball.hit or structure.kind == "nest":
                continue
            ball.hit.add(structure)
            if ball.kind == THUNDER:
                roll.state = RESTED
                return
            combat.HurtStructure(scene, structure, 7 if structure.kind == "tee" else 5, ball.commander)
            roll.Slow(BLOCK_SLOW)
            SoundSystem.Play("bounce")

    def Finish(self, scene, ball):
        roll, kind, commander, effects = ball.roll, ball.kind, ball.commander, scene.effects
        team = commander.team
        scene.DeleteEntity(ball.parentEntity)
        mine = team == BLUE
        if roll.state == DROWNED:
            SoundSystem.Play("splash")
            effects.Burst(roll.x, roll.y, [(185, 228, 220), (87, 169, 184), (255, 255, 255)], 22, 50, 110, 0.8)
            effects.Ring(roll.x, roll.y, 2, 18, (185, 228, 220), 0.6)
            effects.Say(roll.x, roll.y - 10, "Splash!", assets.DEW)
            return

        if roll.state == SUNK:
            commander.sunk += 1
            component = roll.pin.component
            SoundSystem.Play("sink")
            effects.Ring(roll.x, roll.y, 4, 30, assets.GOLD, 0.5)
            effects.Burst(roll.x, roll.y, [assets.GOLD, assets.CREAM, assets.TEAM_COLORS[team]], 26, 70, 130, 1.0)
            if isinstance(component, CupComponent):
                scene.structures.TakeCup(scene, component, team, holed=True)
                commander.dew += SINK_REWARD
                effects.Say(roll.x, roll.y - 30, f"Holed it! +{SINK_REWARD} dew" if mine else "Holed!", assets.GOLD if mine else assets.BAD, 10, 1.6)
            else:
                effects.Say(roll.x, roll.y - 58, "IN THE NEST!", assets.GOLD if mine else assets.BAD, 20, 1.6)
                scene.combat.HurtStructure(scene, component, NEST_HOLE_DAMAGE, commander)
                roll.pin.shut = PLUG_TIME
                return

        for nest in scene.nests.values():       # Nothing can be built on top of a nest
            nx, ny = nest.parentEntity.position
            distance = math.hypot(roll.x - nx, roll.y - ny)
            if distance < 30 and kind != THUNDER:
                side = math.atan2(roll.y - ny, roll.x - nx) if distance > 1 else math.atan2(0, 320 - nx)
                roll.x, roll.y = nx + math.cos(side) * 30, ny + math.sin(side) * 30

        if kind == RUNNER:
            if roll.state == RESTED:
                tees = [s for s in scene.combat.Structures(team) if s.kind == "tee"]
                for tee in tees:
                    if math.dist(tee.parentEntity.position, (roll.x, roll.y)) < 12:
                        scene.combat.Remove(scene, tee)
                        tees.remove(tee)
                        break
                if len(tees) >= MAX_TEES:
                    scene.combat.Remove(scene, max(tees, key=lambda t: t.age))
                prefabs.CreateTee(scene, team, roll.x, roll.y)
                SoundSystem.Play("tee", 0.8)
                effects.Ring(roll.x, roll.y, 2, 14, assets.TEAM_COLORS[team], 0.35)
        elif kind == BROOD:
            count = BROOD_SIZE + (2 if roll.state == SUNK else 0)
            room = MAX_BEETLES - len(scene.combat.Beetles(team))
            if count > room and mine:
                effects.Say(roll.x, roll.y - 12, "Swarm is full", assets.BAD)
            for i in range(min(count, room)):
                angle = i / count * math.tau + 0.4
                x, y = scene.course.Reachable(roll.x + math.cos(angle) * 11, roll.y + math.sin(angle) * 9)
                beetle = prefabs.CreateBeetle(scene, team, x, y, angle)
                beetle.knock = [math.cos(angle) * 55, math.sin(angle) * 45]
                commander.hatched += 1
            SoundSystem.Play("hatch")
            effects.Burst(roll.x, roll.y, [(226, 255, 184), (168, 222, 120), assets.CREAM], 16, 55, 80)
        elif kind == SPITTER:
            spitters = [s for s in scene.combat.Structures(team) if s.kind == "spitter"]
            if len(spitters) >= MAX_SPITTERS:
                scene.combat.Remove(scene, max(spitters, key=lambda s: s.age))
            y = roll.y + 14 if roll.state == SUNK else roll.y       # Beside the cup, not on it
            prefabs.CreateSpitter(scene, team, roll.x, y)
            SoundSystem.Play("grow")
            effects.Burst(roll.x, y, [(60, 140, 72), (92, 64, 56)], 14, 40, 80)
        elif kind == THUNDER:
            self.Blast(scene, roll.x, roll.y, commander)

    def Blast(self, scene, x, y, commander):
        effects = scene.effects
        SoundSystem.Play("blast")
        effects.Shake(7)
        effects.flash = 0.35
        effects.Ring(x, y, 6, BLAST_RADIUS + 8, (255, 236, 150), 0.35)
        effects.Ring(x, y, 2, BLAST_RADIUS, (255, 176, 60), 0.5)
        effects.Burst(x, y, [(255, 236, 150), (255, 176, 60), (206, 96, 48), (90, 80, 90)], 46, 130, 130, 0.9, 3)
        for beetle in scene.combat.EnemiesNear(commander.team, x, y, BLAST_RADIUS):
            dx, dy = beetle.parentEntity.position[0] - x, beetle.parentEntity.position[1] - y
            distance = math.hypot(dx, dy) or 1
            beetle.knock = [dx / distance * 130, dy / distance * 130]
            scene.combat.HurtBeetle(scene, beetle, 5 if distance < BLAST_RADIUS * 0.72 else 3)
        for structure in scene.combat.StructuresNear(commander.team, x, y, BLAST_RADIUS - 6):
            scene.combat.HurtStructure(scene, structure, 10 if structure.kind != "nest" else 6, commander)

    def Show(self, ball, dt):
        roll = ball.roll
        ball.spin += roll.Speed() * dt * 0.16
        ball.parentEntity.position[0], ball.parentEntity.position[1] = roll.x, roll.y
        renderer = ball.parentEntity.GetComponent(SpriteRenderer)
        renderer.offset[1] = -roll.Height() - 1
        renderer.sprite = assets.Frames("balls", 9, 9)[BALL_ORDER.index(ball.kind) * 4 + int(ball.spin) % 4]
