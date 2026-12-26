"""The systems every scene shares: the game clock, mouse, renderer, buttons, screen effects and scene wipes."""
import math
import random

import pygame

from engine.components.rendering.renderercomponent import RendererComponent
from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import Component, EntitySystem, Scene
from engine.input import Input
from engine.systems.renderer import RenderingSystem
from game.deckhand import gfx
from game.deckhand.audio import Audio
from game.deckhand.constants import *


class Clock:
    """All gameplay uses Clock.dt, which stops for hit pauses and while paused. Clock.raw never stops."""
    dt = 0.0
    raw = 0.0
    time = 0.0          # Total of dt
    rawTime = 0.0
    paused = False
    _hitStop = 0.0

    @staticmethod
    def HitStop(seconds):
        Clock._hitStop = max(Clock._hitStop, seconds)

    @staticmethod
    def Reset():
        Clock.paused = False
        Clock._hitStop = 0

    @staticmethod
    def Tick(delta):
        Clock.raw = min(delta, 1 / 20)
        Clock.rawTime += Clock.raw
        if Clock.paused:
            Clock.dt = 0
        elif Clock._hitStop > 0:
            Clock._hitStop -= Clock.raw
            Clock.dt = 0
        else:
            Clock.dt = Clock.raw
        Clock.time += Clock.dt


class Mouse:
    """Mouse state in game pixels, with the press and release edges the engine's Input doesn't have."""
    x, y = 0.0, 0.0
    held = down = up = False
    rightDown = False
    moved = False
    _right = False
    _swallow = True     # A press carried over from the previous scene doesn't count.

    @staticmethod
    def Tick(display):
        w, h = display.get_size()
        px, py = pygame.mouse.get_pos()
        x, y = px * VIEW_W / w, py * VIEW_H / h
        Mouse.moved = abs(x - Mouse.x) + abs(y - Mouse.y) > .4
        Mouse.x, Mouse.y = x, y
        buttons = pygame.mouse.get_pressed()
        if Mouse._swallow:
            Mouse._swallow = buttons[0]
            held = False
        else:
            held = buttons[0]
        Mouse.down, Mouse.up, Mouse.held = held and not Mouse.held, Mouse.held and not held, held
        Mouse.rightDown, Mouse._right = buttons[2] and not Mouse._right, buttons[2]

    @staticmethod
    def Consume():
        """Stops this press from being used again until the button is let go."""
        Mouse.down = Mouse.held = False
        Mouse._swallow = True


class CoreSystem(EntitySystem):
    """First in every scene."""
    def __init__(self):
        super().__init__([])

    def OnEnable(self, currentScene):
        Clock.Reset()
        Mouse._swallow = True

    def Update(self, currentScene):
        Clock.Tick(self.game.deltaTime)
        if self.game.display:
            Mouse.Tick(self.game.display)
        Audio.Tick(Clock.raw)


# -------------------------------------------------------------------- drawing
class DrawComponent(RendererComponent):
    """Calls func(surface) in draw order. If world is True the surface moves with the camera shake."""
    def __init__(self, func, drawOrder):
        super().__init__()
        self.func = func
        self.drawOrder = drawOrder


class GameRenderer(RenderingSystem):
    """RenderingSystem that can also run DrawComponents, with world positions measured from the top left of the view."""
    def __init__(self):
        super().__init__()
        self.targetComponents = self.targetComponents + [DrawComponent]

    def CalculateRenderScale(self):
        self.overrideRenderScale = self.game.display.get_width() / VIEW_W
        super().CalculateRenderScale()

    def Update(self, currentScene : Scene):
        target = self._renderTarget
        sx, sy = Fx.ShakeOffset()
        self.cameraPosition = [VIEW_W / 2 + sx, VIEW_H / 2 + sy]
        for component in self._sortedDrawOrder:
            if not component.enabled:
                continue
            if isinstance(component, DrawComponent):
                component.func(target)
            elif isinstance(component, SpriteRenderer):
                self.RenderSpriteRenderer(component)
        pygame.transform.scale(target, self.game.display.get_size(), self.game.display)


