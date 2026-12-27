"""Finds rooms where the tenant matters. Each plan below is a hand drawn building with a shopping list of what to put
in it; this tries random placements, solves each one, and keeps those that punish a player who ignores the tenant.
The results were picked over by hand for game/core/levels.py.

    python game/tools/roomsearch.py PLAN SECONDS [WORKERS]
"""
import multiprocessing
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from game.core.sim import Level
from game.tools.solver import Replay, Solve

# "place" is what goes on random floor cells, "walls" how many extra walls may be added,
# "needs" is a floor type the room has to be worse without, "length" is the wanted solution length.
PLANS = {
    "parlour": dict(map=["#########",
                         "#...#...#",
                         "#.......#",
                         "#.#.#.#.#",
                         "#.......#",
                         "###D#####"], place="PTbo", walls=1, length=(14, 26)),
    "dining": dict(map=["##########",
                        "#........#",
                        "#.##.###.#",
                        "#........#",
                        "#.#..#.#.#",
                        "#........#",
                        "#######D##"], place="PTbboo", walls=2, length=(24, 42)),
    "study": dict(map=["###########",
                       "#....#....#",
                       "#.~~~~~~..#",
                       "#.~##.##~.#",
                       "#.~..~..~.#",
                       "#....#....#",
                       "##D########"], place="PTbboo", walls=2, length=(25, 45), needs="~"),
    "gallery": dict(map=["############",
                         "#..........#",
                         "#.#.##.##.##",
                         "#..........#",
                         "##.##.~~.#.#",
                         "#.....~~...#",
                         "####D#######"], place="PTbbboo", walls=2, length=(32, 60)),
    "landing": dict(map=["###########",
                        "#!..#.....#",
                        "#.........#",
                        "##.##.#.#.#",
                        "#.........#",
                        "#...#....!#",
                        "#####D#####"], place="PTbboo", walls=2, length=(26, 50), needs="!"),
    "nursery": dict(map=["##########",
                         "#........#",
                         "#.#.##.#.#",
                         "#........#",
                         "#.##..##.#",
                         "#........#",
                         "##D#######"], place="PTcboo", walls=2, length=(26, 50), chime=8),
    "library": dict(map=["############",
                         "#....#.....#",
                         "#.##.#.##..#",
                         "#..~~~~....#",
                         "#.##.#.##..#",
                         "#!...#....!#",
                         "#######D####"], place="PTcbboo", walls=1, length=(36, 65), chime=10),
    "master": dict(map=["############",
                        "#...#......#",
                        "#.~~~~~~##.#",
                        "#...#......#",
                        "##.##.#.##.#",
                        "#..........#",
                        "#!...#....!#",
                        "####D#######"], place="PTbbbooo", walls=1, length=(38, 62)),
    "boxroom": dict(map=["##########",
                         "#........#",
                         "#.#.##.#.#",
                         "#........#",
                         "#.##..#..#",
                         "#........#",
                         "#####D####"], place="PTwbxo", walls=2, length=(24, 55)),
    "twins": dict(map=["############",
                       "#..........#",
                       "#.##.##.##.#",
                       "#..........#",
                       "#.#.~~~~.#.#",
                       "#..........#",
                       "######D#####"], place="PTTbboo", walls=2, length=(32, 62)),
    "attic": dict(map=["############",
                       "##...#...###",
                       "#..........#",
                       "#.##.#.###.#",
                       "#..........#",
                       "#!..##.#..!#",
                       "##........##",
                       "#####D######"], place="PTTwbxo", walls=2, length=(36, 80)),
    "last": dict(map=["############",
                      "#....##....#",
                      "#.#......#.#",
                      "#...#~~#...#",
                      "##.##~~##.##",
                      "#..........#",
                      "#.#.!..!.#.#",
                      "#..........#",
                      "######D#####"], place="PTTwwcxxo", walls=1, length=(48, 95), chime=10, limit=500000),
}


def Candidate(plan, rng):
    rows = [list(row) for row in plan["map"]]
    cells = [(x, y) for y, row in enumerate(rows) for x, char in enumerate(row) if char == "."]
    rng.shuffle(cells)
    for _ in range(rng.randint(0, plan["walls"])):
        x, y = cells.pop()
        rows[y][x] = "#"
    for thing in plan["place"]:
        x, y = cells.pop()
        rows[y][x] = thing
    return ["".join(row) for row in rows]


def Closeness(level, path):
    """How often the player is within two steps of a hunting tenant on the best route."""
    state, close = level.start, 0
    for action in path[:-1]:
        state, _ = level.Step(state, action)
        px, py = level.Position(state[0])
        for cell, target in state[2]:
            if cell != -1:
                x, y = level.Position(cell)
                close += abs(x - px) + abs(y - py) <= 2
    return close


def ShutAt(level, path):
    state = level.start
    for turn, action in enumerate(path):
        state, _ = level.Step(state, action)
        if any(cell == -1 for cell, _ in state[2]):
            return turn
    return 0


def Rate(rows, plan):
    chime = plan.get("chime", 9)
    level = Level(rows, chime)
    careless = ""
    if "x" not in plan["place"]:
        careless, _ = Solve(level, 60000, ignoreTenants=True)
        if not careless or len(careless) < plan["length"][0] * 0.6 or Replay(level, careless)[0] != "caught":
            return None
    path, states = Solve(level, plan.get("limit", 250000))
    if not path or not plan["length"][0] <= len(path) <= plan["length"][1]:
        return None
    _, trace = Replay(level, path)
    score = trace.count("push") + 1.5 * trace.count("hear") + 1.2 * min(12, Closeness(level, path))
    score += (1.5 * min(14, len(path) - len(careless)) if careless else 0) - 0.15 * len(path)
    if not careless:  # A room with a wardrobe is better the harder it is to get the tenant into it
        score += 0.6 * ShutAt(level, path) + 0.2 * len(path)
    need = plan.get("needs")
    if need:
        other, _ = Solve(Level([row.replace(need, ".") for row in rows], chime), 250000)
        gain = len(other) - len(path) if other else 20
        if gain < 4:
            return None
        score += gain * 0.5
    return score, len(path), len(careless), rows, path, trace.count("push"), trace.count("hear"), states


def Work(args):
    name, seconds, seed = args
    rng, plan = random.Random(seed), PLANS[name]
    end, found, tried = time.time() + seconds, [], 0
    while time.time() < end:
        tried += 1
        rated = Rate(Candidate(plan, rng), plan)
        if rated:
            found.append(rated)
            found = sorted(found, reverse=True)[:4]
    return found, tried


if __name__ == "__main__":
    name, seconds = sys.argv[1], float(sys.argv[2])
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    with multiprocessing.Pool(workers) as pool:
        results = pool.map(Work, [(name, seconds, random.randrange(1 << 30)) for _ in range(workers)])
    best = sorted((r for found, _ in results for r in found), reverse=True)[:4]
    print(f"== {name}: tried {sum(t for _, t in results)}")
    for score, length, careless, rows, path, shoves, heard, states in best:
        print(f"score {score:.1f} best {length} careless {careless} shoves {shoves} heard {heard} states {states}")
        for row in rows:
            print(f'    "{row}",')
        print(f'    "{path}"')
