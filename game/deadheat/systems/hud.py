import math

import pygame

from engine.ecs import EntitySystem, Scene
from game.deadheat import pixelfont as pf
from game.deadheat.citymap import *
from game.deadheat.components.car import CarComponent
from game.deadheat.palette import *
from game.deadheat.portraits import Portrait
from game.deadheat.systems.rendering import CanvasComponent, VIEW_H, VIEW_W
from game.deadheat.systems.traffic import CleanerComponent
from game.deadheat.systems.world import ORDER_BEACONS, ORDER_HUD, WorldArt
from game.deadheat.ui import Chip, KeyCap, Icon

MINI_W, MINI_H = 112, 84


class HudSystem(EntitySystem):
    """Reads the director and draws what the driver needs to know."""
    def __init__(self, clock, director):
        super().__init__()
        self.removeOnHeadless = True
        self.clock, self.director = clock, director

    def OnEnable(self, currentScene : Scene):
        self.scene = currentScene
        self.mini = pygame.transform.smoothscale(WorldArt.Get().map, (MINI_W, MINI_H))
        self.mini.fill((150, 150, 176), special_flags=pygame.BLEND_MULT)
        self.faces = {}
        currentScene.CreateEntity("Gates", [0, 0], [CanvasComponent(self.DrawGates, ORDER_BEACONS)])
        currentScene.CreateEntity("HUD", [0, 0], [CanvasComponent(self.Draw, ORDER_HUD)])

    # ---------------------------------------------------------------- in the world
    def DrawGates(self, target, camera):
        d = self.director
        t = self.clock.time
        for cleaner in self.scene.components.get(CleanerComponent, []) + ([d.runaway] if d.phase == "chase" and d.runaway else []):
            x, y = cleaner.parentEntity.position
            x, y = round(x - camera[0]), round(y - camera[1]) - 34 + int(math.sin(t * 8) * 2)
            if -20 < x < VIEW_W + 20 and -20 < y < VIEW_H + 20:
                pygame.draw.polygon(target, INK, [(x - 9, y - 9), (x + 9, y - 9), (x, y + 6)])
                pygame.draw.polygon(target, RED, [(x - 6, y - 7), (x + 6, y - 7), (x, y + 3)])
        if d.phase in ("countdown", "lap"):
            for i, node in enumerate(d.stops[d.stopIndex:]):
                x, y = NODES[node][0] - camera[0], NODES[node][1] - camera[1]
                if -90 < x < VIEW_W + 90 and -90 < y < VIEW_H + 90:
                    colour = AMBER if i == 0 else FOG
                    for j in range(16):
                        a = j / 16 * math.tau + t
                        pygame.draw.circle(target, colour if j % 2 else WHITE, (x + math.cos(a) * 58, y + math.sin(a) * 58), 4)
                    last = node == d.stops[-1] and d.stopIndex + i == len(d.stops) - 1
                    icon = Icon("skull" if last else "gun")
                    pygame.draw.rect(target, INK, (x - 17, y - 47 + math.sin(t * 5) * 3, 34, 34), border_radius=4)
                    pygame.draw.rect(target, RED if last else CYAN, (x - 15, y - 45 + math.sin(t * 5) * 3, 30, 30), border_radius=3)
                    target.blit(icon, (x - 12, y - 42 + math.sin(t * 5) * 3))
            for key in d.known:
                ends = SHORTCUTS[key]["path"]
                for px, py in (ends[0], ends[-1]):
                    x, y = px - camera[0], py - camera[1]
                    if -60 < x < VIEW_W + 60 and -40 < y < VIEW_H + 40:
                        pf.Draw(target, SHORTCUTS[key]["name"], int(x), int(y - 12), RED if int(t * 4) % 2 else CREAM, 1, "center", INK)

    # ---------------------------------------------------------------- on the glass
    def Draw(self, target, camera):
        d = self.director
        if d.phase in ("start", "over"):
            return
        self.Gauge(target)
        self.MiniMap(target)
        self.Suspects(target)
        self.Radio(target)
        t = self.clock.time
        if d.phase == "leads":
            self.Clock(target, d.leadClock, "LEADS GO COLD IN", d.leadClock < 12)
            left = len(d.OpenLeads())
            pf.Draw(target, f"{left} LEAD{'S' if left != 1 else ''} OPEN", 10, 10, CREAM, 1, shadow=INK)
            KeyCap(target, "TAB", 10, 26, "notebook / accuse")
            px, py = d.car.parentEntity.position
            near = sorted(d.OpenLeads(), key=lambda l: math.dist(l.parentEntity.position, (px, py)))
            for lead in near[:3] + [l for l in near[3:] if l.targeted]:  # All of them at once is clutter. The map has the rest.
                self.Arrow(target, camera, lead.parentEntity.position, lead.clue.icon, (255, 120, 120) if lead.targeted and int(t * 6) % 2 else CREAM)
            for cleaner in self.scene.components.get(CleanerComponent, []):
                if cleaner.target:
                    self.Arrow(target, camera, cleaner.parentEntity.position, None, RED)
        elif d.phase in ("countdown", "lap"):
            left = d.window - d.elapsed
            if left >= 0:
                self.Clock(target, left, "TIME OF DEATH IN", left < 5, True)
            else:
                self.Clock(target, -left, "TOO LATE BY", True, True)
            name = d.case.suspects[d.accused].name
            pf.Draw(target, f"{name}'S ALIBI", 10, 10, CREAM, 1, shadow=INK)
            stop = d.stops[min(d.stopIndex, len(d.stops) - 1)]
            pf.Draw(target, "GET TO " + PLACES[stop][0], 10, 23, AMBER, 1, shadow=INK)
            for key in d.known:
                self.Arrow(target, camera, SHORTCUTS[key]["icon"], None, RED, "CUT")
            self.Arrow(target, camera, NODES[stop], "skull" if d.stopIndex == len(d.stops) - 1 else "gun", AMBER, big=True)
            if d.phase == "countdown":
                n = math.ceil(d.countdown)
                part = d.countdown - math.floor(d.countdown)
                pf.Draw(target, str(n), 320, 128, AMBER, 8 if part > 0.8 else 7, "center", INK)
                pf.Draw(target, "HOLD THE THROTTLE", 320, 196, CREAM, 1, "center", INK)
            elif d.elapsed < 0.8:
                pf.Draw(target, "GO!", 320, 128, WHITE, 7, "center", INK)
        elif d.phase == "chase":
            self.Clock(target, d.leadClock, "SHE REACHES THE CITY LIMITS IN", d.leadClock < 10)
            pf.Draw(target, "RUN HER OFF THE ROAD", 10, 10, AMBER, 1, shadow=INK)
            for i in range(d.CHASE_HITS):
                pygame.draw.rect(target, INK, (9 + i * 15, 23, 13, 9))
                pygame.draw.rect(target, RED if i >= d.chaseHits else SLATE, (10 + i * 15, 24, 11, 7))
            if d.runaway:
                self.Arrow(target, camera, d.runaway.parentEntity.position, None, RED, "MABEL", big=True)

    def Clock(self, target, seconds, label, hot, tenths=False):
        colour = RED if hot else CREAM
        scale = 4 if hot and int(self.clock.time * 4) % 2 else 3
        text = f"{seconds:.1f}" if tenths else f"{int(seconds) // 60}:{int(seconds) % 60:02d}"
        pf.Draw(target, label, 320, 8, FOG if not hot else RED, 1, "center", INK)
        pf.Draw(target, text, 320, 20 - (scale - 3) * 3, colour, scale, "center", INK)

    def Gauge(self, target):
        car = self.director.car
        if not car:
            return
        x, y = 10, 334
        speed = int(car.Speed() * 0.38)
        pf.Draw(target, str(speed), x, y - 14, CREAM, 3, shadow=INK)
        pf.Draw(target, "MPH", x + pf.Width(str(speed), 3) + 5, y, FOG, 1, shadow=INK)
        width = 104
        pygame.draw.rect(target, INK, (x, y + 13, width + 4, 9))
        pygame.draw.rect(target, SLATE, (x + 2, y + 15, width, 5))
        fill = int(width * car.nerve)
        colour = WHITE if car.boosting else (CYAN if car.nerve < 0.98 else (AMBER if int(self.clock.time * 8) % 2 else WHITE))
        pygame.draw.rect(target, colour, (x + 2, y + 15, fill, 5))
        pf.Draw(target, "NERVE", x + width + 9, y + 14, colour if fill else FOG, 1, shadow=INK)
        if car.nerve > 0.3 and not car.boosting:
            KeyCap(target, "SHIFT", x + width + 44, y + 14)

    def MiniMap(self, target):
        d = self.director
        x, y = VIEW_W - MINI_W - 8, VIEW_H - MINI_H - 8
        pygame.draw.rect(target, INK, (x - 2, y - 2, MINI_W + 4, MINI_H + 4))
        target.blit(self.mini, (x, y))
        k = MINI_W / WORLD_W

        def Dot(pos, colour, size=2):
            px, py = x + pos[0] * k, y + pos[1] * k
            pygame.draw.circle(target, INK, (px, py), size + 1)
            pygame.draw.circle(target, colour, (px, py), size)

        for key in d.known:
            points = [(x + p[0] * k, y + p[1] * k) for p in SHORTCUTS[key]["path"]]
            pygame.draw.lines(target, RED, False, points, 2)
        if d.phase == "leads":
            for lead in d.OpenLeads():
                Dot(lead.parentEntity.position, (255, 100, 110) if lead.targeted and int(self.clock.time * 6) % 2 else AMBER)
            for cleaner in self.scene.components.get(CleanerComponent, []):
                Dot(cleaner.parentEntity.position, (20, 20, 20), 3)
        elif d.phase in ("countdown", "lap"):
            for i, node in enumerate(d.stops[d.stopIndex:]):
                Dot(NODES[node], AMBER if i == 0 else FOG, 3)
        elif d.phase == "chase" and d.runaway:
            Dot(d.runaway.parentEntity.position, RED, 3)
        car = d.car
        if car:
            px, py = car.parentEntity.position
            px, py = x + px * k, y + py * k
            h = car.heading
            pygame.draw.polygon(target, WHITE, [(px + math.cos(h + a) * r, py + math.sin(h + a) * r) for a, r in ((0, 6), (2.5, 4), (-2.5, 4))])

    def Suspects(self, target):
        d = self.director
        if d.phase != "leads":
            return
        count = len(d.case.suspects)
        for i, suspect in enumerate(d.case.suspects):
            if i not in self.faces:
                self.faces[i] = pygame.transform.scale(Portrait(suspect.face, suspect.colour), (24, 28))
            x = VIEW_W - 8 - (count - i) * 28
            pygame.draw.rect(target, INK, (x - 1, 7, 26, 30))
            target.blit(self.faces[i], (x, 8))
            if i in d.crossed:
                target.fill((90, 90, 110), (x, 8, 24, 28), special_flags=pygame.BLEND_MULT)
                pygame.draw.line(target, RED, (x, 8), (x + 23, 35), 2)
                pygame.draw.line(target, RED, (x + 23, 8), (x, 35), 2)

    def Radio(self, target):
        message = self.director.message
        if not message:
            return
        who, text, age = message
        lines = pf.Wrap(text, 250)
        height = max(36, len(lines) * 12 + 20)
        slide = int(max(0, 1 - age * 6) * 60)
        x, y = 216, VIEW_H - height - 8 + slide
        pygame.draw.rect(target, INK, (x, y, 300, height))
        pygame.draw.rect(target, SLATE, (x + 1, y + 1, 298, height - 2), 1)
        face = {"MABEL": ({"skin": 0, "hair": "white", "woman": True, "style": "curls", "headset": True, "coat": "plum"}, "GREY"),
                "LAPP": ({"skin": 2, "hair": "black", "woman": True, "style": "bob", "hat": "cloche", "coat": "navy"}, "YELLOW")}[who]
        if who not in self.faces:
            self.faces[who] = pygame.transform.scale(Portrait(*face), (24, 28))
        target.blit(self.faces[who], (x + 5, y + 4))
        pf.Draw(target, "MABEL, DISPATCH" if who == "MABEL" else "YOU", x + 36, y + 5, CYAN if who == "MABEL" else AMBER)
        letters = int(age * 60)
        for i, line in enumerate(lines):
            if letters > 0:
                pf.Draw(target, line[:letters], x + 36, y + 17 + i * 12, CREAM)
            letters -= len(line)

    def Arrow(self, target, camera, pos, icon, colour, label=None, big=False):
        """Points at something off screen from the edge of the view."""
        sx, sy = pos[0] - camera[0], pos[1] - camera[1]
        if 0 < sx < VIEW_W and 0 < sy < VIEW_H:
            return
        dx, dy = sx - VIEW_W / 2, sy - VIEW_H / 2
        low = (74 if self.director.message else 48) if dy > 0 else 72  # Clear of the radio and the clock
        k = min((VIEW_W / 2 - 24) / max(1, abs(dx)), (VIEW_H / 2 - low) / max(1, abs(dy)))
        x, y = VIEW_W / 2 + dx * k, VIEW_H / 2 + dy * k
        if x > VIEW_W - MINI_W - 28:
            y = min(y, VIEW_H - MINI_H - 48)
        a = math.atan2(dy, dx)
        r = 13 if big else 10
        pygame.draw.circle(target, INK, (x, y), r + 1)
        pygame.draw.circle(target, colour, (x, y), r)
        tip = r + 8
        points = [(x + math.cos(a) * tip, y + math.sin(a) * tip), (x + math.cos(a + 0.7) * r, y + math.sin(a + 0.7) * r), (x + math.cos(a - 0.7) * r, y + math.sin(a - 0.7) * r)]
        pygame.draw.polygon(target, colour, points)
        if icon:
            size = 18 if big else 14
            target.blit(Chip(icon, size), (x - size / 2, y - size / 2))
        elif label != "CUT":
            pf.Draw(target, "!", int(x) + 1, int(y) - 3, INK, 1, "center")
        else:
            pf.Draw(target, "x", int(x) + 1, int(y) - 4, CREAM, 1, "center")
        if label is None or big:
            pf.Draw(target, f"{int(math.hypot(dx, dy) / 10)}", int(x), int(y) + r + 3, colour, 1, "center", INK)
