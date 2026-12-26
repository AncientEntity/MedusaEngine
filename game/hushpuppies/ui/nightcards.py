"""The card before a night, and the one after."""
import math

from game.hushpuppies.assets import Art
from game.hushpuppies.constants import AMBER, CREAM, LIME, MIST, NIGHT, RED, SLATE, VIEW_W, NAVY
from game.hushpuppies.ui import text

MIDDLE = VIEW_W // 2


def Ease(age, start, length=0.3):
    return 1 - (1 - max(0.0, min(1.0, (age - start) / length))) ** 3


def Clock(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02}"


def DrawIntro(canvas, menu, scene):
    level = scene.level
    drop = round((1 - Ease(menu.age, 0.1)) * -30)
    top = 24 + drop
    text.Panel(canvas, (90, top, 300, 184), NIGHT, SLATE)
    label = "ENDLESS" if scene.isEndless else f"NIGHT {scene.index + 1}"
    text.Draw(canvas, label, (MIDDLE, top + 6), LIME, align=0.5)
    text.Draw(canvas, level.name, (MIDDLE, top + 17), AMBER, scale=2, align=0.5)
    text.Draw(canvas, level.tag, (MIDDLE, top + 41), CREAM, align=0.5)
    for i, (sprite, words) in enumerate(level.new):
        art = Art(sprite)
        shown = Ease(menu.age, 0.35 + i * 0.15)
        if shown > 0:
            y = top + 58 + i * 20
            x = 122 + round((1 - shown) * 14)
            canvas.blit(art, (x - art.get_width() // 2, y + 6 - art.get_height() // 2))
            text.Draw(canvas, words, (x + 16, y), MIST)

    y = top + 124
    canvas.fill(NAVY, (102, y - 4, 276, 1))
    if scene.isEndless:
        text.Draw(canvas, "Serve whatever they ask for, until it all goes wrong.", (MIDDLE, y + 14), CREAM, align=0.5)
        return
    text.Draw(canvas, "Tonight's orders", (MIDDLE, y), CREAM, align=0.5)
    dishes = level.orders
    x = MIDDLE - len(dishes) * 11
    for i, dish in enumerate(dishes):
        if Ease(menu.age, 0.8 + i * 0.1) > 0:
            canvas.blit(Art("dish_" + dish), (x + i * 22 + 3, y + 14))
    text.Draw(canvas, f"Dawn in {Clock(level.clock)}", (MIDDLE, y + 36), MIST, align=0.5)


REASONS = {"dawn": ("SUNRISE", "The household is up. So are you: up a tree."),
           "caught": ("THROWN OUT", "By the scruff, and without dessert.")}


TIPS = {"dawn": ["Lids are safe but slow. Take them off when nobody's near.",
                 "Fetch the next ingredient while the pan is busy.",
                 "A dog that's asleep can't stop you cooking lid off."],
        "caught": ["Shut a door behind you. Smell and sight both stop there.",
                   "Watch the nose bubble: that dog has smelled dinner.",
                   "Throw a hush puppy and he'll nap for half a minute.",
                   "Dogs tire of a chase. Break line of sight, then hide.",
                   "Never hide in a box with hot food. They can smell it."]}


def DrawResult(canvas, menu, scene):
    night, result = scene.night, scene.night.result
    text.Panel(canvas, (90, 26, 300, 160), NIGHT, AMBER if result["win"] else SLATE)
    if scene.isEndless:
        title, words = "LAST ORDERS", REASONS[result["reason"]][1]
    elif result["win"]:
        isLast = scene.index == 7
        title = "BON APPETIT!" if isLast else "ORDER UP!"
        words = "The whole alley is fed. You're a legend." if isLast else "The alley cats send their compliments."
    else:
        title, words = REASONS[result["reason"]]
    text.Draw(canvas, title, (MIDDLE, 34), AMBER if result["win"] or scene.isEndless else RED, scale=2, align=0.5)
    text.Draw(canvas, words, (MIDDLE, 58), CREAM, align=0.5)

    if result["win"]:
        labels = ["Served", "Not caught", "Under " + Clock(night.level.par)]
        earned = [True, night.caught == 0, result["time"] <= night.level.par]
        for i in range(3):
            shown = Ease(menu.age, 0.25 + i * 0.3, 0.25)
            x = MIDDLE - 80 + i * 80
            art = Art("ui_paw_big" if earned[i] and shown > 0 else "ui_paw_empty")
            lift = round(math.sin(shown * math.pi) * 7) if earned[i] else 0
            canvas.blit(art, (x - art.get_width() // 2, 76 - lift))
            text.Draw(canvas, labels[i], (x, 100), LIME if earned[i] else SLATE, align=0.5)
        lines = [("Time", Clock(result["time"])), ("Dogs hushed", str(night.naps)),
                 ("Chases", str(night.chases) if night.chases else "none!")]
    else:
        lines = [("Dishes served", str(night.served)), ("Dogs hushed", str(night.naps)), ("Chases", str(night.chases))]
        if not scene.isEndless:
            lines[0] = ("Dishes served", f"{night.served} of {len(night.level.orders)}")
    y = 118 if result["win"] else 84
    for i, (label, value) in enumerate(lines):
        text.Draw(canvas, label, (150, y + i * 13), MIST)
        text.Draw(canvas, value, (330, y + i * 13), CREAM, align=1)
    y += 46
    if not result["win"]:
        tips = TIPS[result["reason"]]
        canvas.fill(NAVY, (110, 152, 260, 1))
        text.Draw(canvas, tips[int(night.elapsed) % len(tips)], (MIDDLE, 163), LIME, align=0.5)
    count = Ease(menu.age, 0.4, 0.9)
    text.Draw(canvas, "Score", (150, y), AMBER)
    text.Draw(canvas, str(int(result["score"] * count)), (330, y), AMBER, align=1)
    if result["best"] and count >= 1 and int(menu.age * 3) % 3:
        text.Draw(canvas, "New best!", (MIDDLE, y), LIME, align=0.5)
