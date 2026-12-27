"""The pages of How to play. Each is draw(surface, top), on a sheet 300 wide in the middle of the screen."""
from game.core.ghostart import GhostFrame, Icon
from game.core.gfx import *

LEFT, WIDTH = 182, 276


def _Para(surface, text, y, x=LEFT, width=WIDTH):
    return TextBlock(surface, text, x, y, width) + 4


def Words(surface, top):
    surface.blit(GhostFrame("plain", "bonnet", "calm", 0), (LEFT, top))
    _Para(surface, "Ghosts come to your print shop for a last word. Read what they say, then type the word that fits.", top + 10, LEFT + 58, WIDTH - 58)
    x = LEFT + 40
    for i, char in enumerate("LATE"):
        Sort(surface, char, x + i * 18, top + 62)
    Text(surface, "PAYS 2 FOR 1", x + 84, top + 68, RED_DARK, "big")
    y = _Para(surface, "The TRUE word pays double, but any word on the card is a sale. Each word starts with a different letter, "
                       "so your first key picks it.", top + 92)
    x = KeyCap(surface, "BACKSPACE", LEFT, y)
    Text(surface, "puts a half-set word back.", x + 5, y + 3)


def Letters(surface, top):
    for i, (char, amount) in enumerate((("E", 0), ("T", 2), ("A", 7))):
        Sort(surface, char, LEFT + i * 24, top + 4, face=LEAD_LIGHT if amount else (120, 84, 92))
        Text(surface, str(amount), LEFT + 8 + i * 24, top + 27, RED if amount < 3 else PAPER_INK, align=0.5)
    y = _Para(surface, "Every letter you type is a piece of metal from your case, and the guest takes it away. "
                       "Run out of E and you cannot type E.", top + 2, LEFT + 84, WIDTH - 84)
    y = max(y, top + 48)
    x = KeyCap(surface, "TAB", LEFT, y)
    y = _Para(surface, "then a letter casts 3 more on the spot, at double price. You can even owe a little.", y + 3, x + 6, LEFT + WIDTH - x - 6)
    y = _Para(surface, "Press a wrong key and that sort drops on the floor. Speed earns small tips. Clean typing earns much more.", y + 2)


def Shop(surface, top):
    surface.blit(Icon("candle"), (LEFT, top + 2))
    y = _Para(surface, "A guest who leaves unserved blows out a candle. Lose all five and you close for good. "
                       "Every 4th true word relights one.", top + 2, LEFT + 28, WIDTH - 28)
    surface.blit(Icon("cat"), (LEFT, y + 2))
    y = _Para(surface, "By day, buy sorts and improve the shop. Rent is due after every night, so keep some money back.", y + 4, LEFT + 28, WIDTH - 28)
    y = _Para(surface, "Guests learn your typing speed and wait to match, so slow hands are welcome. "
                       "Settings has more ways to change how long they wait.", y + 4)


PAGES = [Words, Letters, Shop]
