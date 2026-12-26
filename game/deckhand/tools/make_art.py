"""Generates every image in game/deckhand/art. Needs numpy and Pillow: python game/deckhand/tools/make_art.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_fish, make_font, make_monsters, make_world

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art")
for folder in ("fish", "monsters"):
    os.makedirs(os.path.join(ART, folder), exist_ok=True)
make_font.Make(ART)
make_fish.Make(os.path.join(ART, "fish"))
make_monsters.Make(os.path.join(ART, "monsters"))
make_world.Make(ART)
