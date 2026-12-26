"""Port Medusa: the one city every case is played in. Pure data and graph search, shared by the game and the art tools."""
import heapq
import math

WORLD_W, WORLD_H = 3840, 2880
CELL = 8  # Size of one collision/surface cell in the city mask.

# Surfaces stored in game/deadheat/art/city_mask.png
S_ROAD, S_PAVE, S_GRASS, S_MUD, S_CINDER, S_MARKET, S_DRAIN, S_RAMP, S_JUMP = 0, 1, 2, 3, 4, 5, 6, 7, 8
S_WATER, S_BUILDING, S_WALL, S_BRIDGE = 20, 21, 22, 9
FIRST_SOLID = 20

NODES = {
    "A1": (230, 230), "A2": (860, 200), "A3": (1500, 240), "A4": (2140, 200), "A5": (2840, 250), "A6": (3600, 230),
    "B1": (210, 660), "B2": (870, 640), "B3": (1470, 670), "B4": (2110, 640), "B5": (2820, 690), "B6": (3600, 670),
    "C1": (230, 1140), "C2": (880, 1130), "C3": (1500, 1140), "C4": (2120, 1130), "C5": (2840, 1140), "C6": (3600, 1130),
    "D1": (220, 1720), "D2": (880, 1710), "D3": (1500, 1740), "D4": (2120, 1710), "D5": (2840, 1730), "D6": (3600, 1710),
    "E1": (240, 2220), "E2": (860, 2200), "E3": (1500, 2230), "E4": (2130, 2200), "E5": (2850, 2230), "E6": (3600, 2210),
    "F1": (220, 2660), "F2": (870, 2640), "F3": (1480, 2670), "F4": (2140, 2640), "F5": (2830, 2660), "F6": (3590, 2650),
}

MAJOR, MINOR = 120, 88

# (node, node, width, street name)
ROADS = [
    ("A1", "A2", MINOR, "Observatory Hill"), ("A2", "A3", MINOR, "Aria Street"), ("A3", "A4", MAJOR, "Gala Avenue"),
    ("A4", "A5", MAJOR, "Gala Avenue"), ("A5", "A6", MINOR, "Station Approach"),
    ("B1", "B2", MAJOR, "Astor Row"), ("B2", "B3", MAJOR, "Astor Row"), ("B3", "B4", MAJOR, "Roulette Row"),
    ("B4", "B5", MINOR, "Dice Street"),
    ("C1", "C2", MINOR, "North Quay"), ("C2", "C3", MAJOR, "North Quay"), ("C3", "C4", MAJOR, "North Quay"),
    ("C4", "C5", MAJOR, "North Quay"), ("C5", "C6", MINOR, "Furnace Lane"),
    ("D1", "D2", MINOR, "South Quay"), ("D2", "D3", MAJOR, "South Quay"), ("D3", "D4", MAJOR, "South Quay"),
    ("D4", "D5", MAJOR, "South Quay"), ("D5", "D6", MAJOR, "Precinct Road"),
    ("E1", "E2", MINOR, "Velvet Street"), ("E2", "E3", MAJOR, "Velvet Street"), ("E3", "E4", MAJOR, "Velvet Street"),
    ("E4", "E5", MAJOR, "Mercy Road"),
    ("F1", "F2", MINOR, "Yew Lane"), ("F2", "F3", MINOR, "Yew Lane"), ("F3", "F4", MINOR, "Mercy Lane"),
    ("F4", "F5", MINOR, "Vintner Street"), ("F5", "F6", MAJOR, "Dock Road"),
    ("A1", "B1", MINOR, "Hill Street"), ("A2", "B2", MINOR, "Comet Street"), ("A3", "B3", MAJOR, "Opera Mile"),
    ("A4", "B4", MINOR, "Chip Street"), ("A5", "B5", MAJOR, "Eastern Way"), ("A6", "B6", MINOR, "Platform Street"),
    ("B3", "C3", MAJOR, "Opera Mile"), ("B4", "C4", MINOR, "Museum Street"), ("B5", "C5", MAJOR, "Eastern Way"),
    ("D1", "E1", MINOR, "Cannery Row"), ("D4", "E4", MAJOR, "Mercy Road"), ("D5", "E5", MAJOR, "Eastern Way"),
    ("E1", "F1", MINOR, "Cannery Row"), ("E2", "F2", MINOR, "Yew Street"), ("E3", "F3", MINOR, "Trumpet Street"),
    ("E4", "F4", MINOR, "Mercy Road"), ("E5", "F5", MAJOR, "Eastern Way"), ("E6", "F6", MINOR, "Crane Street"),
    ("C2", "D2", MAJOR, "Swan Bridge"), ("C5", "D5", MAJOR, "Iron Bridge"),
]

RIVER = (0, 1290, WORLD_W, 240)  # x, y, w, h

# The five ways across town that are not on any street map. Each leaves its own kind of dirt on a car.
SHORTCUTS = {
    "PARK": {"name": "PARK TRACK", "dirt": "MUD", "path": [(300, 700), (420, 800), (560, 850), (700, 950), (866, 1052)],
             "ends": ("B1", "C2"), "surface": S_MUD, "width": 64, "icon": (560, 860)},
    "YARD": {"name": "RAIL YARD", "dirt": "CINDERS", "path": [(3600, 720), (3560, 800), (3620, 940), (3600, 1080)],
             "ends": ("B6", "C6"), "surface": S_CINDER, "width": 96, "icon": (3590, 890)},
    "MARKET": {"name": "FISH MARKET", "dirt": "FISH SCALES", "path": [(1500, 1790), (1500, 1960), (1500, 2170)],
               "ends": ("D3", "E3"), "surface": S_MARKET, "width": 76, "icon": (1500, 1960)},
    "JUMP": {"name": "BROKEN BRIDGE", "dirt": "BENT AXLE", "path": [(2120, 1190), (2120, 1640)],
             "ends": ("C4", "D4"), "surface": S_ROAD, "width": 96, "icon": (2120, 1410)},
    "DRAIN": {"name": "STORM DRAIN", "dirt": "GREEN SLIME", "path": [(3600, 1770), (3600, 1950), (3600, 2150)],
              "ends": ("D6", "E6"), "surface": S_DRAIN, "width": 80, "icon": (3600, 1960)},
}

