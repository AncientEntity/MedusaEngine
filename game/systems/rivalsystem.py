import math
import random

from engine.ecs import EntitySystem, Scene
from game.course import BLUE, RED, SUNK, DROWNED, WIDTH, HEIGHT, MIN_ROLL, MAX_ROLL, MIN_CHIP, MAX_CHIP, ROUGH_DRAG, FAIRWAY_DRAG
from game.holes import RUNNER, BROOD, SPITTER, THUNDER
from game.systems.ballsystem import COSTS, Glide, MAX_BEETLES

SHOTS_PER_FRAME = 2
REACH = 205             # Longest shot worth planning


class RivalSystem(EntitySystem):
    """Plays a side by the same rules as the player: same dew, same balls, same physics.
    It picks something to aim at, tries out shots in its head a couple per frame, then hits the best one a little off target."""
    def __init__(self, team=RED, brain=None):
        super().__init__()
        self.team = team
        self.brain = dict(think=3.0, error=0.05, army=8, spite=0.7)
        self.brain.update(brain or {})
        self.asleep = False
        self.timer = 2.0
        self.plan = None            # A generator that ends with a shot
        self.shot = None
        self.armyTimer = 1.0
        self.attacking = None
        self.saving = None          # A ball it is waiting to afford

    def Update(self, currentScene : Scene):
        dt = currentScene.Delta()
        if dt <= 0 or currentScene.phase != "play" or self.asleep:
            return
        self.armyTimer -= dt
        if self.armyTimer <= 0:
            self.armyTimer = 1.1
            self.CommandArmy(currentScene)

        me = currentScene.commanders[self.team]
        if self.plan is None:
            self.timer -= dt
            if self.timer <= 0:
                self.plan = self.ChooseShot(currentScene, me)
                self.shot = None
            return
        for _ in range(SHOTS_PER_FRAME):
            try:
                next(self.plan)
            except StopIteration as stop:
                self.shot, self.plan = stop.value, None
                self.timer = self.brain["think"] * random.uniform(0.75, 1.25)
                if self.shot:
                    self.Hit(currentScene, me)
                else:
                    self.timer = min(self.timer, 1.2)
                return

    def Hit(self, scene, me):
        kind, chip, tee, angle, power = self.shot
        error = self.brain["error"]
        angle += random.gauss(0, error)
        power = min(max(power * (1 + random.gauss(0, error)), 0), 1)
        if not scene.balls.Shoot(scene, me, tee, angle, power, kind, chip):
            self.timer = 0.6

    # ------------------------------------------------------------ Golf

    def Tees(self, scene):
        nest = scene.nests[self.team]
        spots = [tuple(nest.parentEntity.position)]
        spots += [(cup.pin.x, cup.pin.y) for cup in scene.structures.cups if cup.owner == self.team]
        spots += [tuple(s.parentEntity.position) for s in scene.combat.Structures(self.team) if s.kind == "tee"]
        return spots

    def ChooseShot(self, scene, me):
        """A generator that yields after every shot it imagines."""
        unlocked = scene.hole.balls
        course, combat = scene.course, scene.combat
        foeTeam = BLUE + RED - self.team
        foeNest = scene.nests[foeTeam].parentEntity.position
        home = scene.nests[self.team].parentEntity.position
        tees = self.Tees(scene)
        army, foes = combat.Beetles(self.team), combat.Beetles(foeTeam)
        open_ = [cup for cup in scene.structures.cups if cup.owner != self.team and cup.pin.shut < 2]
        mine = [cup for cup in scene.structures.cups if cup.owner == self.team]

        def Affords(kind):
            return kind in unlocked and me.dew >= COSTS[kind]

        # A crowd of enemies in range is a gift
        if Affords(THUNDER) and len(foes) >= 3:
            crowd, middle = 0, None
            for foe in foes:
                x, y = foe.parentEntity.position
                near = [o.parentEntity.position for o in combat.EnemiesNear(self.team, x, y, 26)]
                if len(near) > crowd:
                    crowd, middle = len(near), (sum(p[0] for p in near) / len(near), sum(p[1] for p in near) / len(near))
            if crowd >= 4 or (crowd >= 3 and math.dist(middle, home) < 90):
                shot = yield from self.Aim(scene, middle, tees, THUNDER, 12)
                if shot:
                    return shot

        # Danger at home, or at a cup
        for place in [home] + [(cup.pin.x, cup.pin.y) for cup in mine]:
            threat = len(combat.EnemiesNear(self.team, *place, 70))
            help_ = len(combat.EnemiesNear(foeTeam, *place, 70))
            if threat > help_ + 1:
                spot = (place[0] + (18 if place[0] < WIDTH / 2 else -18), place[1] + random.uniform(-14, 14))
                if Affords(SPITTER) and random.random() < 0.4:
                    shot = yield from self.Aim(scene, spot, tees, SPITTER, 16)
                    if shot:
                        return shot
                if Affords(BROOD) and len(army) < MAX_BEETLES - 3:
                    shot = yield from self.Aim(scene, spot, tees, BROOD, 22)
                    if shot:
                        return shot
                break

        # What to do otherwise
        wishes = {"cup": 3.2 if len(mine) < 2 else 1.6, "army": 1.7 if len(army) < self.brain["army"] * 1.6 else 0.4,
                  "nest": self.brain["spite"] * (1.2 if len(mine) >= 2 else 0.3), "plant": 0.35 if len(mine) >= 2 and SPITTER in unlocked else 0}
        if scene.nests[foeTeam].pin.shut > 3:
            wishes["nest"] = 0
        if not open_:
            wishes["cup"] = 0
            wishes["nest"] *= 2
        if self.saving:         # It chose this last time but was too poor
            wish, self.saving = self.saving, None
        else:
            wish = random.choices(list(wishes), list(wishes.values()))[0]

        if wish == "army":
            if not Affords(BROOD):
                self.saving = "army"
                return None
            goal = self.attacking or (min(((c.pin.x, c.pin.y) for c in open_), key=lambda p: math.dist(p, home)) if open_ else foeNest)
            front = min(tees, key=lambda tee: math.dist(tee, goal))
            spot = (front[0] + (goal[0] - front[0]) * 0.35, front[1] + (goal[1] - front[1]) * 0.35)
            return (yield from self.Aim(scene, spot, [front], BROOD, 60))
        if wish == "plant" and mine:
            if not Affords(SPITTER):
                self.saving = "plant"
                return None
            place = random.choice(mine)
            return (yield from self.Aim(scene, (place.pin.x + random.uniform(-16, 16), place.pin.y + 18), tees, SPITTER, 26))

        if wish == "nest" or not open_:
            if scene.nests[foeTeam].pin.shut > 3:
                return None
            target, sinkable = tuple(foeNest), scene.nests[foeTeam].pin
        else:
            def Worth(cup):
                return min(math.dist((cup.pin.x, cup.pin.y), tee) for tee in tees) - (25 if cup.owner == foeTeam else 0) + random.uniform(0, 45)
            cup = min(open_, key=Worth)
            target, sinkable = (cup.pin.x, cup.pin.y), cup.pin
        if me.dew < COSTS[RUNNER]:
            return None
        # A brood ball in the cup guards it at once, if it can spare the dew
        kind = BROOD if wish == "cup" and me.dew >= COSTS[BROOD] + 12 and random.random() < 0.4 else RUNNER
        shot = yield from self.Aim(scene, target, tees, kind, 999, sinkable)
        return shot

    def Aim(self, scene, target, tees, kind, tolerance, pin=None):
        """Searches for the shot that ends nearest the target. If a pin is given, dropping into it beats everything."""
        course = scene.course
        foes = [tuple(b.parentEntity.position) for b in scene.combat.Beetles(BLUE + RED - self.team)]
        best, bestScore = None, 1e9
        glide = Glide(kind)

        def Judge(tee, angle, power, chip):
            nonlocal best, bestScore
            ball, _ = course.Simulate(tee[0], tee[1], angle, power, chip, self.team, glide, foes)
            score = math.dist((ball.x, ball.y), target)
            if ball.state == DROWNED:
                score += 400
            elif ball.state == SUNK:
                score = -100 if ball.pin is pin else score + (0 if pin else 10)
            if score < bestScore:
                best, bestScore = (kind, chip, tee, angle, power), score

        nearest = sorted(tees, key=lambda tee: math.dist(tee, target))[:3]
        for tee in nearest:
            distance = math.dist(tee, target)
            straight = math.atan2(target[1] - tee[1], target[0] - tee[0])
            drag = (FAIRWAY_DRAG if course.TurfAt((tee[0] * 2 + target[0]) / 3, (tee[1] * 2 + target[1]) / 3) else ROUGH_DRAG) * glide
            for chip in (False, True):
                if chip:
                    guess = (min(distance * 0.9, REACH) - MIN_CHIP) / (MAX_CHIP - MIN_CHIP)
                else:
                    guess = (math.sqrt(2 * drag * distance) - MIN_ROLL) / (MAX_ROLL - MIN_ROLL)
                guess = min(max(guess, 0), 1)
                for change in (0, 0.1, -0.1, 0.2):
                    for turn in (0, 0.07, -0.07):
                        if 0 <= guess + change <= 1:
                            Judge(tee, straight + turn, guess + change, chip)
                            yield
                    if bestScore <= -100:
                        break
                if bestScore <= -100:
                    break
            if bestScore <= -100:
                break
        # Something may be in the way, so look at wider angles too, then polish the best shot
        if bestScore > 25:
            for turn in (0.3, -0.3, 0.55, -0.55, 0.8, -0.8):
                for power in (0.6, 1.0):
                    tee = nearest[0]
                    Judge(tee, math.atan2(target[1] - tee[1], target[0] - tee[0]) + turn, power, False)
                    yield
        for _ in range(12):
            if bestScore <= 2 or not best:
                break
            _, chip, tee, angle, power = best
            Judge(tee, angle + random.gauss(0, 0.05), min(max(power + random.gauss(0, 0.06), 0), 1), chip)
            yield
        if not best or bestScore > min(tolerance, 390):
            return None
        if pin and bestScore > -100:
            # It can't reach yet, so this ball should at least be a step closer
            if bestScore > min(math.dist(tee, target) for tee in tees) - 20:
                return None
        return best

    # ------------------------------------------------------------ War

    def CommandArmy(self, scene):
        combat = scene.combat
        foeTeam = BLUE + RED - self.team
        army, foes = combat.Beetles(self.team), combat.Beetles(foeTeam)
        if not army:
            self.attacking = None
            return
        home = tuple(scene.nests[self.team].parentEntity.position)
        cups = scene.structures.cups
        mine = [(c.pin.x, c.pin.y) for c in cups if c.owner == self.team]
        cx = sum(b.parentEntity.position[0] for b in army) / len(army)
        cy = sum(b.parentEntity.position[1] for b in army) / len(army)

        # Defend whatever is being attacked, the nest first
        for place, radius in [(home, 95)] + [(spot, 60) for spot in mine]:
            threat = len(combat.EnemiesNear(self.team, *place, radius))
            if threat and (place == home or math.dist(place, (cx, cy)) < 230):
                close = sorted(army, key=lambda b: math.dist(b.parentEntity.position, place))[:max(threat + 2, 3)]
                self.Send(scene, close, place)
                if len(close) == len(army):
                    return
                army = [b for b in army if b not in close]
                break

        open_ = [(c.pin.x, c.pin.y) for c in cups if c.owner != self.team]
        def Risk(place):
            return math.dist(place, (cx, cy)) + 26 * len(combat.EnemiesNear(self.team, *place, 60))
        enough = len(army) >= self.brain["army"] or len(army) >= len(foes) * 1.5 + 2
        if enough and (not open_ or len(mine) >= max(len(cups) // 2 + 1, 2)):
            goal = tuple(scene.nests[foeTeam].parentEntity.position)
        elif open_ and (enough or len(army) >= 3):
            goal = min(open_, key=Risk)
            if not enough and len(combat.EnemiesNear(self.team, *goal, 60)) >= len(army):
                goal = None
        else:
            goal = None
        self.attacking = goal
        if goal is None:
            goal = min(mine, key=lambda p: math.dist(p, (cx, cy))) if mine else (home[0] + (30 if home[0] < WIDTH / 2 else -30), home[1])
        self.Send(scene, army, goal)

    def Send(self, scene, beetles, place):
        SendBeetles(scene, beetles, place[0], place[1])


def SendBeetles(scene, beetles, x, y):
    """Gives each beetle its own spot in a loose spiral round x, y, keeping any that are already going there."""
    rally = scene.course.Reachable(x, y)
    for i, beetle in enumerate(sorted(beetles, key=lambda b: math.dist(b.parentEntity.position, (x, y)))):
        reach = 5.5 * math.sqrt(i)
        turn = i * 2.4
        spot = scene.course.Reachable(min(max(x + math.cos(turn) * reach, 6), WIDTH - 6), min(max(y + math.sin(turn) * reach, 6), HEIGHT - 6))
        if math.dist(beetle.parentEntity.position, spot) < 14:
            beetle.order = None
        elif beetle.order is None or math.dist(beetle.order, spot) > 24:
            beetle.order, beetle.rally = spot, rally
