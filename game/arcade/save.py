"""What the arcade remembers. Each game keeps its own save. A missing or damaged file means a fresh start."""
import json
import os

PATH = "config/arcade.json"


class Save:
    sound = True
    lastGame = None

    @staticmethod
    def Load():
        try:
            with open(PATH) as file:
                data = json.load(file)
            Save.sound = bool(data.get("sound", True))
            Save.lastGame = data.get("lastGame")
        except (OSError, ValueError, AttributeError):
            Save.sound, Save.lastGame = True, None

    @staticmethod
    def Write():
        try:
            os.makedirs(os.path.dirname(PATH), exist_ok=True)
            with open(PATH, "w") as file:
                json.dump({"sound": Save.sound, "lastGame": Save.lastGame}, file)
        except OSError:
            pass   # Read-only folder: play on without saving.
