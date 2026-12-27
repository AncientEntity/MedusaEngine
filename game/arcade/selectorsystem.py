import math

import pygame

from engine.ecs import Component, EntitySystem, Scene
from engine.input import Input
from engine.tools.platform import IsPlatformWeb
from game.arcade.catalog import ROOM_W
from game.arcade.launcher import OpenGame, ShowLoading
from game.arcade.save import Save
from game.arcade.settings import CABINET_H, CABINET_W, SCALE, VIEW_H, VIEW_W

ART = "game/arcade/art/"
AUDIO = "game/arcade/audio/"
CABINET = (CABINET_W, CABINET_H)
SCROLL_EDGE = 0.15       # The room scrolls while the mouse is in this much of the window, at either side.
SCROLL_SPEED = 560       # At the very edge. Slower further in.
SCREEN = pygame.Rect(6, 34, 72, 40)     # The hole in the cabinet. Clips are drawn into it at the window's resolution.
CLIP = (SCREEN.w * SCALE, SCREEN.h * SCALE)
CLIP_FPS = 10
OPEN_TIME, LAUNCH_TIME = 0.45, 0.65
WHITE, DIM, INK = (244, 236, 255), (150, 132, 184), (16, 12, 28)


class CabinetComponent(Component):
    def __init__(self, entry, index):
        super().__init__()
        self.entry = entry
        self.index = index
        self.focus = 0.0      # 0 to 1, eased towards 1 while selected
        self.image = None
        self.frames = []


