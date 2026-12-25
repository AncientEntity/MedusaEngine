"""What carries over between scenes: which case is next, and the state of a Night Shift."""
import random


class Session:
    caseIndex = 0      # Campaign case, or None during a Night Shift
    night = None       # {"level", "laps", "score", "seed"}
    menuPage = None    # Page the menu opens on
    fixedSeed = None   # Tests set this to replay the same shift

    @staticmethod
    def StartCampaign(index):
        Session.caseIndex, Session.night = index, None

    @staticmethod
    def StartNight():
        seed = Session.fixedSeed if Session.fixedSeed is not None else random.randrange(1 << 30)
        Session.caseIndex = None
        Session.night = {"level": 0, "laps": 3, "score": 0, "seed": seed}
