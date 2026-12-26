"""What each hour of the night brings. Each spawn is (seconds in, kind, count, pattern).

Patterns: "scatter" anywhere around the edge, "cluster" together, "ring" evenly all round, "sides" opposite each other.
"""
import random

HOURS = {
    1: ("CUCUMBERS", "Draw loops around them. Do not let them reach the cat.", [
        (0.5, "cucumber", 1, "scatter"), (6, "cucumber", 1, "scatter"), (10, "cucumber", 2, "cluster"),
        (15, "cucumber", 2, "sides"), (19, "cucumber", 3, "cluster"), (24, "cucumber", 3, "ring"),
        (28, "cucumber", 3, "cluster")]),
    2: ("FLEAS", "Catch many in one loop. It is worth far more.", [
        (0.5, "flea", 4, "cluster"), (6, "cucumber", 2, "scatter"), (9, "flea", 5, "cluster"),
        (15, "cucumber", 3, "ring"), (18, "flea", 5, "cluster"), (24, "flea", 4, "cluster"),
        (25, "cucumber", 2, "sides"), (30, "flea", 6, "cluster")]),
    3: ("ODD SOCKS", "They only go in pairs. Loop both at once.", [
        (0.5, "sock", 1, "scatter"), (7, "sock", 1, "scatter"), (10, "cucumber", 3, "cluster"),
        (15, "sock", 2, "sides"), (20, "flea", 6, "cluster"), (25, "sock", 1, "scatter"),
        (28, "cucumber", 4, "ring"), (32, "sock", 1, "scatter")]),
    4: ("THE SCISSORS", "They do not want the cat. They want your thread.", [
        (0.5, "scissors", 1, "scatter"), (6, "cucumber", 3, "cluster"), (11, "scissors", 1, "scatter"),
        (13, "flea", 5, "cluster"), (18, "cucumber", 4, "ring"), (22, "scissors", 2, "sides"),
        (26, "sock", 1, "scatter"), (30, "flea", 7, "cluster")]),
    5: ("THE VACUUM", "It drinks thread. Loop it five times.", [
        (0.5, "vacuum", 1, "scatter"), (9, "flea", 4, "cluster"), (18, "cucumber", 3, "cluster"),
        (27, "flea", 5, "cluster"), (36, "cucumber", 3, "ring")]),
    6: ("SPRAY BOTTLES", "Swat the drops with your needle.", [
        (0.5, "spray", 1, "scatter"), (6, "cucumber", 4, "cluster"), (11, "spray", 2, "sides"),
        (17, "flea", 7, "cluster"), (22, "spray", 1, "scatter"), (23, "sock", 2, "sides"),
        (29, "spray", 2, "scatter"), (32, "cucumber", 5, "ring")]),
    7: ("NEXT DOOR'S DOG", "Two loops each. The first one only annoys it.", [
        (0.5, "dog", 1, "scatter"), (7, "flea", 7, "cluster"), (12, "dog", 1, "scatter"), (14, "scissors", 1, "scatter"),
        (18, "cucumber", 5, "cluster"), (23, "dog", 2, "sides"), (29, "spray", 1, "scatter"),
        (30, "sock", 1, "scatter"), (34, "flea", 9, "cluster")]),
    8: ("ALL AT ONCE", "The darkest hour. Nearly there.", [
        (0.5, "flea", 9, "cluster"), (5, "spray", 1, "scatter"), (7, "sock", 2, "sides"), (11, "cucumber", 6, "ring"),
        (15, "scissors", 2, "sides"), (17, "flea", 9, "cluster"), (21, "dog", 1, "scatter"), (24, "spray", 2, "sides"),
        (28, "cucumber", 6, "cluster"), (32, "dog", 1, "scatter"), (34, "sock", 2, "sides"), (38, "flea", 10, "cluster")]),
    9: ("THE BATH", "No. Not the bath. ANYTHING BUT THE BATH.", [
        (0.5, "bath", 1, "top"), (12, "flea", 6, "cluster"), (22, "sock", 1, "scatter"), (32, "cucumber", 4, "ring"),
        (42, "flea", 8, "cluster"), (54, "scissors", 1, "scatter")]),
}

_LIE_IN_TITLES = ["FIVE MORE MINUTES", "THE BIN LORRY", "THE POSTMAN", "SCHOOL RUN", "BUILDERS", "LEAF BLOWER",
                  "DOORBELL", "SOMEONE ELSE'S ALARM", "THE GOOD CURTAINS ARE OPEN", "HOOVERING UPSTAIRS"]
_COSTS = {"cucumber": 1, "flea": 0.5, "sock": 2.2, "scissors": 2, "spray": 2.4, "dog": 3.4}


def GetHour(run):
    """(title, advice, spawns) for the hour the run is on."""
    if not run.endless:
        return HOURS[run.hour]

    title = _LIE_IN_TITLES[(run.hour - 1) % len(_LIE_IN_TITLES)]
    spawns = []
    kinds = list(_COSTS)[:2 + run.hour]
    budget, time = 6 + run.hour * 3.2, 0.5
    if run.hour % 4 == 0:
        spawns.append((0.5, "bath" if run.hour % 8 == 0 else "vacuum", 1, "top"))
        budget *= 0.6
        time = 6
    gap = max(2.2, 6.0 - run.hour * 0.25)
    while budget > 0:
        kind = random.choice(kinds)
        most = {"cucumber": 6, "flea": 10}.get(kind, 2)
        count = min(most, max(1 if most == 2 else 3, int(random.uniform(0.3, 0.7) * budget / _COSTS[kind])))
        spawns.append((time, kind, count, "cluster" if kind == "flea" else random.choice(("cluster", "sides", "ring", "scatter"))))
        budget -= count * _COSTS[kind]
        time += gap * random.uniform(0.8, 1.2)
    return title, "It keeps getting later. It keeps getting worse.", spawns