# -------------------------------------------------------------------- effects
class Fx:
    """Particles, floating text and shake. Drawn by FxSystem."""
    particles = []
    floaters = []
    shake = 0.0
    flash = None        # [r, g, b, alpha]

    @staticmethod
    def Clear():
        Fx.particles, Fx.floaters, Fx.shake, Fx.flash = [], [], 0, None

    @staticmethod
    def Shake(amount):
        Fx.shake = max(Fx.shake, amount)

    @staticmethod
    def ShakeOffset():
        if Fx.shake < .3 or Clock.paused:
            return 0, 0
        return round(math.sin(Clock.rawTime * 71) * Fx.shake), round(math.cos(Clock.rawTime * 53) * Fx.shake * .7)

    @staticmethod
    def Flash(color, alpha=120):
        Fx.flash = [*color, alpha]

    @staticmethod
    def Particle(x, y, vx, vy, life, color, size=1, gravity=0, drag=0, ring=False, floor=None):
        if len(Fx.particles) < 500:
            Fx.particles.append([x, y, vx, vy, life, life, color, size, gravity, drag, ring, floor])

    @staticmethod
    def Burst(x, y, count, speed, colors, life=.5, size=2, gravity=160, up=0):
        for _ in range(count):
            a, s = random.uniform(0, 6.28), random.uniform(.25, 1) * speed
            Fx.Particle(x, y, math.cos(a) * s, math.sin(a) * s - up, random.uniform(.5, 1) * life,
                        random.choice(colors), random.choice((1, size)), gravity, .5)

    @staticmethod
    def Splash(x, power=1.0):
        for _ in range(int(14 * power)):
            Fx.Particle(x + random.uniform(-5, 5) * power, SURFACE_Y, random.uniform(-38, 38) * power, random.uniform(-120, -40) * power ** .5,
                        random.uniform(.4, .8), random.choice((CREAM, FOAM, AQUA)), random.choice((1, 2)), 260, 0, False, SURFACE_Y + 1)
        for i in range(int(4 * power)):
            Fx.Bubble(x + random.uniform(-8, 8), SURFACE_Y + random.uniform(6, 26))

    @staticmethod
    def Bubble(x, y, size=None):
        Fx.Particle(x, y, random.uniform(-4, 4), random.uniform(-34, -16), random.uniform(.5, 1.6), FOAM,
                    size or random.choice((1, 1, 2, 3)), 0, 0, True)

    @staticmethod
    def Float(text, x, y, color=CREAM, scale=1, life=.95, rise=26):
        Fx.floaters.append([text, x, y, color, scale, life, life, rise])


class FxSystem(EntitySystem):
    def __init__(self):
        super().__init__([])

    def OnEnable(self, currentScene):
        Fx.Clear()
        currentScene.CreateEntity("Fx", [0, 0], [DrawComponent(self.DrawParticles, ORDER_FX)])
        currentScene.CreateEntity("FxText", [0, 0], [DrawComponent(self.DrawFloaters, ORDER_TOP)])

    def Update(self, currentScene):
        dt = Clock.dt
        Fx.shake = max(0, Fx.shake - (Fx.shake * 7 + 1) * Clock.raw)
        for p in Fx.particles:
            p[4] -= dt
            p[3] += p[8] * dt
            if p[9]:
                p[2] -= p[2] * p[9] * dt * 4
                p[3] -= p[3] * p[9] * dt * 4
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            if p[11] is not None and p[1] > p[11] and p[3] > 0:
                p[4] = 0
            elif p[10] and p[1] < SURFACE_Y + 3:
                p[4] = 0
        Fx.particles = [p for p in Fx.particles if p[4] > 0]
        for f in Fx.floaters:
            f[5] -= dt
            f[2] -= f[7] * dt * max(0, f[5] / f[6])
        Fx.floaters = [f for f in Fx.floaters if f[5] > 0]
        if Fx.flash:
            Fx.flash[3] -= 520 * Clock.raw
            if Fx.flash[3] <= 0:
                Fx.flash = None

    def DrawParticles(self, target):
        sx, sy = Fx.ShakeOffset()
        for p in Fx.particles:
            x, y, size = int(p[0] - sx), int(p[1] - sy), p[7]
            if p[10]:
                if size <= 1:
                    target.fill(p[6], (x, y, 1, 1))
                else:
                    pygame.draw.circle(target, p[6], (x, y), size, 1)
            else:
                s = size if p[4] > p[5] * .35 else max(1, size - 1)
                target.fill(p[6], (x, y, s, s))

    def DrawFloaters(self, target):
        if Fx.flash:
            gfx.Shade(target, (0, 0, VIEW_W, VIEW_H), max(0, Fx.flash[3]), tuple(Fx.flash[:3]))
        for text, x, y, color, scale, life, full, rise in Fx.floaters:
            age = full - life
            pop = scale + 1 if age < .07 else scale
            half = gfx.TextWidth(text, pop) / 2 + 2
            gfx.Text(target, text, min(VIEW_W - half, max(half, x)), y - pop * 4, color, .5, pop, outline=INK)


