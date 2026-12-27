"""Breadth first solver for the rooms in game/core/levels.py, using the game's own rules.

    python game/tools/solver.py            solve every room, and replay the stored solutions
"""
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from game.core.sim import BUMP, CAUGHT, CLOCK, WON, Canonical, Level


# Cells furniture can never be pushed to a mark from, ignoring everything else
def LiveCells(level, markType):
    live = set()
    queue = deque(cell for cell, mark in level.marks.items() if mark == markType)
    live.update(queue)
    while queue:
        cell = queue.popleft()
        for offset in level.offsets.values():
            before, player = cell - offset, cell - 2 * offset
            if level._IsOpen(before) and level._IsOpen(player) and before not in live:
                live.add(before)
                queue.append(before)
    return live


def Solve(level, limit=2000000, ignoreTenants=False):
    start = level.start
    if ignoreTenants:
        start = (start[0], start[1], ())
    marks = sum(1 for mark in level.marks.values() if mark == "mark")
    furniture = sum(1 for item in start[1] if item[0] != "w")
    live = LiveCells(level, "mark")
    liveRed = LiveCells(level, "red")
    actions = "udlr" if ignoreTenants and not any(i[0] == CLOCK for i in start[1]) else "udlrw"
    seen = {Canonical(start): None}
    queue = deque([start])
    while queue:
        state = queue.popleft()
        for action in actions:
            following, status = level.Step(state, action)
            if status in (BUMP, CAUGHT):
                continue
            if status == WON:
                path = [action]
                key = Canonical(state)
                while seen[key]:
                    path.append(seen[key][1])
                    key = seen[key][0]
                return "".join(reversed(path)), len(seen)
            key = Canonical(following)
            if key in seen:
                continue
            if following[1] is not state[1]:
                if sum(1 for i in following[1] if i[0] != "w" and i[1] in live) < marks:
                    continue
                if any(i[0] == "w" and i[1] not in liveRed for i in following[1]) and liveRed:
                    continue
            seen[key] = (Canonical(state), action)
            queue.append(following)
        if len(seen) > limit:
            return None, len(seen)
    return None, -len(seen)  # Negative means proved impossible


def Replay(level, path):
    state, status, trace = level.start, "playing", []
    for action in path:
        events = []
        state, status = level.Step(state, action, events)
        trace += [event[0] for event in events]
        if status in (BUMP, CAUGHT, WON):
            break
    return status, trace


def Main():
    from game.core.levels import ROOMS
    failed = False
    for number, room in enumerate(ROOMS, 1):
        level = Level(room["map"], room.get("chime", 9))
        path, states = Solve(level)
        stored, trace = Replay(level, room["solution"])
        careless, _ = Solve(level, ignoreTenants=True)
        fate = Replay(level, careless)[0] if careless else "-"
        ok = path is not None and stored == WON and len(room["solution"]) == len(path)
        failed |= not ok
        print(f"{number:2} {room['name']:24} {'ok' if ok else 'BAD'} best {len(path or ''):3} careless {len(careless or ''):3} -> {fate:8}"
              f" shoves {trace.count('push'):2} heard {trace.count('hear'):2} states {states}")
        if not ok:
            print("   best:", path)
    sys.exit(failed)


if __name__ == "__main__":
    Main()