# Long solid structures that make those shortcuts worth knowing. x, y, w, h, height, style
WALLS = [
    (0, 1920, 160, 48, 0.10, "viaduct"), (296, 1920, 1160, 48, 0.10, "viaduct"), (1544, 1920, 504, 48, 0.10, "viaduct"),
    (2920, 1920, 632, 48, 0.10, "viaduct"), (3648, 1920, 192, 48, 0.10, "viaduct"),
    (3216, 328, 32, 472, 0.08, "viaduct"), (3216, 1968, 32, 608, 0.08, "viaduct"),
]
FENCES = [  # x, y, w, h : low solid fences around the park and yard
    (0, 752, 320, 8), (448, 752, 952, 8), (0, 1032, 768, 8), (928, 1032, 472, 8), (1392, 752, 8, 288),
    (2920, 792, 616, 8), (3656, 792, 184, 8), (2920, 1032, 616, 8), (3664, 1032, 176, 8), (2920, 792, 8, 248),
]
PARK = (0, 756, 1396, 280)
YARD = (2924, 796, 916, 240)

# Places people claim to have been. node -> (name, short name, side of the junction its building stands on, neon colour)
PLACES = {
    "A1": ("THE OBSERVATORY", "OBSERVATORY", (1, 1), "cyan"),
    "A3": ("THE OPERA HOUSE", "OPERA", (1, 1), "red"),
    "A4": ("RADIO KPM", "RADIO KPM", (1, 1), "cyan"),
    "A5": ("THE AERODROME", "AERODROME", (-1, 1), "cyan"),
    "B1": ("HOTEL ASTOR", "HOTEL ASTOR", (1, -1), "amber"),
    "B4": ("THE CASINO", "CASINO", (1, 1), "red"),
    "B6": ("GRAND STATION", "STATION", (-1, -1), "amber"),
    "C1": ("THE BOATHOUSE", "BOATHOUSE", (1, 1), "cyan"),
    "C4": ("THE MUSEUM", "MUSEUM", (1, -1), "amber"),
    "C6": ("THE FOUNDRY", "FOUNDRY", (-1, 1), "red"),
    "D1": ("THE CANNERY", "CANNERY", (1, 1), "cyan"),
    "D3": ("ST. ELMO'S CHAPEL", "CHAPEL", (1, 1), "amber"),
    "D4": ("MERCHANTS BANK", "BANK", (1, 1), "amber"),
    "D6": ("POLICE HQ", "POLICE HQ", (-1, 1), "cyan"),
    "E3": ("THE VELVET CLUB", "VELVET CLUB", (1, 1), "red"),
    "E6": ("PIER NINE", "PIER NINE", (-1, 1), "cyan"),
    "F1": ("THE CEMETERY", "CEMETERY", (1, -1), "cyan"),
    "F4": ("MERCY HOSPITAL", "HOSPITAL", (1, -1), "red"),
    "F5": ("THE WINERY", "WINERY", (-1, -1), "amber"),
}


def _BuildGraph():
    graph = {n: {} for n in NODES}
    for a, b, width, name in ROADS:
        d = math.dist(NODES[a], NODES[b])
        graph[a][b] = (d, None, width)
        graph[b][a] = (d, None, width)
    for key, cut in SHORTCUTS.items():
        a, b = cut["ends"]
        pts = [NODES[a]] + cut["path"] + [NODES[b]]
        d = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        graph[a][b] = (d, key, cut["width"])
        graph[b][a] = (d, key, cut["width"])
    return graph


GRAPH = _BuildGraph()


def EdgePoints(a, b):
    """World points from node a (excluded) to node b (included)."""
    key = GRAPH[a][b][1]
    if key is None:
        return [NODES[b]]
    path = SHORTCUTS[key]["path"]
    return (list(path) if SHORTCUTS[key]["ends"][0] == a else list(reversed(path))) + [NODES[b]]


def FindRoute(start, end, shortcuts=(), closed=()):
    """Shortest list of nodes. shortcuts: keys allowed. closed: road names that can't be used. Returns (nodes, length)."""
    streets = {frozenset((a, b)): name for a, b, _, name in ROADS}
    queue = [(0, start, [start])]
    seen = set()
    while queue:
        dist, node, path = heapq.heappop(queue)
        if node == end:
            return path, dist
        if node in seen:
            continue
        seen.add(node)
        for other, (d, key, _) in GRAPH[node].items():
            if other in seen or (key is not None and key not in shortcuts) or streets.get(frozenset((node, other))) in closed:
                continue
            heapq.heappush(queue, (dist + d, other, path + [other]))
    return None, float("inf")


def RoutePoints(nodes):
    points = [NODES[nodes[0]]]
    for a, b in zip(nodes, nodes[1:]):
        points += EdgePoints(a, b)
    return points


def NearestNode(pos):
    return min(NODES, key=lambda n: (NODES[n][0] - pos[0]) ** 2 + (NODES[n][1] - pos[1]) ** 2)
