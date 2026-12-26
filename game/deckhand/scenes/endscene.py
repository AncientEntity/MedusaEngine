"""How the voyage went."""
import math
import random

import pygame

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem
from game.deckhand import gfx
from game.deckhand.audio import Audio
from game.deckhand.cards import SPECIES
from game.deckhand.constants import *
from game.deckhand.core import ButtonSystem, Clock, DrawComponent, Fx, GameScene, Wipe
from game.deckhand.run import CAPTAINS, Run
from game.deckhand.save import Save
from game.deckhand.systems.scenerysystem import ScenerySystem


class EndSystem(EntitySystem):
    def __init__(self):
        super().__init__([])
        self.age = 0.0
        self.shown = 0

    def OnEnable(self, currentScene):
        from game.deckhand.scenes.battlescene import Restart, ToMenu
        self.run = Run.current
        currentScene.CreateEntity("Results", [0, 0], [DrawComponent(self.Draw, ORDER_PANEL)])
        self.boat = SpriteRenderer(gfx.SpriteFrames(f"boat_{self.run.captain}", 4)[0], drawOrder=ORDER_BOAT if self.run.won else ORDER_FISH)
        self.boatEntity = currentScene.CreateEntity("Boat", [70, 74], [self.boat])
        add = ButtonSystem.instance.Add
        add((VIEW_W // 2 - 128, 240, 124, 21), "Sail again", Restart, key=pygame.K_r)
        add((VIEW_W // 2 + 4, 240, 124, 21), "Main menu", ToMenu, color=BLUE, key=pygame.K_ESCAPE)
        run = self.run
        minutes = int(run.time // 60)
        chain = run.bestChainNames
        self.rows = [
            ("Monsters beaten", f"{run.fight}/7"),
            ("Fish landed", str(run.landed)),
            ("Biggest feast", f"×{run.bestChain}"),
            ("Best turn", f"{run.bestTurn}" + "{dmg}"),
            ("Turns", str(run.turns)),
            ("Time", f"{minutes}:{int(run.time % 60):02d}"),
        ]
        self.chain = chain

    def Update(self, currentScene):
        self.age += Clock.dt
        won = self.run.won
        self.boat.sprite = gfx.SpriteFrames(f"boat_{self.run.captain}", 4)[int(Clock.time * 3) % 4]
        self.boatEntity.position[1] = 74 + math.sin(Clock.time * 1.9) * 1.6 if won else 128 + math.sin(Clock.time * .8) * 3 + min(60, self.age * 14)
        self.boatEntity.position[0] = 58
        rows = int(max(0, self.age - .7) / .22)
        if rows > self.shown and self.shown < len(self.rows):
            self.shown += 1
            Audio.Play("card", .7)
            if self.shown == len(self.rows):
                Audio.Play("tackle" if self.run.newBest else "land")
        if won and random.random() < Clock.dt * 6:
            Fx.Burst(random.uniform(40, 440), random.uniform(10, 70), 22, 90, (YELLOW, CORAL, CREAM, AQUA, PINK), .9, 2, 60)
        elif not won and random.random() < Clock.dt * 5:
            Fx.Bubble(random.uniform(30, 90), self.boatEntity.position[1])

    def Draw(self, target):
        run = self.run
        won = run.won
        gfx.Text(target, "Home with the catch!" if won else "Lost at sea", VIEW_W / 2 + 40, 14, YELLOW if won else CORAL, .5, 3 if won else 3, outline=INK)
        text = "The Leviathan sinks. The sea is yours." if won else f"{run.killer} took you to the bottom."
        gfx.Text(target, text, VIEW_W / 2 + 40, 42, CREAM, .5, outline=INK)
        x, y, w, h = 128, 58, 304, 172
        gfx.Box(target, (x, y, w, h), NAVY, CREAM)
        for i, (name, value) in enumerate(self.rows[:self.shown]):
            ry = y + 10 + i * 14
            gfx.Text(target, name, x + 12, ry, GREY)
            gfx.Text(target, value, x + 142, ry, CREAM, 1)
        pygame.draw.line(target, SLATE, (x + 156, y + 10), (x + 156, y + 92))
        cx = x + 230
        gfx.Text(target, "Biggest feast", cx, y + 10, GREY, .5)
        if self.chain:
            cy = y + 26
            for i, id in enumerate(self.chain[:5]):
                gfx.Text(target, ("" if i == 0 else "< ") + SPECIES[id].name, cx, cy + i * 12, FOAM if i < len(self.chain) - 1 else YELLOW, .5)
        if self.shown >= len(self.rows):
            score = run.Score()
            count = min(1, (self.age - .7 - .22 * len(self.rows)) * 1.4)
            gfx.Text(target, f"Score {int(score * max(0, count))}", x + w / 2, y + 102, YELLOW, .5, 2, shadow=INK)
            if count >= 1:
                best = "New best for this captain!" if run.newBest else f"Best: {Save.data['best'].get(run.captain, 0)}"
                gfx.Text(target, best, x + w / 2, y + 124, LIME if run.newBest else GREY, .5)
                if run.unlocked:
                    pulse = int(self.age * 3) % 2
                    gfx.Text(target, "Unlocked: " + ", ".join(run.unlocked), x + w / 2, y + 142, YELLOW if pulse else CREAM, .5)
                    gfx.Text(target, "Find it under Set sail.", x + w / 2, y + 155, GREY, .5)
                elif not won:
                    tips = ("Tip: huge fish need bait. Hook something small, then go deep.", "Tip: releasing weak fish makes every cast count.",
                            "Tip: keep a shield fish in the bucket for the big hits.", "Tip: shrimp add damage to whatever swallows them.")
                    for i, line in enumerate(gfx.Wrap(tips[run.turns % len(tips)], w - 20)):
                        gfx.Text(target, line, x + w / 2, y + 142 + i * 11, FOAM, .5)


class EndScene(GameScene):
    keyboardMenus = True

    def __init__(self):
        super().__init__("End", [ScenerySystem("dusk" if Run.current.won else Run.current.fightInfo["zone"]), EndSystem()])

    def Init(self):
        super().Init()
        Audio.mood = 0
        Audio.Music("end" if not Run.current.won else "menu")
