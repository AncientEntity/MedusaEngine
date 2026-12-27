"""Settings and progress that last between runs, and the course being played right now."""
import json
import os

from engine.logging import LOG_WARNINGS, Log
from game.jellylinks.course.holes import COURSES, HOLES_PER_COURSE, CoursePar

SAVE_FILE = "config/jellylinks_save.json"

START_LIVES = 3
PEARLS_FOR_LIFE = 8
CONTINUE_PENALTY = 5

GUIDE_NAMES = ("Off", "Short", "Full")


class SaveData:
    def __init__(self):
        self.settings = {"music": 0.7, "sound": 0.8, "guide": 2, "shake": True, "fullscreen": False}
        self.ResetProgress()

    def ResetProgress(self):
        self.best = {}          # "course.hole": fewest strokes
        self.courseBest = {}    # "course": fewest strokes for the whole course
        self.finished = False
        self.seenHelp = False

    def Load(self):
        try:
            text = open(SAVE_FILE).read() if os.path.exists(SAVE_FILE) else None
            if not text:
                return
            data = json.loads(text)
            for name, default in self.settings.items():
                value = data.get("settings", {}).get(name, default)
                if isinstance(value, (int, float)):
                    self.settings[name] = type(default)(value)
            self.settings["guide"] = min(2, max(0, self.settings["guide"]))
            self.best = {str(key): int(value) for key, value in data.get("best", {}).items()}
            self.courseBest = {str(key): int(value) for key, value in data.get("courseBest", {}).items()}
            self.finished = bool(data.get("finished", False))
            self.seenHelp = bool(data.get("seenHelp", False))
        except Exception as error:
            Log(f"Couldn't read the save, starting a new one: {error}", LOG_WARNINGS)

    def Save(self):
        text = json.dumps({"settings": self.settings, "best": self.best, "courseBest": self.courseBest,
                           "finished": self.finished, "seenHelp": self.seenHelp}, indent=2)
        try:
            os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
            with open(SAVE_FILE + ".tmp", "w") as file:
                file.write(text)
            os.replace(SAVE_FILE + ".tmp", SAVE_FILE)   # So a crash can't leave half a save behind
        except Exception as error:
            Log(f"Couldn't write the save: {error}", LOG_WARNINGS)

    def BestFor(self, course, hole):
        return self.best.get(f"{course}.{hole}")

    def RecordHole(self, course, hole, strokes):
        """Returns True for a new record."""
        old = self.BestFor(course, hole)
        if old is None or strokes < old:
            self.best[f"{course}.{hole}"] = strokes
            self.Save()
            return True
        return False

    def RecordCourse(self, course, strokes):
        old = self.courseBest.get(str(course))
        isBest = old is None or strokes < old
        if isBest:
            self.courseBest[str(course)] = strokes
        if course == len(COURSES) - 1:
            self.finished = True
        self.Save()
        return isBest

    def IsCourseUnlocked(self, course):
        return course == 0 or str(course - 1) in self.courseBest

    def IsHoleUnlocked(self, course, hole):
        """Holes can be practised once they've been finished in a course run."""
        return self.BestFor(course, hole) is not None


def MedalFor(course, strokes):
    if strokes is None:
        return None
    over = strokes - CoursePar(course)
    return "gold" if over <= 0 else "silver" if over <= 4 else "bronze"


class Session:
    """The course being played. Carries over from one hole's scene to the next."""
    def __init__(self):
        self.Start(0)

    def Start(self, course, hole=0, practice=False):
        self.course = course
        self.hole = hole
        self.practice = practice
        self.lives = START_LIVES
        self.pearls = 0
        self.pearlsTaken = set()    # So losing a life doesn't let you collect the same ones again
        self.strokes = []
        self.penalty = 0

    def Total(self):
        return sum(self.strokes) + self.penalty

    def FinishHole(self, strokes):
        self.strokes.append(strokes)
        self.hole += 1

    def IsCourseFinished(self):
        return self.hole >= HOLES_PER_COURSE


save = SaveData()
session = Session()