# -------------------------------------------------------------------- buttons
class ButtonBase(Component):
    """A clickable box. draw(surface, button) replaces the usual look."""
    def __init__(self, rect, label, onClick, layer=LAYER_GAME, key=None, draw=None, color=TEAL, sound="click", tip=None):
        super().__init__()
        self.rect = pygame.Rect(rect)
        self.label = label          # Text, or a function returning it
        self.onClick = onClick
        self.layer = layer
        self.key = key
        self.draw = draw
        self.color = color
        self.sound = sound
        self.tip = tip
        self.disabled = False
        self.visible = True
        self.hover = 0.0
        self.focused = False
        self.press = 0.0


class ButtonSystem(EntitySystem):
    instance = None

    def __init__(self):
        super().__init__([ButtonBase])
        self.buttons = []
        self.focus = None
        self.keyboard = False

    def OnEnable(self, currentScene):
        ButtonSystem.instance = self
        self.scene = currentScene

    def OnNewComponent(self, component):
        self.buttons.append(component)

    def OnDeleteComponent(self, component):
        if component in self.buttons:
            self.buttons.remove(component)

    def Add(self, rect, label, onClick, **options):
        button = ButtonBase(rect, label, onClick, **options)
        order = (ORDER_PAUSE if button.layer >= LAYER_PAUSE else ORDER_BUTTON) + 1
        button.parentEntity = self.scene.CreateEntity("Button", [0, 0], [button, DrawComponent(lambda s: self.Draw(s, button), order)])
        return button

    def Remove(self, buttons):
        for button in buttons:
            button.visible = False
            if button._registered:
                self.scene.DeleteEntity(button.parentEntity)
            else:       # Added this very frame, which RemoveComponent can't undo.
                button.disabled = True
                button.layer = -99

    def Update(self, currentScene):
        if Wipe.busy:
            for b in self.buttons:
                b.focused = False
            return
        usable = [b for b in self.buttons if b.visible]
        top = max((b.layer for b in usable), default=0)
        usable = [b for b in usable if b.layer == top and not b.disabled]
        if Mouse.moved or Mouse.down:
            self.keyboard = False
        over = None
        for b in usable:
            if b.rect.collidepoint(Mouse.x, Mouse.y):
                over = b
        if not self.keyboard:
            self.focus = over
        # Arrow keys move between buttons, Enter presses. The fishing controls don't use these on layer 0.
        if usable and (top > 0 or getattr(currentScene, "keyboardMenus", False)):
            step = None
            for key, d in ((pygame.K_DOWN, (0, 1)), (pygame.K_UP, (0, -1)), (pygame.K_LEFT, (-1, 0)), (pygame.K_RIGHT, (1, 0))):
                if Input.KeyDown(key):
                    step = d
            if step:
                self.keyboard = True
                if self.focus not in usable:
                    self.focus = usable[0]
                else:
                    self.focus = self._Neighbour(usable, step) or self.focus
                Audio.Play("hover")
            if (Input.KeyDown(pygame.K_RETURN) or Input.KeyDown(pygame.K_KP_ENTER)) and self.focus in usable and self.keyboard:
                self.Click(self.focus)
                return
        for b in self.buttons:
            focused = b is self.focus and b in usable
            if focused and not b.focused and not self.keyboard:
                Audio.Play("hover")
            b.focused = focused
            b.hover += ((1 if focused else 0) - b.hover) * min(1, Clock.raw * 16)
            b.press = max(0, b.press - Clock.raw * 6)
        for b in usable:
            if b.key and Input.KeyDown(b.key):
                self.Click(b)
                return
        if Mouse.down and over:
            Mouse.Consume()
            self.Click(over)

    def _Neighbour(self, usable, step):
        cx, cy = self.focus.rect.center
        best, bestScore = None, 1e9
        for b in usable:
            dx, dy = b.rect.centerx - cx, b.rect.centery - cy
            along, across = dx * step[0] + dy * step[1], abs(dx * step[1]) + abs(dy * step[0])
            if along > 2 and along + across * 2.5 < bestScore:
                best, bestScore = b, along + across * 2.5
        return best

    def Click(self, button):
        button.press = 1
        if button.sound:
            Audio.Play(button.sound)
        button.onClick()

    def Draw(self, target, b):
        if not b.visible:
            return
        if b.draw:
            b.draw(target, b)
            return
        r = b.rect.move(0, round(b.press * 2 - b.hover))
        fill = SLATE if b.disabled else b.color
        gfx.Box(target, r, fill if b.hover < .5 else tuple(min(255, c + 28) for c in fill), YELLOW if b.focused else (GREY if b.disabled else CREAM))
        label = b.label() if callable(b.label) else b.label
        gfx.Text(target, label, r.centerx, r.centery - 3, GREY if b.disabled else CREAM, .5, shadow=INK)