class SelectorSystem(EntitySystem):
    def __init__(self):
        super().__init__([CabinetComponent])
        self.removeOnHeadless = True
        self.cabinets = []
        self.selected = 0
        self.time = 0.0
        self.launchTime = None    # Seconds since a game was chosen
        self.asking = False       # The "leave?" prompt is open
        self.camera = 0.0         # Left edge of the view
        self._scroll = 0.0        # Speed of the view, while the mouse is moving it
        self._usingMouse = False  # Otherwise the view follows the selected cabinet
        self._mouse = None
        self._mouseHeld = True    # A click that began in another game doesn't count here
        self._pressedOn = None
        self._texts = {}

    def OnEnable(self, currentScene : Scene):
        Save.Load()
        self.canvas = pygame.Surface((VIEW_W, VIEW_H)).convert()
        self.room = pygame.image.load(ART + "room.png").convert()
        self.font = pygame.font.Font(ART + "arcade.ttf", 10)
        self.shade = pygame.Surface(CLIP).convert()
        self.lines = pygame.Surface(CLIP, pygame.SRCALPHA)
        for y in range(0, CLIP[1], 3):
            self.lines.fill((0, 0, 0, 46), (0, y, CLIP[0], 1))
        # Darkens the carpet behind the text, which stays put while the room moves.
        self.plate = pygame.Surface((VIEW_W, VIEW_H - 198), pygame.SRCALPHA)
        for x in range(VIEW_W):
            strength = max(0.0, min(1.0, (VIEW_W / 2 - abs(x - VIEW_W / 2)) / 90))
            self.plate.fill((*INK, int(170 * strength)), (x, 0, 1, VIEW_H))
        self.black = pygame.Surface((VIEW_W, VIEW_H)).convert()
        self.sounds = {}
        if pygame.mixer.get_init():
            pygame.mixer.set_num_channels(8)
            pygame.mixer.set_reserved(1)
            for name, volume in (("music", 0.45), ("move", 0.5), ("coin", 0.6), ("start", 0.6)):
                self.sounds[name] = pygame.mixer.Sound(f"{AUDIO}{name}.ogg")
                self.sounds[name].set_volume(volume)
            # The engine's AudioSystem leaves a gap each time a sound loops.
            self.music = pygame.mixer.Channel(0)
            self.music.play(self.sounds["music"], loops=-1, fade_ms=500)
            self._ApplySound()

    def OnNewComponent(self, component : Component):
        entry = component.entry
        component.image = pygame.image.load(f"{ART}cabinet_{entry.key}.png").convert_alpha()
        strip = pygame.image.load(f"{ART}clip_{entry.key}.png").convert()
        component.frames = [strip.subsurface((0, y, *CLIP)) for y in range(0, strip.get_height(), CLIP[1])]
        self.cabinets.append(component)
        if entry.key == Save.lastGame:
            self.selected = component.index
            component.focus = 1.0
        self.camera = self._CameraTarget()

    # ---- Input ----

    def Update(self, currentScene : Scene):
        dt = self.game.deltaTime
        self.time += dt
        if self.launchTime is not None:
            self.launchTime += dt
            if self.launchTime >= LAUNCH_TIME:
                ShowLoading(self.game.display)
                self.launchTime = -1e9    # Only once: the scene is replaced next frame.
                OpenGame(self.game, self.cabinets[self.selected].entry.key)
                return
        elif self.asking:
            self._UpdatePrompt()
        else:
            self._UpdateMenu()
        self._MoveCamera(dt)
        for cabinet in self.cabinets:
            target = 1.0 if cabinet.index == self.selected else 0.0
            cabinet.focus += (target - cabinet.focus) * min(1, dt * 14)
        self._Draw()

    def _MoveCamera(self, dt):
        if self.asking or self.launchTime is not None:
            self._scroll = 0.0
        elif self._usingMouse:
            self._scroll += (self._EdgeSpeed() - self._scroll) * min(1, dt * 14)
            self.camera = max(0.0, min(ROOM_W - VIEW_W, self.camera + self._scroll * dt))
        else:
            self._scroll = 0.0
            self.camera += (self._CameraTarget() - self.camera) * min(1, dt * 7)

    def _EdgeSpeed(self):
        """0 unless the mouse is at the left or right of the window, so the view stays where it was left."""
        if self._mouseHeld or not pygame.mouse.get_focused():
            return 0.0
        edge = VIEW_W * SCROLL_EDGE
        x = self._mouse[0]
        depth = max(0.0, x - (VIEW_W - edge)) - max(0.0, edge - x)
        return max(-1.0, min(1.0, depth / edge)) * SCROLL_SPEED

    def _CameraTarget(self):
        """Puts the selected cabinet in the middle."""
        furthest = ROOM_W - VIEW_W
        chosen = next((c for c in self.cabinets if c.index == self.selected), None)
        middle = chosen.parentEntity.position[0] + CABINET[0] / 2 if chosen else VIEW_W / 2
        return max(0.0, min(furthest, middle - VIEW_W / 2))

    @staticmethod
    def _AnyKey(*keys):
        return any(Input.KeyDown(key) for key in keys)

    def _UpdateMenu(self):
        before = self.selected
        if self._AnyKey(pygame.K_LEFT, pygame.K_a):
            self._Select((self.selected - 1) % len(self.cabinets))
        elif self._AnyKey(pygame.K_RIGHT, pygame.K_d):
            self._Select((self.selected + 1) % len(self.cabinets))
        for cabinet in self.cabinets[:9]:
            if Input.KeyDown(pygame.K_1 + cabinet.index):
                self._Select(cabinet.index)
        if self.selected != before:
            self._usingMouse = False
        if Input.KeyDown(pygame.K_m):
            Save.sound = not Save.sound
            Save.Write()
            self._ApplySound()

        x, y = pygame.mouse.get_pos()
        x, y = x / SCALE, y / SCALE
        over = next((c for c in self.cabinets if self._OnScreen(c).collidepoint(x, y)), None)
        moved = self._mouse is not None and self._mouse != (x, y)
        self._mouse = (x, y)
        held = pygame.mouse.get_pressed()[0]
        if moved or held and not self._mouseHeld:
            self._usingMouse = True
        if over and self._usingMouse and not held:   # Also while the room slides past a still mouse
            self._Select(over.index)
        clicked = False
        if held and not self._mouseHeld:
            self._pressedOn = over
            if over:
                self._Select(over.index)
        elif self._mouseHeld and not held:    # On release, so the game doesn't start with the button down.
            clicked = over is not None and over is self._pressedOn
            self._pressedOn = None
        self._mouseHeld = held

        if clicked or self._AnyKey(pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self._Launch()
        elif Input.KeyDown(pygame.K_ESCAPE) and not IsPlatformWeb():
            self.asking = True
            self._Play("move")

    def _UpdatePrompt(self):
        self._mouseHeld = pygame.mouse.get_pressed()[0]
        if self._AnyKey(pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_y):
            self.game.Quit()
        elif self._AnyKey(pygame.K_ESCAPE, pygame.K_n):
            self.asking = False
            self._Play("move")

    def _Select(self, index):
        if index != self.selected:
            self.selected = index
            self._Play("move")

    def _Launch(self):
        self.launchTime = 0.0
        Save.lastGame = self.cabinets[self.selected].entry.key
        Save.Write()
        self._Play("coin")
        self._Play("start")
        if self.sounds:
            self.music.fadeout(int(LAUNCH_TIME * 900))

    def _Play(self, name):
        if name in self.sounds and Save.sound:
            self.sounds[name].play()

    def _ApplySound(self):
        if self.sounds:
            self.music.set_volume(1 if Save.sound else 0)

    # ---- Drawing ----

    def _OnScreen(self, cabinet):
        x, y = cabinet.parentEntity.position
        return pygame.Rect(x - round(self.camera), y, *CABINET)

    def _Text(self, text, color, scale=1):
        key = (text, color, scale)
        if key not in self._texts:
            image = self.font.render(text, False, color)
            shadow = self.font.render(text, False, INK)
            both = pygame.Surface((image.get_width() + 1, image.get_height() + 1), pygame.SRCALPHA)
            both.blit(shadow, (1, 1))
            both.blit(image, (0, 0))
            self._texts[key] = pygame.transform.scale(both, (both.get_width() * scale, both.get_height() * scale))
        return self._texts[key]

    def _Write(self, text, x, y, color, scale=1):
        """Centred on x."""
        image = self._Text(text, color, scale)
        self.canvas.blit(image, (round(x - image.get_width() / 2), y))

    def _Draw(self):
        chosen = self.cabinets[self.selected]
        launch = max(0.0, min(1.0, self.launchTime / LAUNCH_TIME)) if self.launchTime is not None else 0.0
        self.canvas.blit(self.room, (-round(self.camera), 0))
        self._DrawSign(chosen.entry.color)
        for cabinet in self.cabinets:
            self._DrawCabinet(cabinet)
        entry = chosen.entry
        self.canvas.blit(self.plate, (0, 198))
        self._Write(entry.title, VIEW_W / 2, 200, entry.color, 2)
        self._Write(entry.genres, VIEW_W / 2, 223, DIM)
        self._Write(entry.pitch, VIEW_W / 2, 235, WHITE)
        sound = "M sound on" if Save.sound else "M sound off"
        leave = "" if IsPlatformWeb() else "      Esc quit"
        self._Write(f"A/D choose      Enter or click to play      {sound}{leave}", VIEW_W / 2, 253, DIM)
        if self.asking:
            self._Fade(150)
            pygame.draw.rect(self.canvas, INK, (150, 104, 180, 54))
            pygame.draw.rect(self.canvas, entry.color, (150, 104, 180, 54), 1)
            self._Write("Leave the arcade?", VIEW_W / 2, 114, WHITE)
            self._Write("Enter leave      Esc stay", VIEW_W / 2, 135, DIM)
        opening = max(0.0, 1 - self.time / OPEN_TIME)
        darkness = max(opening, max(0.0, launch - 0.35) / 0.65)
        if darkness > 0:
            self._Fade(int(darkness * 255))

        display = self.game.display
        pygame.transform.scale(self.canvas, display.get_size(), display)
        if not self.asking:
            for cabinet in self.cabinets:
                self._DrawScreen(display, cabinet, darkness, launch)

    def _Fade(self, alpha):
        self.black.set_alpha(alpha)
        self.canvas.blit(self.black, (0, 0))

    def _DrawSign(self, glow):
        text, scale = "MEDUSA ARCADE", 3
        flicker = 0.75 if math.sin(self.time * 1.7) > 0.985 else 1.0
        y = 10
        halo = self._Text(text, tuple(int(c * 0.35 * flicker) for c in glow), scale)
        x = VIEW_W // 2 - halo.get_width() // 2
        for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            self.canvas.blit(halo, (x + ox, y + oy))
        self.canvas.blit(self._Text(text, tuple(int(c * flicker) for c in WHITE), scale), (x, y))
        # Her hair: snakes along the ends of the sign
        for side in (-1, 1):
            for i in range(3):
                start = pygame.Vector2(VIEW_W / 2 + side * (halo.get_width() / 2 + 6), y + 7 + i * 9)
                points = [(start.x + side * step * 3, start.y + math.sin(self.time * 3 + step * 0.8 + i * 2) * 2.5) for step in range(11 - abs(i - 1) * 3)]
                pygame.draw.lines(self.canvas, glow, False, points, 2)
                head = points[-1]
                pygame.draw.rect(self.canvas, glow, (head[0] - 2, head[1] - 2, 5, 4))
                self.canvas.set_at((int(head[0] + side), int(head[1] - 1)), INK)

    def _DrawCabinet(self, cabinet):
        x, y = self._OnScreen(cabinet).topleft
        entry, focus = cabinet.entry, cabinet.focus
        if focus > 0.05:     # Light spilling onto the wall and carpet
            for grow, strength in ((7, 0.12), (4, 0.2), (2, 0.55)):
                color = tuple(int(b + (c - b) * strength * focus) for c, b in zip(entry.color, (48, 28, 76)))
                pygame.draw.rect(self.canvas, color, (x - grow, y - grow, CABINET[0] + grow * 2, CABINET[1] + grow), border_radius=grow + 2)
            pygame.draw.ellipse(self.canvas, tuple(int(c * 0.35 * focus + 20) for c in entry.color), (x - 6, y + CABINET[1] - 4, CABINET[0] + 12, 9))
        self.canvas.blit(cabinet.image, (x, y))
        if focus < 0.95:
            self._ShadeCabinet(cabinet.image, x, y, int(105 * (1 - focus)))
        self._Write(entry.title, x + CABINET[0] / 2, y + 10, WHITE if focus > 0.5 else (190, 178, 214))

    def _ShadeCabinet(self, image, x, y, alpha):
        key = ("shade", id(image), alpha // 8)
        if key not in self._texts:
            shade = pygame.mask.from_surface(image).to_surface(setcolor=(*INK, alpha // 8 * 8), unsetcolor=(0, 0, 0, 0))
            self._texts[key] = shade
        self.canvas.blit(self._texts[key], (x, y))

    def _DrawScreen(self, display, cabinet, darkness, launch):
        x, y = self._OnScreen(cabinet).topleft
        position = ((x + SCREEN.x) * SCALE, (y + SCREEN.y) * SCALE)
        # Every clip plays, but the ones you aren't looking at are dim.
        frame = cabinet.frames[int(self.time * CLIP_FPS + cabinet.index * 7) % len(cabinet.frames)]
        display.blit(frame, position)
        display.blit(self.lines, position)
        dim = 1 - (1 - 0.38 * (1 - cabinet.focus)) * (1 - darkness)
        if launch > 0 and cabinet.index == self.selected and launch < 0.35:
            self.shade.fill((255, 255, 255))
            dim = abs(math.sin(launch * 27)) * 0.6
        else:
            self.shade.fill((0, 0, 0))
        if dim > 0.01:
            self.shade.set_alpha(int(dim * 255))
            display.blit(self.shade, position)
