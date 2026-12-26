"""Evidence pins in the street, and the player's hands on the wheel."""
import math

import pygame

from engine.ecs import Component, EntitySystem, Scene
from game.deadheat import pixelfont as pf
from game.deadheat.citymap import *
from game.deadheat.components.car import CarComponent
from game.deadheat.controls import Controls
from game.deadheat.driver import AngleDelta
from game.deadheat.palette import *
from game.deadheat.sound import Audio, SoundSystem
from game.deadheat.systems.driving import DRIFT_SLIP
from game.deadheat.systems.rendering import CanvasComponent, VIEW_H, VIEW_W
from game.deadheat.systems.traffic import TrafficComponent
from game.deadheat.systems.world import ORDER_BEACONS, ORDER_GLOW
from game.deadheat.ui import Icon

OPEN, TAKEN, BURNT = 0, 1, 2


class LeadComponent(Component):
    def __init__(self, clue, ride=None):
        super().__init__()
        self.clue = clue
        self.state = OPEN
        self.ride = ride          # CarComponent of the taxi carrying this witness
        self.talk = 0.0           # Seconds spent alongside it
        self.targeted = False     # The Cleaner is on the way


class PlayerComponent(Component):
    """The car the player drives."""
    def __init__(self):
        super().__init__()
        self.locked = False
        self.drift = 0.0


class PlayerSystem(EntitySystem):
    def __init__(self, clock):
        super().__init__([PlayerComponent])
        self.clock = clock
        self.effects = None

    def Update(self, currentScene : Scene):
        dt = self.clock.dt
        sound = currentScene.GetSystemByClass(SoundSystem)
        for player in currentScene.components[PlayerComponent]:
            car = player.parentEntity.GetComponent(CarComponent)
            if player.locked:
                car.throttle, car.steer, car.handbrake, car.boost = 0, 0, False, False
            else:
                car.throttle, car.steer = Controls.Throttle(), Controls.Steer()
                car.handbrake, car.boost = Controls.Drift(), Controls.Boost()
            if sound:
                sound.engine = car.Speed() / 330 if self.clock.dt > 0 else None if self.clock.stopped else sound.engine
                sound.throttle = 1.0 if car.throttle > 0 else 0.0
            if dt <= 0:
                continue
            was = car.boosting
            if car.slip > DRIFT_SLIP and car.forward > 90 and not car.air:
                player.drift += dt
                car.nerve = min(1, car.nerve + dt * 0.42)
            else:
                if player.drift > 0.55:
                    self.effects.Float(f"SLIDE {player.drift:.1f}s", *car.parentEntity.position)
                player.drift = 0
            if car.boost and car.nerve > 0.02 and not was and car.throttle > 0 and not getattr(player, "boostHeld", False):
                Audio.Play("boost", 0.7)
                self.effects.Shake(3)
            player.boostHeld = car.boost
            x, y = car.parentEntity.position
            if car.Speed() > 190:
                for t in currentScene.components.get(TrafficComponent, []):
                    ox, oy = t.parentEntity.position
                    if t.missed <= 0 and 20 < math.dist((x, y), (ox, oy)) < 40:
                        t.missed = 3
                        car.nerve = min(1, car.nerve + 0.14)
                        self.effects.Float("CLOSE!", (x + ox) / 2, (y + oy) / 2, CREAM)
                        Audio.Play("whoosh", 0.6)


class LeadSystem(EntitySystem):
    def __init__(self, clock):
        super().__init__([LeadComponent])
        self.clock = clock
        self.player = None
        self.onTaken = []  # func(lead)

    def OnEnable(self, currentScene : Scene):
        self.scene = currentScene
        currentScene.CreateEntity("Lead rings", [0, 0], [CanvasComponent(self.DrawRings, ORDER_GLOW)])
        currentScene.CreateEntity("Lead beacons", [0, 0], [CanvasComponent(self.DrawBeacons, ORDER_BEACONS)])

    def Open(self):
        return [lead for lead in self.scene.components.get(LeadComponent, []) if lead.state == OPEN]

    def Update(self, currentScene : Scene):
        dt = self.clock.dt
        for lead in currentScene.components[LeadComponent]:
            if lead.ride:
                lead.parentEntity.position[:] = lead.ride.parentEntity.position
            if lead.state != OPEN or dt <= 0 or not self.player:
                continue
            distance = math.dist(lead.parentEntity.position, self.player.parentEntity.position)
            if lead.ride:
                if distance < 84:
                    lead.talk += dt
                    if lead.talk > 1.3:
                        self._Take(lead)
                else:
                    lead.talk = max(0, lead.talk - dt * 0.4)
            elif distance < 46 and not self.player.air:
                self._Take(lead)

    def _Take(self, lead):
        lead.state = TAKEN
        for func in self.onTaken:
            func(lead)

    def DrawRings(self, target, camera):
        for lead in self.Open():
            x, y = lead.parentEntity.position
            x, y = x - camera[0], y - camera[1]
            if -120 < x < VIEW_W + 120 and -120 < y < VIEW_H + 120:
                pulse = self.clock.time * 1.4 % 1
                colour = (255, 84, 96) if lead.targeted else AMBER
                reach = 80 if lead.ride else 42
                pygame.draw.circle(target, colour, (x, y), reach, 2)
                pygame.draw.circle(target, colour, (x, y), int(8 + (reach - 8) * pulse), 1)
                if lead.ride and lead.talk > 0:
                    pygame.draw.arc(target, WHITE, (x - reach, y - reach, reach * 2, reach * 2), 1.57, 1.57 + math.tau * min(1, lead.talk / 1.3), 4)

    def DrawBeacons(self, target, camera):
        for lead in self.Open():
            x, y = lead.parentEntity.position
            x, y = round(x - camera[0]), round(y - camera[1])
            if -30 < x < VIEW_W + 30 and -30 < y < VIEW_H + 60:
                bob = int(math.sin(self.clock.time * 4 + x * 0.01) * 3)
                top = y - 58 + bob
                pygame.draw.polygon(target, INK, [(x - 6, top + 28), (x + 6, top + 28), (x, top + 38)])
                pygame.draw.rect(target, INK, (x - 16, top - 3, 32, 32), border_radius=3)
                pygame.draw.rect(target, (255, 160, 160) if lead.targeted else CREAM, (x - 14, top - 1, 28, 28), border_radius=2)
                target.blit(Icon(lead.clue.icon), (x - 12, top + 1))
                if lead.ride:
                    pf.Draw(target, "PULL ALONGSIDE", x, top - 14, CREAM, 1, "center", INK)
