"""Plays every hole with the real physics to prove it can be finished, and reports the fewest shots it found.

    python game/jellylinks/tools/solve_holes.py [--save FILE.json] [course.hole ...]      e.g. 1.3 2.5
"""
import copy
import json
import math
import multiprocessing
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

# engine.logging deletes old files in ./logging when imported, which breaks when many processes do it at once.
os.chdir(tempfile.mkdtemp(prefix="jellylinks-solve-"))
import engine.logging  # noqa: E402
os.chdir(ROOT)

ANGLES = 40
POWERS = (0.15, 0.35, 0.55, 0.78, 1.0)
BEAM = 6
MAX_SHOTS = 7


def Setup(course, hole):
    from game.jellylinks.course.holes import GetHole
    from game.jellylinks.course.holeloader import BuildHole
    from game.jellylinks.components.ballcomponent import BallComponent
    courseMap, actors = BuildHole(GetHole(course, hole))
    return courseMap, actors, BallComponent(courseMap.start)


def Simulate(courseMap, actors, ball, shot):
    from game.jellylinks.components.ballcomponent import BALL_MOVING
    from game.jellylinks.course.physics import Launch, StepBall, STEP
    actors = [copy.copy(actor) for actor in actors]
    ball = copy.copy(ball)
    courseMap = copy.copy(courseMap)
    angle, shotIndex, power = shot
    Launch(ball, angle, shotIndex, power)
    events = []
    courseTime = 0.0
    patrolling = [actor for actor in actors if actor.patrol]
    while ball.state == BALL_MOVING and courseTime < 14:
        courseTime += STEP
        for actor in patrolling:
            if actor.active:
                actor.UpdatePatrol(courseTime, courseMap)
        StepBall(courseMap, ball, actors, events)
    return courseMap, actors, ball


def Expand(task):
    """Tries every shot from one position. Returns the outcomes worth keeping."""
    from game.jellylinks.components.ballcomponent import BALL_REST, BALL_SUNK
    course, hole, history, openGates, activeFlags, kinds, position = task
    courseMap, actors, ball = Setup(course, hole)
    courseMap.openGates = openGates
    for actor, active, kind in zip(actors, activeFlags, kinds):
        actor.active, actor.kind = active, kind[0]
        if kind[0] == "hole":
            actor.patrol, actor.height = None, 0.45
            actor.x, actor.y, actor.z = kind[1]
    ball.Place(position)

    targets = [a for a in actors if a.active and (a.IsEnemy() or a.kind in ("hole", "switch", "portal"))]
    angles = [i / ANGLES * math.tau for i in range(ANGLES)]
    angles += [math.atan2(a.y - ball.y, a.x - ball.x) + offset for a in targets for offset in (-0.04, 0, 0.04)]
    outcomes = {}
    for angle in angles:
        for shotIndex in range(3):
            for power in POWERS:
                shot = (angle, shotIndex, power)
                newMap, newActors, newBall = Simulate(courseMap, actors, ball, shot)
                if newBall.state == BALL_SUNK:
                    return [("sunk", history + [shot], None)]
                if newBall.state != BALL_REST:
                    continue
                enemies = [a for a in newActors if a.active and (a.IsEnemy() or a.kind == "hole")]
                left = sum(a.IsEnemy() for a in enemies)
                nearest = min(math.dist(newBall.Position(), (a.x, a.y, a.z)) for a in enemies)
                score = left * 10 + nearest - (4 if newMap.openGates else 0)
                key = (tuple(a.active for a in newActors), newMap.openGates, int(newBall.x), int(newBall.y))
                if key not in outcomes or score < outcomes[key][0]:
                    state = (course, hole, history + [shot], newMap.openGates, key[0],
                             tuple((a.kind, (a.x, a.y, a.z)) for a in newActors), newBall.Position())
                    outcomes[key] = (score, state)
    best = sorted(outcomes.items(), key=lambda item: item[1][0])[:BEAM]
    return [("state", score, (key, state)) for key, (score, state) in best]


def Main():
    from game.jellylinks.course.holes import COURSES
    wanted = sys.argv[1:]
    savePath = None
    if "--save" in wanted:
        index = wanted.index("--save")
        savePath = wanted[index + 1]
        del wanted[index:index + 2]
    fronts = {}
    for c, course in enumerate(COURSES):
        for h in range(len(course["holes"])):
            if wanted and f"{c + 1}.{h + 1}" not in wanted:
                continue
            _, actors, ball = Setup(c, h)
            fronts[(c, h)] = [(c, h, [], False, tuple(a.active for a in actors),
                               tuple((a.kind, (a.x, a.y, a.z)) for a in actors), ball.Position())]
    solved, startTime = {}, time.time()
    with multiprocessing.Pool(min(14, max(1, os.cpu_count() - 4))) as pool:
        for depth in range(1, MAX_SHOTS + 1):
            tasks = [task for front in fronts.values() for task in front]
            if not tasks:
                break
            found = {key: {} for key in fronts}
            for task, results in zip(tasks, pool.map(Expand, tasks, chunksize=1)):
                key = task[:2]
                for result in results:
                    if result[0] == "sunk":
                        solved.setdefault(key, result[1])
                    else:
                        stateKey, state = result[2]
                        if stateKey not in found[key] or result[1] < found[key][stateKey][0]:
                            found[key][stateKey] = (result[1], state)
            fronts = {key: [state for _, state in sorted(found[key].values(), key=lambda v: v[0])[:BEAM]]
                      for key in fronts if key not in solved}
    if savePath:
        with open(savePath, "w") as file:
            json.dump({f"{c}.{h}": shots for (c, h), shots in solved.items()}, file)
    failed = False
    for c, course in enumerate(COURSES):
        for h, hole in enumerate(course["holes"]):
            if wanted and f"{c + 1}.{h + 1}" not in wanted:
                continue
            shots = solved.get((c, h))
            failed |= shots is None
            detail = "NOT SOLVED" if shots is None else f"{len(shots)} shots, par {hole['par']}: " + ", ".join(
                f"{('Roll', 'Chip', 'Lob')[s]} {math.degrees(a) % 360:.0f} deg {p:.2f}" for a, s, p in shots)
            print(f"{c + 1}.{h + 1} {hole['name']:<20} {detail}")
    print(f"{time.time() - startTime:.0f}s")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    Main()
