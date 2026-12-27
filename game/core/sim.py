"""The rules of the house, with no engine code, so the game and the solver in game/tools share them exactly.

Everything is turn based. A state is a tuple (player, items, tenants):
    player   cell index
    items    tuple of (kind, cell, data). data is a clock's countdown, or 1 for a wardrobe with a tenant shut in it
    tenants  tuple of (cell, target). target is the cell it is walking to, or -1 when it heard nothing.
             A tenant that is shut in a wardrobe has cell -1
A cell index is y * width + x.
"""

UP, DOWN, LEFT, RIGHT, WAIT = "u", "d", "l", "r", "w"

FURNITURE, CLOCK, WARDROBE = "b", "c", "w"

PLAYING, BUMP, CAUGHT, WON = "playing", "bump", "caught", "won"

# char: (floor type, mark type, thing standing on it)
LEGEND = {
    "#": ("wall", None, None),
    " ": ("void", None, None),
    "D": ("door", None, None),
    ".": ("floor", None, None),
    "~": ("rug", None, None),
    "!": ("creak", None, None),
    "o": ("floor", "mark", None),
    "q": ("rug", "mark", None),
    "x": ("floor", "red", None),
    "P": ("floor", None, "player"),
    "T": ("floor", None, "tenant"),
    "b": ("floor", None, FURNITURE),
    "B": ("floor", "mark", FURNITURE),
    "%": ("rug", None, FURNITURE),
    "c": ("floor", None, CLOCK),
    "w": ("floor", None, WARDROBE),
}


def Canonical(state):
    """The same for two states that only differ in which chair is which"""
    return state[0], tuple(sorted(state[1])), state[2]


