"""The bar along the top, announcements, and the first nights' coaching."""
import math

import pygame

from engine.ecs import EntitySystem, Scene
from game.hushpuppies.assets import Art
from game.hushpuppies.components.actors import DogComponent, ItemComponent
from game.hushpuppies.components.kitchen import StationComponent
from game.hushpuppies.constants import HUD_H, VIEW_H, VIEW_W, AMBER, CREAM, INK, LIME, MIST, NAVY, NIGHT, ORANGE, RED, SLATE, WINE
from game.hushpuppies.content.recipes import DISHES
from game.hushpuppies.systems.nightsystem import LAST_CALL
from game.hushpuppies.ui import text

TICKET_FILL = (250, 240, 214)
OX, OY = VIEW_W // 2, VIEW_H // 2


def TicketWidth(dish):
    return 25 + 11 * len(DISHES[dish].ingredients)


class HudSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.ticketX = {}       # Ticket -> where it's drawn, sliding towards where it should be
        self.lesson = 0
        self.lessonAge = 0.0

    def Update(self, currentScene : Scene):
        canvas = currentScene.hudCanvas
        canvas.fill((0, 0, 0, 0))
        canvas.fill(INK, (0, 0, VIEW_W, HUD_H))
        canvas.fill(NAVY, (0, HUD_H - 1, VIEW_W, 1))
        night = currentScene.night
        self.DrawLives(canvas, night)
        self.DrawTickets(currentScene, canvas, night)
        self.DrawClock(currentScene, canvas, night)
        if currentScene.announcement:
            words, age = currentScene.announcement
            drop = min(1.0, age / 0.2, (2.6 - age) / 0.2)
            width = text.Width(words) + 16
            y = round(HUD_H - 10 + 16 * max(0.0, drop))
            text.Panel(canvas, (OX - width // 2, y, width, 15), WINE, ORANGE)
            text.Draw(canvas, words, (OX, y + 3), CREAM, align=0.5)
        if not currentScene.isIntro and not night.isOver and not currentScene.isPaused:
            self.DrawLesson(currentScene, canvas)

    def DrawLives(self, canvas, night):
        total = night.level.lives
        shake = round(math.sin(night.lifeFlash * 40) * 2 * night.lifeFlash)
        if total > 3:
            canvas.blit(Art("ui_life"), (6 + shake, 8))
            text.Draw(canvas, f"x{night.lives}", (22 + shake, 10), RED if night.lifeFlash else CREAM)
            return
        for i in range(total):
            canvas.blit(Art("ui_life" if i < night.lives else "ui_life_gone"), (5 + i * 15 + shake, 8))

    def DrawTickets(self, currentScene, canvas, night):
        x = edge = 56
        held = currentScene.cat.item
        for ticket in night.tickets:
            width = TicketWidth(ticket.dish)
            at = self.ticketX.get(ticket, x + 60)
            at += (x - at) * min(1.0, currentScene.realDelta * 12)
            self.ticketX[ticket] = at
            y = 2
            if ticket.servedTimer is not None:
                y = 2 - round((0.7 - ticket.servedTimer) ** 2 * 80)
            else:
                x += width + 4
            left = round(at)
            edge = left + width
            isHeld = held is not None and held.isDish and held.name == ticket.dish
            pygame.draw.rect(canvas, AMBER if isHeld or ticket.servedTimer is not None else SLATE, (left - 1, y - 1, width + 2, 26),
                             border_radius=2)
            canvas.fill(TICKET_FILL, (left, y, width, 24))
            canvas.fill((222, 206, 178), (left, y + 22, width, 2))
            canvas.blit(Art("dish_" + ticket.dish), (left + 2, y + 4))
            text.Draw(canvas, ":", (left + 19, y + 7), INK)
            for i, key in enumerate(DISHES[ticket.dish].ingredients):
                canvas.blit(Art("mini_" + key.replace("*", "_cut")), (left + 23 + i * 11, y + (3 if key.endswith("*") else 6)))
                if key.endswith("*"):
                    canvas.blit(Art("ui_knife"), (left + 23 + i * 11, y + 14))
        waiting = len(night.queue)
        if waiting:
            text.Draw(canvas, f"+{waiting} more", (max(x, edge + 4) + 2, 10), MIST)
        for ticket in list(self.ticketX):
            if ticket not in night.tickets:
                del self.ticketX[ticket]

    def DrawClock(self, currentScene, canvas, night):
        width = 76
        x, y = VIEW_W - width - 8, 18
        limit = 180 if night.level.endless else night.level.clock
        done = 1 - min(1.0, night.clock / limit)
        isLate = night.clock <= LAST_CALL
        canvas.fill(NAVY, (x, y, width, 4))
        canvas.fill(ORANGE if isLate else SLATE, (x, y, round(width * done), 4))
        if not night.level.endless:     # The par marker
            par = x + round(width * min(1.0, night.level.par / limit))
            canvas.fill(LIME if night.elapsed <= night.level.par else MIST, (par, y - 2, 1, 8))
        head = Art("ui_sun" if isLate else "ui_moon")
        canvas.blit(head, (x + round(width * done) - 6, y - 4))
        seconds = math.ceil(night.clock)
        colour = LIME if night.clockFlash > 0 else RED if isLate and int(currentScene.time * 2) % 2 else CREAM
        text.Draw(canvas, f"{seconds // 60}:{seconds % 60:02}", (VIEW_W - 8, 3), colour, align=1)
        if night.level.endless:
            text.Draw(canvas, str(night.score), (x, 3), AMBER)
        else:
            text.Draw(canvas, "Dawn in", (x, 3), MIST)

    # ---- Coaching ----

    def Lesson(self, currentScene):
        """(number, words, where to point) for whatever a new player should do next."""
        night = currentScene.night
        cat = currentScene.cat
        stations = currentScene.components[StationComponent]
        dogs = currentScene.components[DogComponent]

        def First(kind, test=lambda s: True):
            return next((s for s in stations if s.kind == kind and test(s)), None)

        if currentScene.index == 0 and night.served == 0:
            stove = First("stove")
            loose = next((i for i in currentScene.components[ItemComponent]), None)
            if cat.item and cat.item.isDish:
                return 6, "Hot food smells. Run it to the hatch!", First("hatch")
            if stove.isBurnt:
                return 5, "Burnt! Scrub the pan and start again.", stove
            if stove.IsDone():
                return 4, "Done! Take it before it burns.", stove
            if any(dog.state in ("track", "eat") for dog in dogs) and stove.contents:
                return 7, "He smells dinner. Snatch it, or let him eat and nap.", stove
            if stove.contents and not stove.lid:
                return 3, "The green haze is smell, and dogs follow it. Try the lid.", stove
            if stove.contents:
                return 8, "Slower, but sneakier. Lid off when it's safe.", None
            if cat.item:
                return 2, "Put the fish on the stove.", stove
            if loose:
                return 9, "Pick it back up.", loose
            return 1, "WASD to sneak. Fetch a fish: press E at the crate.", First("crate")
        if currentScene.index == 0 and night.served == 1:
            return 10, "Two to go. Finish before the green mark for an extra paw.", None
        if currentScene.index == 1 and night.naps == 0:
            stove = First("stove")
            if cat.item and cat.item.isDish and cat.item.name == "hushpuppy":
                return 22, "Hush puppy! Press Q to throw it to the dog.", None
            if stove.contents == ["corn"]:
                return 21, "One bite, and he'll sleep for half a minute.", stove
            if night.served == 0:
                return 20, "He patrols tonight. Cornmeal makes hush puppies: bait!", First("crate", lambda s: s.ingredient == "corn")
        if currentScene.index == 2 and night.served == 0:
            board = First("board")
            if board.item and board.item.NeedsChop():
                return 31, "Hold E to chop. It's loud, so watch the dog.", board
            if cat.item and cat.item.NeedsChop():
                return 30, "Tomatoes need the chopping board first.", board
        if currentScene.index == 4 and not currentScene.fanOn and night.elapsed < 40:
            return 50, "The fan carries kitchen smells to the room next door.", First("fan")
        return 0, None, None

    def DrawLesson(self, currentScene, canvas):
        number, words, target = self.Lesson(currentScene)
        if number != self.lesson:
            self.lesson = number
            self.lessonAge = 0.0
        self.lessonAge += currentScene.realDelta
        if not words or (target is None and self.lessonAge > 7):
            return
        slide = 1 - (1 - min(1.0, self.lessonAge / 0.25)) ** 3
        width = text.Width(words) + 14
        y = round(VIEW_H - 17 * slide)
        text.Panel(canvas, (OX - width // 2, y, width, 15), NIGHT, LIME)
        text.Draw(canvas, words, (OX, y + 3), CREAM, align=0.5)
        if target:
            x, y = target.parentEntity.position
            bob = abs(math.sin(currentScene.time * 5)) * 4
            canvas.blit(Art("ui_arrow"), (x + OX - 5, y + OY - 32 - bob))
