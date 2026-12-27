"""What's in the arcade. To add a game: put it in game/<key>/ with a bulletgame.py, list it here, and record a clip for its
screen with game/arcade/tools/make_clips.py, then run make_art.py. The room grows to fit."""
from game.arcade.settings import CABINET_W, MARGIN, SPACING, VIEW_W


# Written out as imports so cx_Freeze finds the games when building for Windows. They must stay inside functions: a game is
# only imported when it's opened.
def _Flipcrawl():
    from game.flipcrawl.bulletgame import BulletGame
    return BulletGame


def _Deckhand():
    from game.deckhand.bulletgame import BulletGame
    return BulletGame


def _HushPuppies():
    from game.hushpuppies.bulletgame import BulletGame
    return BulletGame


def _TillDeath():
    from game.tilldeath.bulletgame import BulletGame
    return BulletGame


def _DeadHeat():
    from game.deadheat.bulletgame import BulletGame
    return BulletGame


def _LeadThemHome():
    from game.leadthemhome.bulletgame import BulletGame
    return BulletGame


def _KeepTime():
    from game.keeptime.bulletgame import BulletGame
    return BulletGame


def _TinyFactory():
    from game.tinyfactory.bulletgame import BulletGame
    return BulletGame


def _JellyLinks():
    from game.jellylinks.bulletgame import BulletGame
    return BulletGame


def _NoiseComplaint():
    from game.noisecomplaint.bulletgame import BulletGame
    return BulletGame


def _Undermost():
    from game.undermost.bulletgame import BulletGame
    return BulletGame


class Entry:
    def __init__(self, key, load, title, genres, pitch, color):
        self.key = key         # Folder in game/, and the name of its clip in game/arcade/art
        self.load = load       # Imports the game and returns its Game class
        self.title = title
        self.genres = genres
        self.pitch = pitch
        self.color = color     # Of its cabinet and neon


CATALOG = [
    Entry("flipcrawl", _Flipcrawl, "Flipcrawl", "Pinball + Roguelike", "You are the ball. Monsters only move when you flip.", (242, 176, 52)),
    Entry("deckhand", _Deckhand, "Deckhand", "Fishing + Deckbuilder", "Your deck is alive. Fish for your hand.", (54, 190, 186)),
    Entry("hushpuppies", _HushPuppies, "Hush Puppies", "Stealth + Cooking", "Cook a midnight feast. Don't let the dogs smell it.", (146, 122, 236)),
    Entry("tilldeath", _TillDeath, "Till Death", "Platformer + Farming", "Your crops only grow when you die.", (140, 200, 82)),
    Entry("deadheat", _DeadHeat, "Dead Heat", "Racing + Detective", "Every alibi is a lap time. Break it.", (238, 88, 84)),
    Entry("leadthemhome", _LeadThemHome, "Lead Them Home", "Lighthouse + Horror", "Ships follow your light. So does everything else.", (228, 214, 166)),
    Entry("keeptime", _KeepTime, "Keep Time", "Music + Tower Defense", "Your melody is your defence. Write it well.", (236, 122, 180)),
    Entry("tinyfactory", _TinyFactory, "Tiny Factory", "Factory + Survival", "Lay belts and fill orders before a generator jams.", (92, 150, 240)),
    Entry("jellylinks", _JellyLinks, "Jelly Links", "Mini Golf + Critters", "Putt into every critter. The last one is the hole.", (92, 220, 214)),
    Entry("noisecomplaint", _NoiseComplaint, "Noise Complaint", "Rhythm + Fighting", "It's 3 AM. Beat your neighbours, on the beat.", (255, 150, 70)),
    Entry("undermost", _Undermost, "Undermost", "Mining + City Builder", "The magma is rising. Dig up, and bring the town.", (222, 104, 60)),
]

ROOM_W = max(VIEW_W, MARGIN * 2 + CABINET_W + SPACING * (len(CATALOG) - 1))