class Level:
    def __init__(self, rows, chime=9):
        self.width = max(len(row) for row in rows)
        self.height = len(rows)
        rows = [row.ljust(self.width) for row in rows]
        self.chime = chime
        self.floor = []
        self.marks = {}
        self.door = -1
        player, items, tenants = -1, [], []
        for y, row in enumerate(rows):
            for x, char in enumerate(row):
                floorType, mark, thing = LEGEND[char]
                cell = y * self.width + x
                self.floor.append(floorType)
                if floorType == "door":
                    self.door = cell
                if mark:
                    self.marks[cell] = mark
                if thing == "player":
                    player = cell
                elif thing == "tenant":
                    tenants.append((cell, -1))
                elif thing:
                    items.append((thing, cell, chime if thing == CLOCK else 0))
        self.start = (player, tuple(items), tuple(tenants))
        self.open = [f in ("floor", "rug", "creak") for f in self.floor]
        self.offsets = {UP: -self.width, DOWN: self.width, LEFT: -1, RIGHT: 1}
        # The order matters: it is how a tenant picks between two paths of the same length.
        self.neighbours = [[c + o for o in (-self.width, -1, 1, self.width) if self._IsOpen(c + o)] if self.open[c] else []
                           for c in range(len(self.floor))]
        self._distanceCache = {}

    def _IsOpen(self, cell):
        return 0 <= cell < len(self.open) and self.open[cell]

    def Position(self, cell):
        return cell % self.width, cell // self.width

    def MarksDone(self, items):
        furniture = {cell for kind, cell, data in items if kind != WARDROBE}
        full = {cell for kind, cell, data in items if kind == WARDROBE and data}
        return all(cell in (full if mark == "red" else furniture) for cell, mark in self.marks.items())

    # Steps to the noise for every cell a tenant could stand on. Furniture is in its way, an empty wardrobe is not.
    def _Distances(self, target, blocked):
        key = (target, blocked)
        found = self._distanceCache.get(key)
        if found is not None:
            return found
        if target in blocked:
            goals = [c for c in self.neighbours[target] if c not in blocked]
        else:
            goals = [target]
        distances = {c: 0 for c in goals}
        queue = goals
        while queue:
            following = []
            for cell in queue:
                distance = distances[cell] + 1
                for other in self.neighbours[cell]:
                    if other not in distances and other not in blocked:
                        distances[other] = distance
                        following.append(other)
            queue = following
        if len(self._distanceCache) > 200000:
            self._distanceCache.clear()
        self._distanceCache[key] = distances
        return distances

    def _Blocked(self, items):
        return frozenset(cell for kind, cell, data in items if kind != WARDROBE or data)

    # Where a tenant at cell goes next to get to target. Returns (next cell, has arrived).
    def TenantStep(self, cell, target, items):
        blocked = self._Blocked(items)
        distances = self._Distances(target, blocked)
        if cell not in distances:
            # Can't get to it, so go to the nearest place it can get to.
            reach = self._Distances(cell, blocked)
            tx, ty = target % self.width, target // self.width
            best = min(reach, key=lambda c: (abs(c % self.width - tx) + abs(c // self.width - ty), reach[c], c))
            distances = self._Distances(best, blocked)
        here = distances[cell]
        if here == 0:
            return cell, True
        for other in self.neighbours[cell]:
            if distances.get(other) == here - 1:
                return other, here == 1
        return cell, True

    # The cells a tenant will walk through if nothing else makes a noise
    def TenantPath(self, cell, target, items):
        path = []
        for _ in range(len(self.floor)):
            cell, arrived = self.TenantStep(cell, target, items)
            if path and path[-1] == cell:
                break
            path.append(cell)
            if arrived:
                break
        return path

    # Returns (new state, status, events). events is only filled in if a list is given.
    def Step(self, state, action, events=None):
        player, items, tenants = state
        noise = -1

        if action != WAIT:
            target = player + self.offsets[action]
            if target == self.door:
                if not self.MarksDone(items):
                    return state, BUMP
                if events is not None:
                    events.append(("leave", target))
                return (target, items, tenants), WON
            if not self._IsOpen(target):
                return state, BUMP
            for cell, _ in tenants:
                if cell == target:
                    return state, BUMP
            for index, (kind, cell, data) in enumerate(items):
                if cell == target:
                    beyond = target + self.offsets[action]
                    if not self._IsOpen(beyond):
                        return state, BUMP
                    for _, other, _ in items:
                        if other == beyond:
                            return state, BUMP
                    for other, _ in tenants:
                        if other == beyond:
                            return state, BUMP
                    items = items[:index] + ((kind, beyond, data),) + items[index + 1:]
                    if self.floor[beyond] != "rug":
                        noise = beyond
                    if events is not None:
                        events.append(("push", index, beyond, noise == beyond))
                    break
            player = target
            if self.floor[player] == "creak":
                if noise == -1:
                    noise = player
                if events is not None:
                    events.append(("creak", player))

        for index, (kind, cell, data) in enumerate(items):
            if kind == CLOCK:
                data -= 1
                if data == 0:
                    data = self.chime
                    noise = cell  # A chime drowns out everything else
                    if events is not None:
                        events.append(("chime", index, cell))
                items = items[:index] + ((kind, cell, data),) + items[index + 1:]

        caught = False
        if tenants:
            moved = list(tenants)
            for index, (cell, target) in enumerate(tenants):
                if cell == -1:
                    continue
                if noise != -1:
                    if target == -1 and events is not None:
                        events.append(("hear", index))
                    target = noise
                if target == -1:
                    continue
                following, arrived = self.TenantStep(cell, target, items)
                if following != cell and any(other == following for other, _ in moved):
                    following, arrived = cell, True  # Another tenant is in the way
                cell = following
                for itemIndex, (kind, itemCell, data) in enumerate(items):
                    if kind == WARDROBE and itemCell == cell and not data:
                        items = items[:itemIndex] + ((kind, itemCell, 1),) + items[itemIndex + 1:]
                        if events is not None:
                            events.append(("shut", itemIndex, index, cell))
                        cell = -1
                        break
                if cell == -1:
                    moved[index] = (-1, -1)
                    continue
                if cell == player:
                    caught = True
                if arrived:
                    target = -1
                    if events is not None:
                        events.append(("grope", index, cell))
                    if player in self.neighbours[cell]:
                        caught = True
                if caught and events is not None:
                    events.append(("caught", index))
                moved[index] = (cell, target)
                if caught:
                    break
            tenants = tuple(moved)

        return (player, items, tenants), CAUGHT if caught else PLAYING
