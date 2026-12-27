import math
import random

import pygame

from engine.ecs import EntitySystem, Scene
from game.jellylinks import ui
from game.jellylinks.assets import Frames, Image
from game.jellylinks.components.actorcomponent import ENEMY_KINDS, ActorComponent
from game.jellylinks.components.ballcomponent import BALL_LOST, BALL_REST, BALL_SUNK, BallComponent
from game.jellylinks.course.coursebaker import ANIMATION_FRAMES, BakedCourse, ToScreen
from game.jellylinks.save import save

THEME_ORDER = ("coral", "glacier", "ember")
HALF_SCREEN = (ui.SCREEN_SIZE[0] // 2, ui.SCREEN_SIZE[1] // 2)
CAMERA_SPEED = 4.5

# sheet, cell size, pixel of the cell that stands on the ground
ACTOR_SPRITES = {
    "hole": ("hole", (56, 64), (28, 46)), "portal": ("portal", (56, 40), (28, 24)), "pearl": ("pearl", (28, 32), (14, 24)),
    "bumper": ("bumper", (48, 48), (24, 34)), "coral": ("coral", (48, 60), (24, 48)), "switch": ("switch", (56, 40), (28, 24)),
    "gate": ("gate", (68, 60), (34, 42)),
}
ACTOR_SPRITES.update({kind: ("enemy_" + kind, (48, 48), (24, 36)) for kind in ENEMY_KINDS})


class Particle:
    __slots__ = ("effect", "x", "y", "z", "vx", "vy", "vz", "life", "maxLife", "gravity")


class CourseRenderSystem(EntitySystem):
    """Draws the course and everything on it onto the scene's canvas."""
    def __init__(self):
        super().__init__([BallComponent, ActorComponent])
        self.removeOnHeadless = True
        self.baked = None
        self.theme = "coral"
        self.camera = [0.0, 0.0]        # Screen space, before the canvas is centred
        self.cameraTarget = None        # A world position
        self.particles = []
        self.guide = []                 # World positions of the aiming dots
        self.aim = None                 # (angle, 0 to 1 pulse)
        self.shake = 0.0
        self.time = 0.0
        self.ballVisible = True
        self.ballScale = 1.0
        self.gateDrop = 0.0             # 0 up, 1 all the way down
        self.dim = 0

    def SetCourse(self, course, theme):
        self.theme = theme
        self.baked = BakedCourse(course, theme)

    def SnapCamera(self, position):
        self.cameraTarget = position
        self.camera = list(ToScreen(*position))

    def Shake(self, amount):
        if save.settings["shake"]:
            self.shake = max(self.shake, amount)

    def Burst(self, effect, position, count, speed=1.5, up=2.0, life=0.6, gravity=5.0, spread=0.1):
        for _ in range(count):
            particle = Particle()
            particle.effect = effect
            angle = random.uniform(0, math.tau)
            push = random.uniform(0.3, 1.0) * speed
            particle.x = position[0] + random.uniform(-spread, spread)
            particle.y = position[1] + random.uniform(-spread, spread)
            particle.z = position[2] + random.uniform(0, spread)
            particle.vx, particle.vy = math.cos(angle) * push, math.sin(angle) * push
            particle.vz = random.uniform(0.4, 1.0) * up
            particle.life = particle.maxLife = random.uniform(0.6, 1.0) * life
            particle.gravity = gravity
            self.particles.append(particle)

    # ---- Frame ----
    def Update(self, currentScene: Scene):
        if not self.baked:
            return
        deltaTime = self.game.deltaTime
        self.time += deltaTime
        canvas = currentScene.canvas.surface
        self._MoveCamera(deltaTime)
        shakeX = random.uniform(-1, 1) * self.shake
        shakeY = random.uniform(-1, 1) * self.shake
        self.shake = max(0.0, self.shake - deltaTime * 22)
        originX = round(HALF_SCREEN[0] - self.camera[0] + shakeX)
        originY = round(HALF_SCREEN[1] - self.camera[1] + shakeY)

        self._DrawBackground(canvas)
        left, top = originX - self.baked.offset[0], originY - self.baked.offset[1]
        canvas.blit(self.baked.surface, (left, top))
        frame = int(self.time * 7) % ANIMATION_FRAMES
        for piece in self.baked.animated:
            canvas.blit(piece.frames[frame], (piece.rect.x + left, piece.rect.y + top))

        self._DrawObjects(currentScene, canvas, originX, originY, left, top, frame)
        self._DrawGuide(canvas, originX, originY)
        self._DrawParticles(canvas, originX, originY, deltaTime)
        if self.dim:
            shade = pygame.Surface(canvas.get_size())
            shade.fill(ui.INK)
            shade.set_alpha(self.dim)
            canvas.blit(shade, (0, 0))

    def _MoveCamera(self, deltaTime):
        if self.cameraTarget is None:
            return
        targetX, targetY = ToScreen(*self.cameraTarget)
        amount = 1 - math.exp(-CAMERA_SPEED * deltaTime)
        self.camera[0] += (targetX - self.camera[0]) * amount
        self.camera[1] += (targetY - self.camera[1]) * amount

    def _DrawBackground(self, canvas):
        background = Image("background_" + self.theme)
        roomX, roomY = background.get_width() - canvas.get_width(), background.get_height() - canvas.get_height()
        x = min(roomX, max(0, roomX / 2 + self.camera[0] * 0.1))
        y = min(roomY, max(0, roomY / 2 + (self.camera[1] - 120) * 0.1))
        canvas.blit(background, (-round(x), -round(y)))
        # Bubbles, or embers near the vents
        for i in range(22):
            speed = 9 + i * 7 % 17
            bubbleY = 380 - (self.time * speed + i * 97) % 400
            bubbleX = (i * 149 + math.sin(self.time * 0.8 + i) * 10 - self.camera[0] * 0.12) % 660 - 10
            canvas.blit(ui.Effect("ember" if self.theme == "ember" and i % 3 == 0 else "bubble_small"), (round(bubbleX), round(bubbleY)))

    def _DrawObjects(self, currentScene, canvas, originX, originY, left, top, frame):
        objects = []
        animation = int(self.time * 8) % 6
        for actor in currentScene.components[ActorComponent]:
            if not actor.active:
                continue
            kind = actor.kind
            sheet, size, anchor = ACTOR_SPRITES[kind]
            frames = Frames(sheet, *size)
            raised = 0
            if kind == "gate":
                if self.gateDrop >= 1:
                    continue
                image = frames[THEME_ORDER.index(self.theme)]
                raised = -self.gateDrop * 24
                if raised:
                    image = image.subsurface((0, 0, size[0], max(1, int(size[1] - self.gateDrop * 22))))
            elif kind == "coral":
                image = frames[THEME_ORDER.index(self.theme)]
            elif kind == "bumper":
                image = frames[1 if self.time - actor.hitTime < 0.15 else 0]
            elif kind == "switch":
                image = frames[1 if self.baked.course.openGates else 0]
            elif kind == "portal":
                image = frames[(0 if actor.group == "1" else 6) + animation]
            else:
                image = frames[(animation + int(actor.homeX * 3)) % 6]
            if kind in ENEMY_KINDS and kind != "crab" and actor.facing < 0:
                image = pygame.transform.flip(image, True, False)
            # The hole's pool is flat, so the ball has to be drawn after it
            depth = actor.x + actor.y - (0.45 if kind in ("hole", "portal", "switch") else 0)
            if kind in ENEMY_KINDS or kind == "pearl":
                objects.append((depth - 0.5, Frames("shadow", 28, 16)[3 if kind != "pearl" else 1], (14, 8), (actor.x, actor.y, actor.z), 0, False))
            objects.append((depth, image, anchor, (actor.x, actor.y, actor.z), raised, False))

        for ball in currentScene.components[BallComponent]:
            if self.ballVisible:
                self._AddBall(ball, objects)

        objects.sort(key=lambda entry: entry[0])
        for depth, image, anchor, position, raised, isBall in objects:
            x, y = ToScreen(*position)
            drawX, drawY = round(x + originX - anchor[0]), round(y + originY - anchor[1] - raised)
            area = pygame.Rect(drawX, drawY, *image.get_size())
            if not area.colliderect(canvas.get_rect()):
                continue
            canvas.blit(image, (drawX, drawY))
            covered = False
            canvas.set_clip(area)
            for piece in self.baked.PiecesInFront(*position):
                rect = piece.rect.move(left, top)
                if rect.colliderect(area):
                    canvas.blit(piece.frames[frame] if piece.frames else piece.image, rect)
                    covered = True
            canvas.set_clip(None)
            if covered and isBall:
                ghost = image.copy()
                ghost.set_alpha(90)
                canvas.blit(ghost, (drawX, drawY))

    def _AddBall(self, ball, objects):
        course = self.baked.course
        ground = course.HeightAt(ball.x, ball.y)
        tile = course.TileAt(ball.x, ball.y)
        depth = ball.x + ball.y + (1.0 if tile and course.IsGateUp(tile) else 0)
        if ground > -10 and ball.state != BALL_SUNK and ball.z >= ground - 0.05:
            size = max(0, 3 - int((ball.z - ground) * 2))
            objects.append((depth - 0.4, Frames("shadow", 28, 16)[size], (14, 8), (ball.x, ball.y, ground), 0, False))
        skin = ball.power or "normal"
        heading = round(ball.heading / math.tau * 16) % 16
        if ball.state == BALL_REST:
            blink = self.time % 3.1 < 0.14
            image = Frames("bloop_idle_" + skin, 36, 36)[heading * 2 + (1 if blink else 0)]
            anchor = (18, 27)
        else:
            image = Frames("bloop_roll_" + skin, 32, 32)[heading * 8 + int(ball.rollAngle / math.tau * 8) % 8]
            anchor = (16, 16 + 9)
        if self.ballScale != 1.0:
            size = max(1, int(image.get_width() * self.ballScale))
            image = pygame.transform.scale(image, (size, size))
            anchor = (anchor[0] * self.ballScale, anchor[1] * self.ballScale)
        if ball.state == BALL_LOST and ball.lostReason != "fall":
            return
        objects.append((depth, image, anchor, (ball.x, ball.y, ball.z), 0, True))

    def _DrawGuide(self, canvas, originX, originY):
        for i, point in enumerate(self.guide):
            x, y = ToScreen(*point)
            x, y = round(x + originX), round(y + originY)
            ripple = (self.time * 9 - i * 0.6) % 6 < 1.4
            radius = 3 if ripple else 2
            pygame.draw.circle(canvas, ui.INK, (x, y), radius + 1)
            pygame.draw.circle(canvas, ui.GOLD if ripple else ui.CREAM, (x, y), radius)
        if self.guide:
            x, y = ToScreen(*self.guide[-1])
            x, y = round(x + originX), round(y + originY)
            wide = 9 + round(math.sin(self.time * 6))
            pygame.draw.ellipse(canvas, ui.INK, (x - wide - 1, y - wide // 2 - 1, wide * 2 + 2, wide + 2), 3)
            pygame.draw.ellipse(canvas, ui.GOLD, (x - wide, y - wide // 2, wide * 2, wide), 1)
        if self.aim:
            (ballX, ballY, ballZ), angle = self.aim
            tip = 0.95 + 0.06 * math.sin(self.time * 6)
            points = []
            for distance, across in ((tip, 0), (tip - 0.3, 0.2), (tip - 0.3, 0.08), (0.4, 0.06), (0.4, -0.06), (tip - 0.3, -0.08), (tip - 0.3, -0.2)):
                worldX = ballX + math.cos(angle) * distance - math.sin(angle) * across
                worldY = ballY + math.sin(angle) * distance + math.cos(angle) * across
                x, y = ToScreen(worldX, worldY, ballZ + 0.1)
                points.append((x + originX, y + originY))
            pygame.draw.polygon(canvas, ui.ORANGE, points)
            pygame.draw.polygon(canvas, ui.INK, points, 1)

    def _DrawParticles(self, canvas, originX, originY, deltaTime):
        for particle in self.particles[:]:
            particle.life -= deltaTime
            if particle.life <= 0:
                self.particles.remove(particle)
                continue
            particle.vz -= particle.gravity * deltaTime
            particle.x += particle.vx * deltaTime
            particle.y += particle.vy * deltaTime
            particle.z += particle.vz * deltaTime
            x, y = ToScreen(particle.x, particle.y, particle.z)
            image = ui.Effect(particle.effect)
            left = particle.life / particle.maxLife
            if left < 0.5:
                size = max(2, int(16 * left * 2))
                image = pygame.transform.scale(image, (size, size))
            ui.DrawCentered(canvas, image, (x + originX, y + originY))
