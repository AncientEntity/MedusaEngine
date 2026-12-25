"""Monsters and what they do. Each move is a list of actions, shown to the player the turn before it happens.
   ("atk", damage) or ("atk", damage, times)      ("shell", n) blocks damage until its next turn
   ("fury", n) all its hits get stronger           ("snip", n) lose casts next turn
   ("steal", 1) takes a fish from your hand for the rest of the fight
   ("ink", 1) ("current", 1) ("jelly", n) ("hunter", n) change your water next turn
   ("junk", n) puts old boots in your water for this fight"""


class Monster:
    def __init__(self, name, hp, moves, intro, rage=None, y=0):
        self.name, self.hp, self.moves, self.intro = name, hp, moves, intro
        self.rage = rage        # Moves used once below half health
        self.y = y


MONSTERS = {
    "gull": Monster("Admiral Gull", 38, [
        [("atk", 6)], [("atk", 4, 2)], [("steal", 1), ("atk", 4)], [("atk", 10)]],
        "He outranks you."),
    "crab": Monster("Old Pinch", 66, [
        [("shell", 9), ("atk", 5)], [("snip", 1), ("atk", 6)], [("atk", 13)]],
        "Fifty years of grudges."),
    "jelly": Monster("Queen Bell", 62, [
        [("jelly", 3), ("atk", 6)], [("atk", 11)], [("jelly", 4), ("atk", 3, 3)]],
        "Do not touch the court."),
    "squid": Monster("Baron Blot", 70, [
        [("ink", 1), ("atk", 6)], [("atk", 4, 3)], [("ink", 1), ("shell", 8)], [("atk", 14)]],
        "He'd like a word. In writing."),
    "barge": Monster("Flotsam Jim", 74, [
        [("junk", 2), ("shell", 6)], [("atk", 11)], [("junk", 1), ("atk", 8)], [("atk", 5, 3)]],
        "Someone's rubbish. Now yours."),
    "gnash": Monster("Gnash", 150, [
        [("hunter", 1), ("atk", 10)], [("atk", 18)], [("hunter", 1), ("atk", 5, 3)], [("fury", 2), ("shell", 12)]],
        "His pups steal fish off your hook."),
    "angler": Monster("Mother Lantern", 160, [
        [("ink", 1), ("atk", 10)], [("atk", 18)], [("steal", 1), ("ink", 1), ("shell", 14)], [("atk", 9, 2)]],
        "Follow the light. Go on."),
    "churn": Monster("The Churn", 165, [
        [("current", 1), ("atk", 11)], [("atk", 6, 3)], [("current", 1), ("junk", 2), ("shell", 10)], [("atk", 20)]],
        "It never learned to swim. It learned to spin."),
    "leviathan": Monster("LEVIATHAN", 320, [
        [("current", 1), ("atk", 12)], [("ink", 1), ("junk", 2), ("shell", 14)], [("atk", 21)], [("jelly", 3), ("atk", 6, 3)]],
        "This is its water. It always was.",
        rage=[[("fury", 2), ("hunter", 2), ("shell", 12)], [("atk", 9, 3)], [("ink", 1), ("jelly", 3), ("atk", 15)], [("current", 1), ("hunter", 1), ("atk", 25)]]),
}

# The seven fights of a run: who can appear, how much tougher they are than listed, the backdrop, and what you win.
FIGHTS = [
    dict(pool=["gull"], hp=1, atk=0, zone="dusk", prizes=["fish", "dock"]),
    dict(pool=["crab", "jelly"], hp=1, atk=1, zone="dusk", prizes=["fish", "tackle", "dock"]),
    dict(pool=["squid", "barge"], hp=1.15, atk=2, zone="dusk", prizes=["fish", "dock"]),
    dict(pool=["gnash"], hp=1, atk=0, zone="night", boss=True, prizes=["rare", "tackle", "dock"]),
    dict(pool=["angler", "churn"], hp=1, atk=0, zone="night", prizes=["fish", "dock"]),
    dict(pool=["crab", "jelly", "squid", "barge", "angler", "churn"], hp=1.2, atk=2, zone="night", prizes=["rare", "tackle", "dock"]),
    dict(pool=["leviathan"], hp=1, atk=0, zone="storm", boss=True, prizes=[]),
]
EARLY = ("crab", "jelly", "squid", "barge")     # These get a bigger health boost when met late.

HAZARD_TEXT = {
    "ink": "{ink} INK: the water goes dark. Only your hook glows.",
    "current": "{current} CURRENT: it drags your hook sideways.",
    "jelly": "{jelly} STINGERS cut your line. Steer around them.",
    "hunter": "{hunter} HUNTERS steal your catch, unless a HUGE fish eats them!",
    "junk": "{junk} BOOTS waste a cast. Catfish eat them.",
    "snip": "{snip} SNIP: one cast fewer this turn.",
    "steal": "{steal} STOLEN! You get it back after the fight.",
}
