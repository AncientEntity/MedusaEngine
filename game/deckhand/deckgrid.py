"""A grid of small tiles for picking a fish out of the deck, or looking through the fish log."""
import pygame

from game.deckhand import gfx
from game.deckhand.cards import KIND_COLORS
from game.deckhand.cardview import FishImage
from game.deckhand.constants import *

TILE_W, TILE_H = 88, 25


def DrawTile(target, rect, card, focused, disabled=False, known=True):
    dark, light = KIND_COLORS[card.species.kind]
    gfx.Box(target, rect, dark if not disabled and known else INK, YELLOW if focused else (light if not disabled else SLATE), shadow=False)
    x, y, w, h = rect
    image = FishImage(card.id, 30, style=None if known else "shade")
    target.set_clip((x + 3, y + 3, 30, h - 6))
    target.blit(image, (x + 18 - image.get_width() // 2, y + h // 2 - image.get_height() // 2))
    target.set_clip(None)
    name = card.species.name if known else "???"
    if gfx.TextWidth(name) > w - 38:
        name = name.split(" ")[-1]
    gfx.Text(target, name, x + 36, y + 9, GREY if disabled or not known else (LIME if card.up else CREAM), shadow=INK)


def GridRects(count, columns=5, top=62, gapX=2, gapY=2):
    total = columns * TILE_W + (columns - 1) * gapX
    x0 = (VIEW_W - total) // 2
    return [pygame.Rect(x0 + (i % columns) * (TILE_W + gapX), top + (i // columns) * (TILE_H + gapY), TILE_W, TILE_H) for i in range(count)]
