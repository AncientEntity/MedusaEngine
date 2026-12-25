"""The three levels: their paths, tempo, backing music and waves."""
import random


class Movement:
    def __init__(self, numeral, title, tempo, paths, ink, instruments, chords, waves, keepRow):
        self.numeral = numeral
        self.title = title
        self.tempo = tempo              # Beats per minute
        self.paths = [ExpandPath(path) for path in paths]
        self.ink = ink
        self.instruments = instruments
        self.chords = chords            # One for each time the playhead goes round
        self.waves = waves              # Lists of (kind, count, steps between each, steps before the first, path)
        self.keepRow = keepRow
        self.pathCells = {cell for path in self.paths for cell in path}


def ExpandPath(corners):
    """Turns a list of corners into every cell between them, including one off each end of the staff."""
    cells = [corners[0]]
    for column, row in corners[1:]:
        while cells[-1] != (column, row):
            x, y = cells[-1]
            cells.append((x + (column > x) - (column < x), y + (row > y) - (row < y)))
    return cells


MOVEMENTS = [
    Movement("I", "Andante", 88,
             [[(16, 2), (10, 2), (10, 6), (5, 6), (5, 2), (1, 2), (1, 4), (-1, 4)]],
             170, ["harp", "drum", "bell"], ["C", "Am", "F", "G"], [
        [("quarter", 5, 12, 0, 0)],
        [("quarter", 6, 8, 0, 0), ("eighth", 5, 6, 48, 0)],
        [("half", 3, 16, 0, 0), ("eighth", 10, 4, 24, 0)],
        [("quarter", 12, 4, 0, 0), ("half", 4, 12, 24, 0)],
        [("eighth", 14, 4, 0, 0), ("half", 5, 12, 32, 0), ("quarter", 10, 4, 72, 0)],
        [("whole", 1, 16, 0, 0), ("quarter", 12, 8, 16, 0), ("eighth", 14, 4, 80, 0)],
    ], 4),
    Movement("II", "Allegro", 98,
             [[(16, 7), (12, 7), (12, 1), (8, 1), (8, 7), (4, 7), (4, 2), (1, 2), (1, 4), (-1, 4)]],
             200, ["harp", "drum", "bell", "horn"], ["Am", "F", "C", "G"], [
        [("quarter", 10, 6, 0, 0), ("eighth", 8, 4, 32, 0)],
        [("syncopated", 6, 8, 0, 0), ("quarter", 8, 6, 32, 0)],
        [("half", 6, 12, 0, 0), ("eighth", 16, 3, 32, 0)],
        [("tacet", 3, 24, 0, 0), ("quarter", 14, 4, 8, 0), ("syncopated", 6, 6, 48, 0)],
        [("whole", 2, 32, 0, 0), ("syncopated", 10, 6, 16, 0), ("eighth", 16, 3, 64, 0)],
        [("half", 10, 8, 0, 0), ("tacet", 4, 16, 16, 0), ("quarter", 16, 4, 40, 0)],
        [("fermata", 1, 16, 0, 0), ("quarter", 16, 8, 16, 0), ("eighth", 20, 4, 96, 0), ("half", 5, 16, 64, 0)],
    ], 4),
    Movement("III", "Presto", 108,
             [[(16, 1), (11, 1), (11, 4), (7, 4), (7, 1), (3, 1), (3, 7), (1, 7), (1, 4), (-1, 4)],
              [(16, 7), (11, 7), (11, 4), (7, 4), (7, 1), (3, 1), (3, 7), (1, 7), (1, 4), (-1, 4)]],
             360, ["harp", "drum", "bell", "horn", "fork"], ["Am", "G", "F", "Em"], [
        [("quarter", 10, 6, 0, 0), ("quarter", 10, 6, 0, 1)],
        [("half", 5, 12, 0, 0), ("eighth", 18, 3, 0, 1)],
        [("syncopated", 9, 6, 0, 0), ("tacet", 4, 16, 0, 1), ("quarter", 10, 4, 48, 1)],
        [("whole", 2, 32, 0, 0), ("whole", 2, 32, 16, 1), ("eighth", 24, 3, 32, 0)],
        [("syncopated", 14, 4, 0, 0), ("half", 9, 8, 0, 1), ("tacet", 4, 12, 40, 0)],
        [("fermata", 1, 16, 0, 0), ("quarter", 24, 4, 16, 1), ("whole", 2, 32, 32, 1)],
        [("half", 12, 8, 0, 0), ("syncopated", 16, 4, 0, 1), ("eighth", 30, 2, 64, 0), ("tacet", 5, 12, 64, 1)],
        [("pause", 1, 16, 0, 0), ("quarter", 24, 8, 32, 1), ("syncopated", 14, 8, 96, 0), ("half", 10, 16, 96, 1),
         ("eighth", 30, 4, 224, 0)],
    ], 4),
]


def EndlessWave(index):
    """Da Capo: movement III's rests, for as long as you can keep going."""
    chance = random.Random(index * 977 + 5)
    budget = 260 + index * 130 + index * index * 24
    worth = {"eighth": 12, "quarter": 24, "syncopated": 38, "tacet": 60, "half": 75, "whole": 290}
    wave = []
    kinds = ["quarter", "eighth", "half", "syncopated", "tacet", "whole"][:3 + index // 2]
    groups = min(4, 2 + index // 3)
    for i in range(groups):
        kind = chance.choice(kinds)
        count = max(1, min(40, int(budget / groups / worth[kind])))
        gap = {"eighth": 3, "whole": 24, "half": 10}.get(kind, 5)
        wave.append((kind, count, max(2, gap - index // 5), i * 24, i % 2))
    if index % 5 == 4 and index > 5:
        wave.append(("fermata", index // 10 + 1 if index > 15 else 1, 48, 16, chance.randint(0, 1)))
    return wave


def EndlessHealth(index):
    late = max(0, index - 10)  # By now the page is full, so nothing gentler would ever end it
    return (1 + 0.06 * index + 0.018 * index * index) * 1.22 ** late
