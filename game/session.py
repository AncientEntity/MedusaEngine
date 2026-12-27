"""What outlives a scene: settings, progress, and which hole is being played. Saved to config/, which git ignores."""
import json
from pathlib import Path

from engine.logging import Log, LOG_WARNINGS
from game.holes import HOLES

SAVE_FILE = Path("config/roughcountry.json")

# name, rival's dew, rival's thinking time, rival's aim error, how much of the aiming line you see
HANDICAPS = [("Novice", 0.75, 1.35, 1.35, 1.0), ("Club", 1.0, 1.0, 1.0, 0.7), ("Pro", 1.3, 0.75, 0.7, 0.4)]

settings = {"music": 7, "sound": 8, "shake": True, "fullscreen": False, "handicap": 1}
records = {}            # Hole key to {"stars", "strokes", "time"}
holeIndex = 0
tutorialDone = False
fullscreenApplied = False   # Whether the saved choice has been acted on since the game started


def Load():
    global tutorialDone
    try:
        data = json.loads(SAVE_FILE.read_text())
        for key, value in data.get("settings", {}).items():
            if key in settings and type(value) is type(settings[key]):
                settings[key] = value
        settings["handicap"] = min(max(settings["handicap"], 0), len(HANDICAPS) - 1)
        for hole in HOLES:
            record = data.get("records", {}).get(hole.key)
            if record:
                records[hole.key] = {"stars": int(record["stars"]), "strokes": int(record["strokes"]), "time": float(record["time"])}
        tutorialDone = bool(data.get("tutorialDone", False))
    except FileNotFoundError:
        pass
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as error:
        Log(f"Could not read {SAVE_FILE}, starting fresh: {error}", LOG_WARNINGS)

def Save():
    try:
        SAVE_FILE.parent.mkdir(parents=True, exist_ok=True)
        SAVE_FILE.write_text(json.dumps({"settings": settings, "records": records, "tutorialDone": tutorialDone}))
    except OSError as error:
        Log(f"Could not save {SAVE_FILE}: {error}", LOG_WARNINGS)

def Hole():
    return HOLES[holeIndex]

def Handicap():
    return HANDICAPS[settings["handicap"]]

def IsUnlocked(index):
    return index == 0 or HOLES[index - 1].key in records

def TotalStars():
    return sum(record["stars"] for record in records.values())

def ScoreName(strokes, par):        # As golfers say it
    names = {-3: "Albatross", -2: "Eagle", -1: "Birdie", 0: "Par", 1: "Bogey", 2: "Double bogey", 3: "Triple bogey"}
    difference = strokes - par
    if difference < -3:
        return "Condor"
    return names.get(difference, f"{difference} over par")

def Record(hole, stars, strokes, time):
    """Keeps the best of each. Returns True if the stroke count is a new best."""
    old = records.get(hole.key)
    best = old is None or strokes < old["strokes"]
    records[hole.key] = {"stars": max(stars, old["stars"] if old else 0), "strokes": min(strokes, old["strokes"] if old else strokes),
                         "time": min(time, old["time"] if old else time)}
    Save()
    return best
