"""Health, nerve and flow at the top; the staff at the bottom. The top line is what they will play, the bottom line is yours."""
import math

import pygame

from engine.ecs import EntitySystem, Scene
from game.noisecomplaint import controls, pixelfont
from game.noisecomplaint.components.match import GRAB, HIGH, LOW, MatchComponent
from game.noisecomplaint.rhythm import conductor
from game.noisecomplaint.systems.effects import EffectsSystem
from game.noisecomplaint.systems.menusystem import Panel
from game.noisecomplaint.systems.rendering import CanvasComponent, ToView, VIEW_W

INK, CREAM, GOLD, DIM = (27, 18, 38), (250, 246, 236), (255, 214, 96), (150, 138, 176)
COLORS = {HIGH: (255, 110, 100), LOW: (110, 180, 255), GRAB: (255, 200, 70)}
STAFF = pygame.Rect(0, 221, VIEW_W, 49)
NOW_X, STEP = 112, 26           # Pixels per eighth note
THEM_Y, YOU_Y = 233, 256
GREEN = (120, 230, 160)


class HudSystem(EntitySystem):
    def __init__(self):
        super().__init__([MatchComponent])
        self.removeOnHeadless = True
        self.lastBeat = 0
        self.showRiffs = True

    def OnEnable(self, currentScene: Scene):
        self.scene = currentScene
        self.shade = pygame.Surface((VIEW_W, 270))
        self.shade.fill((16, 8, 30))
        currentScene.CreateEntity("Room life", [0, 0], [CanvasComponent(self.DrawRoom, -5)])
        currentScene.CreateEntity("Hud", [0, 0], [CanvasComponent(self.DrawHud, 100)])
        currentScene.CreateEntity("Staff", [0, 0], [CanvasComponent(self.DrawStaff, 101)])
        currentScene.CreateEntity("Waves", [0, 0], [CanvasComponent(self.DrawWaves, 50)])

    def Update(self, currentScene: Scene):
        match = currentScene.match
        beat = int(conductor.beat)
        if beat != self.lastBeat and conductor.playing and not match.paused:
            self.lastBeat = beat
            if beat % 2 == 0 and match.phase != "over":        # The noise itself drifts through the room
                currentScene.GetSystemByClass(EffectsSystem).Notes(self.SourceX(), 96, match.opponent.color)

    def SourceX(self):
        return {"gertrude": 45, "kevin": 212, "bill": 30, "vibrato": 4, "clock": 150, "pillow": -86}.get(self.scene.match.opponent.key, 0)

    # ---------------------------------------------------------------- The room
    def DrawRoom(self, target):
        match, pulse = self.scene.match, conductor.Pulse(2)
        cx, cy = ToView((0, 0))
        key = match.opponent.key
        if key == "kevin":
            for x in (-212, 212):
                for y, r in ((-42, 20), (22, 22)):
                    p = (round(cx + x), round(cy + y))
                    size = r + round(pulse * 3)
                    pygame.draw.circle(target, INK, p, size + 1)
                    pygame.draw.circle(target, (72, 64, 100), p, size)
                    pygame.draw.circle(target, (46, 40, 68), p, size - 4)
                    pygame.draw.circle(target, match.opponent.color if pulse > 0.5 else (100, 92, 136), p, 7 + round(pulse * 2))
        elif key == "gertrude":     # The radiogram, giving it everything
            w, h = 54, 36 + round(pulse * 3)
            r = pygame.Rect(0, 0, w, h)
            r.midbottom = (round(cx + 45), round(cy + 52))
            pygame.draw.rect(target, INK, r.inflate(2, 2), border_radius=6)
            pygame.draw.rect(target, (168, 100, 62), r, border_radius=5)
            pygame.draw.rect(target, (230, 196, 130), (r.x + 5, r.y + 6, 26, h - 14))
            for i in range(5):
                pygame.draw.line(target, (150, 104, 74), (r.x + 7, r.y + 9 + i * 4), (r.x + 28, r.y + 9 + i * 4))
            pygame.draw.circle(target, (250, 236, 190), (r.x + 42, r.y + 13), 6)
            a = conductor.beat * 1.3
            pygame.draw.line(target, INK, (r.x + 42, r.y + 13), (r.x + 42 + math.cos(a) * 4, r.y + 13 + math.sin(a) * 4))
            pygame.draw.circle(target, (110, 64, 48), (r.x + 42, r.y + 26), 3)
        if match.super:
            self.shade.set_alpha(150)
            target.blit(self.shade, (0, 0))
            for i in range(8):      # A spotlight made of temper
                a = i / 8 * math.tau + conductor.beat * 0.4
                x, y = ToView((self.scene.enemy.x, 20))
                points = [(x, y), (x + math.cos(a) * 420, y + math.sin(a) * 420), (x + math.cos(a + 0.35) * 420, y + math.sin(a + 0.35) * 420)]
                pygame.draw.polygon(target, (96, 30, 60), points)
        for fighter in (self.scene.player, self.scene.enemy):
            x, y = ToView((fighter.x, 72))
            w = 44 - fighter.height * 0.5
            shadow = pygame.Rect(0, 0, w, 7)
            shadow.center = (x, y + 1)
            pygame.draw.ellipse(target, (30, 18, 40), shadow)

    def DrawWaves(self, target):
        """Thrown attacks cross the room and arrive on their beat."""
        match, tick = self.scene.match, conductor.tick
        if match.phase != "fight":
            return
        for attack in match.attacks:
            if not attack.thrown or attack.result not in (None, "parry"):
                continue
            t = (tick - attack.tick + 1.6) / 1.6
            if attack.result == "parry":
                t = 1 - (tick - attack.tick) / 1.2      # Return to sender
            if not 0 < t <= 1.05:
                continue
            x0, x1 = self.scene.enemy.x - 24, self.scene.player.x + 8
            x, y = ToView((x0 + (x1 - x0) * t, 72 - (74 if attack.kind == HIGH else 14)))
            color = COLORS[attack.kind]
            r = 9 + round(conductor.Pulse(1) * 2)
            if match.opponent.key == "kevin":
                pygame.draw.circle(target, INK, (x, y), 11)
                pygame.draw.circle(target, (52, 48, 70), (x, y), 9)
                pygame.draw.circle(target, color, (x, y), 5)
                a = tick * 3
                pygame.draw.line(target, CREAM, (x + math.cos(a) * 6, y + math.sin(a) * 6), (x + math.cos(a) * 9, y + math.sin(a) * 9))
            else:
                for i in range(3):
                    box = pygame.Rect(0, 0, r * 1.2, r * 2.4 - i * 4)
                    box.center = (x + 6 + i * 7, y)
                    pygame.draw.arc(target, INK, box.inflate(4, 4), 1.7, 4.6, 5)
                    pygame.draw.arc(target, color, box, 1.7, 4.6, 3)

    # ---------------------------------------------------------------- Bars
    def DrawHud(self, target):
        match, player, enemy = self.scene.match, self.scene.player, self.scene.enemy
        for fighter, name, left in ((player, "WILMA NODD", True), (enemy, match.opponent.name, False)):
            width = 176
            x = 12 if left else VIEW_W - 12 - width
            pygame.draw.rect(target, INK, (x - 2, 8, width + 4, 14), border_radius=3)
            pygame.draw.rect(target, (84, 50, 84), (x, 10, width, 10))
            low = fighter.hp / fighter.maxHp < 0.28
            for value, color in ((fighter.shownHp, (255, 240, 220)), (fighter.hp, (240, 96, 90) if low and conductor.beat % 1 < 0.5 else (126, 214, 130) if left else match.opponent.color)):
                w = round(width * max(0, min(1, value / fighter.maxHp)))
                if w > 0:
                    bar = pygame.Rect(x + width - w if left else x, 10, w, 10)
                    pygame.draw.rect(target, color, bar)
                    pygame.draw.line(target, tuple(min(255, c + 40) for c in color), bar.topleft, (bar.right - 1, bar.y))
            pixelfont.Draw(target, name, x + 2 if left else x + width - 2, 25, CREAM, 1, 0 if left else 1, INK)
            if match.opponent.damage:
                for i in range(2):
                    px = x + width - 5 - i * 11 if left else x + 5 + i * 11
                    pygame.draw.circle(target, INK, (px, 29), 5)
                    pygame.draw.circle(target, GOLD if match.wins[0 if left else 1] > i else (84, 70, 104), (px, 29), 3)

        # Nerve
        x, y, width = 12, 37, 110
        pygame.draw.rect(target, INK, (x - 2, y - 2, width + 4, 9), border_radius=3)
        full = match.nerve >= 100
        color = (255, 214, 96) if full and conductor.beat % 1 < 0.5 else (240, 90, 120)
        pygame.draw.rect(target, (74, 40, 70), (x, y, width, 5))
        pygame.draw.rect(target, color, (x, y, round(width * match.nerve / 100), 5))
        pixelfont.Draw(target, f"{controls.KeyName('super')}: LAST NERVE!" if full else "NERVE", x + width + 6, y - 1, GOLD if full else DIM, 1, 0, INK)

        # The time, because it is always the first thing you look at
        clock = {"gertrude": "3:02", "kevin": "3:47", "bill": "4:31", "vibrato": "5:16", "clock": "7:0" + str(min(9, match.round * 5))}.get(match.opponent.key, "2:58")
        Panel(target, (VIEW_W // 2 - 23, 6, 46, 19))
        pixelfont.Draw(target, clock, VIEW_W // 2, 12, (255, 120, 100), 1, 0.5)
        if match.flow >= 2 and not match.scripted:
            hot = min(1, match.flow / 20)
            color = (255, int(240 - 100 * hot), int(200 - 140 * hot))
            pixelfont.Draw(target, f"{match.flow}", VIEW_W // 2, 31, color, 2, 0.5, INK, bold=True)
            pixelfont.Draw(target, f"FLOW X{match.multiplier:.2f}", VIEW_W // 2, 50, color, 1, 0.5, INK)

        if self.showRiffs:
            self.DrawRiffs(target, 12, 50)

    def DrawRiffs(self, target, x, y):
        """The move list, lighting up as a rhythm comes together."""
        match, history = self.scene.match, self.scene.hands.history
        if match.riffs and match.phase != "over":
            Panel(target, (x - 5, y - 5, 158, len(match.riffs) * 13 + 7), (36, 26, 54), (84, 66, 118), 170)
        for riff in match.riffs:
            done = 0
            for count in range(min(len(riff.steps), len(history)), 0, -1):
                tail = history[-count:]
                base = tail[0][0]
                if all((t - base, k) == s for (t, k), s in zip(tail, riff.steps)) and conductor.tick - tail[-1][0] < 3.2:
                    done = count
                    break
            step = 0
            for i, c in enumerate(riff.pattern):
                bx = x + i * 11
                if c == ".":
                    target.fill(INK, (bx + 2, y + 3, 5, 4))
                    target.fill(DIM, (bx + 3, y + 4, 3, 2))
                    continue
                lit = step < done
                step += 1
                color = GOLD if lit else (200, 190, 216) if c == "P" else (170, 150, 220)
                pygame.draw.rect(target, INK, (bx - 1, y - 1, 11, 11), border_radius=3)
                pygame.draw.rect(target, color, (bx, y, 9, 9), border_radius=2)
                pixelfont.Draw(target, controls.KeyName("punch" if c == "P" else "kick")[:1], bx + 5, y + 1, INK, 1, 0.5)
            pixelfont.Draw(target, riff.name, x + 82, y + 1, GOLD if done else DIM, 1, 0, INK)
            y += 13

    # ---------------------------------------------------------------- The staff
    def X(self, tick):
        return NOW_X + (tick - conductor.tick) * STEP

    def Icon(self, target, x, y, kind, thrown, size=9, faded=False):
        color = COLORS[kind]
        if faded:
            color = tuple(int(c * 0.45 + 30) for c in color)
        x, y = round(x), round(y)
        if thrown:
            pygame.draw.circle(target, INK, (x, y), size + 3)
            pygame.draw.circle(target, color, (x, y), size + 2, 1)
        pygame.draw.circle(target, INK, (x, y), size + 1)
        pygame.draw.circle(target, color, (x, y), size)
        if kind == GRAB:
            pixelfont.Draw(target, "!", x + 1, y - 3, INK, 1, 0.5, bold=True)
        else:       # Which way to go: under it or over it
            s = 1 if kind == HIGH else -1
            pygame.draw.polygon(target, INK, [(x - 5, y - s), (x + 5, y - s), (x, y + 5 * s)])
            pygame.draw.rect(target, INK, (x - 1, y - 5 if s > 0 else y, 3, 6))

    def Mark(self, target, x, y, kind, fill=None, edge=None, letter=True):
        x, y = round(x), round(y)
        box = pygame.Rect(x - 6, y - 6, 13, 13)
        radius = 6 if kind == "P" else 2
        pygame.draw.rect(target, INK, box.inflate(2, 2), border_radius=radius + 1)
        pygame.draw.rect(target, fill or (52, 40, 78), box, border_radius=radius)
        pygame.draw.rect(target, edge or CREAM, box, 1, border_radius=radius)
        if letter:
            pixelfont.Draw(target, controls.KeyName("punch" if kind == "P" else "kick")[:1], x + 1, y - 3, INK if fill else edge or CREAM, 1, 0.5)

    def DrawStaff(self, target):
        match, tick = self.scene.match, conductor.tick
        pulse = conductor.Pulse(3) if not match.paused else 0
        pygame.draw.rect(target, INK, STAFF)
        pygame.draw.rect(target, (40, 29, 60), STAFF.inflate(0, -4))
        pygame.draw.line(target, (96, 76, 138), STAFF.topleft, STAFF.topright)
        if match.phase == "over":
            return
        # Openings
        labels = []
        for opening in match.openings:
            x0, x1 = max(-2, self.X(opening.start - 0.5)), min(VIEW_W + 2, self.X(opening.end - 0.5))
            if x1 > 0 and x0 < VIEW_W and x1 > x0:
                area = pygame.Rect(round(x0), STAFF.y + 3, round(x1 - x0), STAFF.height - 6)
                pygame.draw.rect(target, (118, 92, 40) if opening.dizzy else (44, 88, 84), area)
                pygame.draw.rect(target, GOLD if opening.dizzy else GREEN, area, 1)
                label = "DIZZY! HIT HARD" if opening.dizzy else "YOUR TURN"
                if area.width > 40:
                    middle = max(area.x + 34, min((area.x + area.right) / 2, area.right - 34))
                    labels.append((label, middle, GOLD if opening.dizzy else GREEN))
        # Beats
        first = math.floor(tick - NOW_X / STEP)
        for t in range(first, first + 20):
            x = round(self.X(t))
            if t % conductor.ticksPerBar == 0:
                pygame.draw.line(target, (150, 126, 196), (x, STAFF.y + 3), (x, STAFF.bottom - 4), 1)
            elif t % 2 == 0:
                pygame.draw.line(target, (88, 70, 124), (x, STAFF.y + 6), (x, STAFF.bottom - 7), 1)
            else:
                target.fill((88, 70, 124), (x, YOU_Y - 1, 1, 3))
        pygame.draw.line(target, (88, 70, 124), (0, 245), (VIEW_W, 245))
        for label, x, color in labels:
            pixelfont.Draw(target, label, x, THEM_Y - 4, color, 1, 0.5, INK)
        # The now line
        pygame.draw.rect(target, (255, 244, 214) if pulse > 0.4 else (200, 180, 220), (NOW_X - 1, STAFF.y + 1, 3, STAFF.height - 2))
        for y in (THEM_Y, YOU_Y):
            pygame.draw.circle(target, CREAM, (NOW_X, y), round(10 + pulse * 3), 1)

        hands = self.scene.hands
        played = {round(t): (kind, grade) for t, kind, grade in hands.trail if grade != "miss"}
        if match.super:
            for i, note in enumerate(match.super.NOTES):
                x = self.X(match.super.start + note)
                if -20 < x < VIEW_W + 20:
                    hit = match.super.hits[i]
                    self.Mark(target, x, YOU_Y, "P", GOLD if hit else (150, 40, 70), GOLD)
                    pixelfont.Draw(target, match.super.WORDS[i], x, THEM_Y - 3, GOLD if i >= 5 else CREAM, 1, 0.5, INK)
        for opening in match.openings:
            for t, kind, _ in opening.ghosts:
                x = self.X(t)
                if x < VIEW_W + 10 and tick - t < 0.6 and t not in played:
                    self.Mark(target, x, YOU_Y, kind, None, GOLD if kind == "P" else (200, 170, 255))
        for t, kind, grade in hands.trail:
            x = self.X(t)
            if x < -10:
                continue
            if grade == "miss":
                pixelfont.Draw(target, "X", x, YOU_Y - 3, (200, 90, 100), 1, 0.5, INK)
            elif not match.super:
                self.Mark(target, x, YOU_Y, kind, GOLD if grade == "perfect" else GREEN, INK)
        if match.phase == "fight":
            for attack in sorted(match.attacks, key=lambda a: -a.tick):
                x = self.X(attack.tick)
                if not -14 < x < VIEW_W + 14 or attack.result == "cancelled":
                    continue
                answered = attack.result in ("parry", "dodge", "counter", "miss", "block")
                if attack.result and tick - attack.tick > 0.6:
                    pixelfont.Draw(target, "OK" if answered else "X", x, THEM_Y - 3, GREEN if answered else COLORS[HIGH], 1, 0.5, INK)
                    continue
                grow = 2 if 0 < attack.tick - tick < 0.35 else 0
                self.Icon(target, x, THEM_Y, attack.kind, attack.thrown, 8 + grow)
                if attack.tick - tick > -0.2:
                    key = {HIGH: "down", LOW: "up", GRAB: "punch"}[attack.kind]
                    name = controls.KeyName(key)
                    cap = pygame.Rect(0, 0, pixelfont.Width(name) + 7, 12)
                    cap.center = (round(x), YOU_Y)
                    pygame.draw.rect(target, COLORS[attack.kind], cap, border_radius=2)
                    pygame.draw.rect(target, INK, cap.inflate(-2, -2), border_radius=2)
                    pixelfont.Draw(target, name, x + 1, YOU_Y - 3, COLORS[attack.kind], 1, 0.5)
        pygame.draw.rect(target, INK, (0, STAFF.y + 2, 34, STAFF.height - 4))
        pygame.draw.line(target, (96, 76, 138), (34, STAFF.y + 2), (34, STAFF.bottom - 3))
        pixelfont.Draw(target, "THEM", 6, THEM_Y - 3, COLORS[HIGH], 1, 0, INK)
        pixelfont.Draw(target, "YOU", 6, YOU_Y - 3, GREEN, 1, 0, INK)
