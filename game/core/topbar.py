"""The strip along the top of the shop and the foundry."""
from game.core.ghostart import Icon
from game.core.gfx import *
from game.data.shop import MAX_CANDLES

HEIGHT = 20


def Money(amount):
    return f"-${-amount}" if amount < 0 else f"${amount}"


def DrawTopBar(surface, run, middle):
    surface.fill(INK)
    pygame.draw.line(surface, WOOD_LIGHT, (0, HEIGHT - 1), (W, HEIGHT - 1))
    x = Text(surface, f"NIGHT {run.night}", 8, 6, GOLD)
    Text(surface, run.NightInfo().title, x + 8, 6, PAPER)
    Text(surface, middle, W // 2, 6, GHOST_MID, align=0.5)
    for i in range(MAX_CANDLES):
        surface.blit(Icon("candle" if i < run.candles else "candleout"), (W - 86 + i * 16, 0))
    Text(surface, Money(run.money), W - 98, 6, GOLD if run.money >= 0 else (236, 110, 90), align=1)
