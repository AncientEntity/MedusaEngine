import math

import pygame

from engine.ecs import EntitySystem, Scene
from game.jellylinks import controls, ui
from game.jellylinks.course.coursebaker import ToScreen
from game.jellylinks.course.physics import SHOTS
from game.jellylinks.save import PEARLS_FOR_LIFE, save, session
from game.jellylinks.systems.holesystem import AIM, GAMEOVER, HoleSystem, INTRO, MAX_ENERGY, POWER, POWER_NAMES, RESULT, ROLL

WIDTH, HEIGHT = ui.SCREEN_SIZE


class HudSystem(EntitySystem):
    """Draws the score, energy, power bar and messages over the course. Goes after the CourseRenderSystem."""
    def __init__(self):
        super().__init__([])
        self.removeOnHeadless = True
        self.time = 0.0

    def Update(self, currentScene: Scene):
        self.time += self.game.deltaTime
        play = currentScene.GetSystemByClass(HoleSystem)
        canvas = currentScene.canvas.surface
        if play.ball is None:
            return
        self._Popups(canvas, currentScene, play)
        if play.state in (RESULT, GAMEOVER):
            self._Result(canvas, play)
            return
        self._Corners(canvas, currentScene, play)
        if play.state == INTRO:
            self._Banner(canvas, currentScene, play)
        elif play.state in (AIM, POWER) and not play.paused:
            self._ShotPanel(canvas, play)
            if play.strokes == 0 and play.state == AIM and not play.messages:
                self._Tip(canvas, controls.NameKeys(currentScene.hole["tip"]))
        for text, color, timeLeft in play.messages:
            pop = max(0, timeLeft - 0.1)
            size = 2 if ui.TextWidth(text, 2) < WIDTH - 40 else 1
            ui.DrawText(canvas, text, (WIDTH // 2, 74 - min(6, round(pop * 6))), size, color)

    def _Corners(self, canvas, currentScene, play):
        name = currentScene.hole["name"]
        width = max(100, ui.TextWidth(name) + 22)
        canvas.blit(ui.Panel(width, 36, ui.PANEL_DARK), (6, 6))
        ui.DrawText(canvas, f"Hole {session.course + 1}-{session.hole + 1}   Par {currentScene.hole['par']}", (16, 11), 1, ui.GOLD, align="left")
        ui.DrawText(canvas, name, (16, 24), 1, ui.WHITE, align="left")

        canvas.blit(ui.Panel(66, 44, ui.PANEL_DARK), (WIDTH - 72, 6))
        ui.DrawText(canvas, "Strokes", (WIDTH - 39, 10), 1, ui.GOLD)
        ui.DrawText(canvas, str(play.strokes), (WIDTH - 39, 23), 2)

        canvas.blit(ui.Panel(112, 48, ui.PANEL_DARK), (6, HEIGHT - 54))
        for i in range(MAX_ENERGY):
            low = play.energy == 1 and i == 0 and self.time % 0.5 < 0.2
            canvas.blit(ui.Icon("bubble" if i < play.energy and not low else "bubble_empty"), (13 + i * 24, HEIGHT - 50))
        canvas.blit(ui.Icon("life"), (12, HEIGHT - 29))
        ui.DrawText(canvas, "x -" if session.practice else f"x {session.lives}", (35, HEIGHT - 24), 1, align="left")
        canvas.blit(ui.Icon("pearl"), (62, HEIGHT - 29))
        ui.DrawText(canvas, f"{session.pearls}/{PEARLS_FOR_LIFE}", (84, HEIGHT - 24), 1, align="left")

        power = play.ball.power
        if power:
            used = play.ball.powerUsed and play.state == ROLL
            canvas.blit(ui.Panel(104, 32, ui.SLOT if used else ui.PANEL), (WIDTH - 110, HEIGHT - 38))
            canvas.blit(ui.Icon(power), (WIDTH - 104, HEIGHT - 32))
            ui.DrawText(canvas, POWER_NAMES[power], (WIDTH - 80, HEIGHT - 33), 1, ui.GREY if used else ui.WHITE, align="left")
            ui.DrawText(canvas, "Used" if used else f"Key {controls.KeyName('power')}", (WIDTH - 80, HEIGHT - 21), 1, ui.GREY if used else ui.GOLD, align="left")

    def _ShotPanel(self, canvas, play):
        left, top = WIDTH // 2 - 112, HEIGHT - 54
        canvas.blit(ui.Panel(224, 48, ui.PANEL_DARK), (left, top))
        for i, (name, _, _) in enumerate(SHOTS):
            x = left + 7 + i * 26
            canvas.blit(ui.Panel(24, 24, ui.BUTTON_SELECTED if i == play.shot else ui.SLOT), (x, top + 6))
            canvas.blit(ui.Icon(f"shot{i}"), (x + 2, top + 8))
        ui.DrawText(canvas, SHOTS[play.shot][0], (left + 45, top + 33), 1, ui.GOLD)

        # The bar. It turns from cool to hot, with a mark every quarter
        barLeft, barTop, barWidth = left + 92, top + 9, 122
        pygame.draw.rect(canvas, ui.INK, (barLeft - 2, barTop - 2, barWidth + 4, 18), border_radius=4)
        filled = int(barWidth * play.barPower) if play.state == POWER else 0
        for x in range(barWidth):
            amount = x / barWidth
            color = (int(90 + 165 * amount), int(225 - 120 * amount), int(220 - 150 * amount))
            if x >= filled:
                color = tuple(value // 4 + 14 for value in color)
            pygame.draw.line(canvas, color, (barLeft + x, barTop), (barLeft + x, barTop + 13))
        for quarter in (1, 2, 3):
            x = barLeft + barWidth * quarter // 4
            pygame.draw.line(canvas, ui.CREAM, (x, barTop), (x, barTop + 3))
        if play.state == POWER:
            pygame.draw.rect(canvas, ui.WHITE, (barLeft + filled - 1, barTop - 3, 3, 20))
            text = "No spin"
            parts = []
            if play.curve:
                parts.append(f"{'Right' if play.curve > 0 else 'Left'} {abs(play.curve)}")
            if play.spin:
                parts.append(f"{'Top' if play.spin > 0 else 'Back'} {abs(play.spin)}")
            if parts:
                text = "Spin: " + ", ".join(parts)
            ui.DrawText(canvas, text, (barLeft + barWidth // 2, top + 33), 1, ui.AQUA if parts else ui.GREY)
        else:
            hint = "Arrows move the camera" if play.looking else f"{controls.KeyName('shoot')} to shoot"
            ui.DrawText(canvas, hint, (barLeft + barWidth // 2, top + 33), 1, ui.CREAM)

    def _Tip(self, canvas, tip):
        lines = ui.WrapText(tip, 330)
        width = max(ui.TextWidth(line) for line in lines) + 24
        height = len(lines) * 12 + 12
        x, y = WIDTH // 2 - width // 2, 46
        canvas.blit(ui.Panel(width, height, ui.CARD), (x, y))
        for i, line in enumerate(lines):
            ui.DrawText(canvas, line, (WIDTH // 2, y + 6 + i * 12), 1, ui.INK, None)

    def _Banner(self, canvas, currentScene, play):
        slide = min(1.0, play.stateTime / 0.35)
        if play.stateTime > 2.2:
            slide = max(0.0, 1 - (play.stateTime - 2.2) / 0.3)
        offset = round((1 - slide) ** 2 * -WIDTH)
        band = pygame.Surface((WIDTH, 78), pygame.SRCALPHA)
        band.fill((*ui.INK, 205))
        canvas.blit(band, (offset, 128))
        pygame.draw.rect(canvas, ui.GOLD, (offset, 128, WIDTH, 2))
        pygame.draw.rect(canvas, ui.GOLD, (offset, 204, WIDTH, 2))
        ui.DrawText(canvas, f"Hole {session.course + 1}-{session.hole + 1}", (WIDTH // 2 + offset, 134), 1, ui.GOLD)
        name = currentScene.hole["name"]
        size = 4 if ui.TextWidth(name, 4) < WIDTH - 40 else 2
        ui.DrawText(canvas, name, (WIDTH // 2 - offset, 146), size)
        ui.DrawText(canvas, f"Par {currentScene.hole['par']}", (WIDTH // 2 + offset, 188), 1, ui.AQUA)

    def _Popups(self, canvas, currentScene, play):
        view = play.view
        for text, color, position, timeLeft in play.popups:
            x, y = ToScreen(*position)
            ui.DrawText(canvas, text, (x - view.camera[0] + WIDTH // 2, y - view.camera[1] + HEIGHT // 2 - 40 - (1.1 - timeLeft) * 26), 1, color)

    def _Result(self, canvas, play):
        if play.state == GAMEOVER:
            canvas.blit(ui.Panel(340, 210, ui.PANEL_DARK), (WIDTH // 2 - 170, 62))
            ui.DrawText(canvas, "Game Over", (WIDTH // 2, 74), 4, ui.PINK)
            ui.DrawText(canvas, "Bloop is all out of lives.", (WIDTH // 2, 122), 1)
            return
        if not play.result:
            return
        result = play.result
        canvas.blit(ui.Panel(340, 236, ui.PANEL_DARK), (WIDTH // 2 - 170, 40))
        bounce = round(abs(math.sin(min(1.5, play.stateTime * 3))) * 6) if play.stateTime < 1 else 0
        good = result["strokes"] <= result["par"]
        size = 4 if ui.TextWidth(result["name"], 4) < 320 else 2
        ui.DrawText(canvas, result["name"], (WIDTH // 2, 52 - bounce), size, ui.GOLD if good else ui.WHITE)
        rows = [("Strokes", str(result["strokes"])), ("Par", str(result["par"])), ("Pearls found", str(play.pearlsHere)),
                ("Best", str(save.BestFor(session.course, session.hole)))]
        for i, (label, value) in enumerate(rows):
            y = 100 + i * 16
            ui.DrawText(canvas, label, (WIDTH // 2 - 100, y), 1, ui.GREY, align="left")
            ui.DrawText(canvas, value, (WIDTH // 2 + 100, y), 1, align="right")
        if good:
            for side in (-1, 1):
                ui.DrawCentered(canvas, ui.Icon("star"), (WIDTH // 2 + side * 145, 68 + 3 * math.sin(self.time * 4 + side)))
        if result["record"]:
            ui.DrawText(canvas, "New record!", (WIDTH // 2, 168), 1, ui.GREEN if self.time % 0.6 < 0.4 else ui.WHITE)