# -------------------------------------------------------------------- scene changes
class Wipe:
    """A wave that rolls up over the screen, changes the scene, and rolls away."""
    busy = False
    t = 0.0             # 0..1 closing, 1..2 opening
    target = None

    @staticmethod
    def To(sceneClass):
        if not Wipe.busy:
            Wipe.busy, Wipe.t, Wipe.target = True, 0, sceneClass
            Audio.Play("wave", .7)


class WipeSystem(EntitySystem):
    def __init__(self):
        super().__init__([])

    def OnEnable(self, currentScene):
        currentScene.CreateEntity("Wipe", [0, 0], [DrawComponent(self.Draw, ORDER_WIPE)])

    def Update(self, currentScene):
        if Wipe.t >= 2 or (Wipe.t == 0 and not Wipe.target):
            Wipe.busy = False
            return
        before = Wipe.t
        Wipe.t += Clock.raw * (2.6 if before < 1 else 2.2)
        if before < 1 <= Wipe.t:
            Wipe.t = 1
            if Wipe.target:
                self.game.LoadScene(Wipe.target)
                Wipe.target = None
        elif before >= 1.45:
            Wipe.busy = False

    def Draw(self, target):
        if Wipe.t <= 0 or Wipe.t >= 2:
            return
        t = Wipe.t
        closing = t <= 1
        edge = VIEW_H * (1 - gfx.EaseOut(t)) if closing else VIEW_H * gfx.EaseOut(t - 1)
        for i, color in enumerate((FOAM, AQUA, TEAL, DEEP, NAVY)):
            pts = []
            for x in range(0, VIEW_W + 13, 12):
                wave = math.sin(x * .03 + Clock.rawTime * 6 + i) * 6 + math.sin(x * .011 + i * 2) * 5
                pts.append((x, edge + wave + i * 8 - 12 - (0 if not closing or t < 1 else 60)))
            if closing:
                pts += [(VIEW_W, VIEW_H + 60), (0, VIEW_H + 60)]
                pygame.draw.polygon(target, color, pts)
            elif i == 4:
                continue
            else:
                # Opening: the water drains downwards.
                pts = [(x, y) for x, y in pts] + [(VIEW_W, VIEW_H + 60), (0, VIEW_H + 60)]
                pygame.draw.polygon(target, color, pts)
        if not closing:
            pts = [(x, edge + 30 + math.sin(x * .03 + Clock.rawTime * 6) * 6) for x in range(0, VIEW_W + 13, 12)]
            pygame.draw.polygon(target, NAVY, pts + [(VIEW_W, VIEW_H + 60), (0, VIEW_H + 60)])


class GameScene(Scene):
    """Base for this game's scenes: shared systems around the scene's own, with the renderer last so it draws this frame."""
    keyboardMenus = False

    def __init__(self, name, systems):
        super().__init__()
        self.name = name
        self.systems = [CoreSystem(), ButtonSystem()] + systems + [FxSystem(), WipeSystem(), GameRenderer()]
