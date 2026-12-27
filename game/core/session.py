"""Settings, best results and the run in progress. Kept in config/andsons.json."""
import json
from pathlib import Path

SAVE_FILE = Path("config/andsons.json")

SONS = ["Albert", "Bertram", "Cuthbert", "Desmond", "Edwin", "Fergus", "Gilbert", "Horace"]
FAMILY = [0, 1, 2, 3, 4]    # The sons
NEPHEWS = [5, 6, 7]         # Who Dad can get at short notice when there are none left
FULL_FLASK = 6
STAMPS = ("PROMPT", "UNAIDED", "ALIVE")
STAMP_PAY = 5
ROOM_PAY = 10
ROOMS_PER_FLOOR = 4

DEFAULT_SETTINGS = {"music": 7, "sound": 8, "shake": True, "frights": True, "gentle": False, "allRooms": False}


class Run:
    """One night's work"""
    def __init__(self, room=0, overtime=False):
        self.room = room
        self.overtime = overtime        # A single room picked from the job list
        self.sons = FAMILY[:]           # Everyone who can still work. The first is in the house now
        self.lost = []
        self.tea = FULL_FLASK
        self.pay = 0
        self.stamps = {}                # room number (as text) -> list of 3 booleans
        self.nephews = False
        self.checkpoint = None          # What to go back to if everybody is lost
        self.SetCheckpoint()

    def SetCheckpoint(self):
        self.checkpoint = {"room": self.room, "pay": self.pay, "stamps": {k: v[:] for k, v in self.stamps.items()}}

    def BackToCheckpoint(self):
        self.room = self.checkpoint["room"]
        self.pay = self.checkpoint["pay"]
        self.stamps = {k: v[:] for k, v in self.checkpoint["stamps"].items()}
        self.sons = NEPHEWS[:]
        self.nephews = True
        self.tea = FULL_FLASK

    def ToDict(self):
        return dict(self.__dict__)

    @staticmethod
    def FromDict(data):
        run = Run()
        run.__dict__.update({key: data[key] for key in run.__dict__ if key in data})
        return run


class Session:
    def __init__(self):
        self.settings = dict(DEFAULT_SETTINGS)
        self.reached = 0                # Furthest room seen
        self.bestStamps = {}
        self.bestPay = 0
        self.bestSons = -1
        self.saved = None               # The run that "Continue" picks up
        self.run = Run()
        self.story = "intro"            # Which pages StoryScene shows
        self.menuPage = "main"
        self.Load()

    def Load(self):
        try:
            data = json.loads(SAVE_FILE.read_text())
            for key, default in DEFAULT_SETTINGS.items():
                value = data.get("settings", {}).get(key, default)
                if type(value) is type(default):
                    self.settings[key] = value
            self.reached = int(data.get("reached", 0))
            self.bestStamps = dict(data.get("bestStamps", {}))
            self.bestPay = int(data.get("bestPay", 0))
            self.bestSons = int(data.get("bestSons", -1))
            self.saved = data.get("saved")
        except (OSError, ValueError, TypeError, AttributeError):
            pass  # No save yet, or a damaged one: start fresh

    def Save(self):
        data = {"settings": self.settings, "reached": self.reached, "bestStamps": self.bestStamps,
                "bestPay": self.bestPay, "bestSons": self.bestSons, "saved": self.saved}
        try:
            SAVE_FILE.parent.mkdir(parents=True, exist_ok=True)
            SAVE_FILE.write_text(json.dumps(data, indent=1))
        except OSError:
            pass  # Nothing worth stopping the game for

    def SaveRun(self):
        if not self.run.overtime:
            self.saved = self.run.ToDict()
        self.Save()

    def RecordStamps(self, room, stamps):
        best = self.bestStamps.get(str(room), [False] * 3)
        self.bestStamps[str(room)] = [a or b for a, b in zip(best, stamps)]


session = Session()
