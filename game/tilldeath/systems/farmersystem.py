from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.tilldeath.assets import BONE_DARK, EARTH, EARTH_LIGHT, ORANGE, SCREEN_WIDTH, WHITE, YELLOW, Flipped, Frames, Scaled
from game.tilldeath.components.fieldcomponents import CarriedComponent, FarmerComponent
from game.tilldeath.entities import SafeDelete
from game.tilldeath.logic.movement import HEIGHT, STEP, StepBody
from game.tilldeath.save import save
from game.tilldeath.sound import audio
from game.tilldeath.systems.fieldsystem import PLAY

FRAMES = 12
IDLE, RUN, JUMP, FALL, ACT, DASH = 0, 2, 8, 9, 10, 11


class FarmerSystem(EntitySystem):
    """Turns intent into movement and farming, in fixed steps so that jumps are identical at any frame rate."""
    def __init__(self, field, controls):
        super().__init__([FarmerComponent, CarriedComponent])
        self.field = field
        self.controls = controls
        self._accumulator = 0.0
        self._held = None           # Presses made during a hit pause, kept for when it ends.

    def OnNewComponent(self, component):
        if isinstance(component, FarmerComponent):
            self.field.farmer = component

    def Update(self, currentScene : Scene):
        field, effects = self.field, currentScene.effects
        if field.paused:
            return
        for farmer in currentScene.components[FarmerComponent]:
            if field.state == PLAY and farmer.alive:
                if effects.stopped:
                    if not field.demo:
                        self._Remember(self.controls.Read())
                else:
                    self._Control(currentScene, farmer)
            self._Animate(farmer, 0 if effects.stopped else self.game.deltaTime)
        self._MoveCarried(currentScene, self.game.deltaTime)

    def _Remember(self, intent):
        if self._held:
            for name in ("jumpPressed", "act", "swap", "rest"):
                setattr(intent, name, getattr(intent, name) or getattr(self._held, name))
        self._held = intent

    def _Control(self, currentScene, farmer):
        field = self.field
        intent = self.controls.Read()
        if self._held:
            self._Remember(intent)
            self._held = None
        body = farmer.body

        if intent.swap:
            field.SwapSeed(farmer)
        if intent.act:
            self._Act(farmer, intent)
        if intent.rest and field.state == PLAY:
            field.Die(farmer, rested=True)
        if field.state != PLAY:
            return

        self._accumulator += self.game.deltaTime
        jumpPressed = intent.jumpPressed
        while self._accumulator >= STEP - 1e-6:
            self._accumulator -= STEP
            fall = body.vy
            events = StepBody(body, field.terrain, intent.move, jumpPressed, intent.jumpHeld, intent.down, field.lifeTime, field.glides)
            field.lifeTime += STEP
            jumpPressed = False
            if events:
                self._React(currentScene, farmer, events, fall)
            if "d" in events:
                field.Die(farmer)
                self._accumulator = 0.0
                return
        farmer.trail.append((body.x, body.y))
        del farmer.trail[:-90]
        if farmer.carrying and field.AtCart(body):
            field.Deliver(farmer)

    def _Act(self, farmer, intent):
        field, body = self.field, farmer.body
        farmer.actTime = 0.16
        ripe = field.RipeNear(body)
        if ripe:
            field.Pick(farmer, ripe)
            return
        empty = field.EmptyNear(body)
        if empty and field.Plant(farmer, empty):
            return
        growing = field.GrowingNear(body)
        if growing and intent.down:
            field.Uproot(growing)
        elif field.quotaMet and field.AtCart(body):
            audio.Play("bell")
            field.Win()
        elif growing:
            growing.wobble = 0.25
            audio.Play("deny", 0.8)
        else:
            audio.Play("move", 0.6)

    def _React(self, currentScene, farmer, events, fall):
        body, effects = farmer.body, currentScene.effects
        if "j" in events:
            audio.Play("jump")
            farmer.squash = -0.25
            effects.Burst(body.x, body.y, [BONE_DARK, EARTH_LIGHT], 6, 40, 120, 0.3, 2, up=5)
        if "l" in events:
            audio.Play("land", min(1.0, fall / 300))
            farmer.squash = min(0.35, fall / 800)
            effects.Burst(body.x, body.y, [BONE_DARK, EARTH_LIGHT], int(fall / 45), 45, 120, 0.3, 2, up=8)
            if body.platform is not None:
                self.field.plots[body.platform].wobble = 0.25
        if "b" in events:
            audio.Play("bounce")
            farmer.squash = -0.45
            effects.Shake(2)
            effects.Burst(body.x, body.y, [(255, 176, 184), (224, 113, 143), WHITE], 16, 90, 160, 0.5, 2, up=20)
            self.field.plots[body.platform].wobble = 0.3
        if "c" in events:
            audio.Play("crumble", 0.6)

    def _Animate(self, farmer, dt):
        body = farmer.body
        renderer = farmer.parentEntity.GetComponent(SpriteRenderer)
        renderer.enabled = farmer.alive
        if not farmer.alive:
            return
        farmer.animation += dt * (0.4 + abs(body.vx) / 128 * 0.9)
        farmer.actTime = max(0.0, farmer.actTime - dt)
        farmer.riseTime = max(0.0, farmer.riseTime - dt)
        farmer.squash -= farmer.squash * min(1.0, 11 * dt)

        frames = Frames(f"farmer_{save.data['hat']}", FRAMES)
        if body.dash > 0:
            index = DASH
        elif farmer.actTime > 0 and body.grounded:
            index = ACT
        elif not body.grounded:
            index = JUMP if body.vy < 0 else FALL
        elif abs(body.vx) > 14:
            index = RUN + int(farmer.animation * 10) % 6
        else:
            index = IDLE + int(farmer.animation * 4) % 2
        image = frames[index]
        if body.facing < 0:
            image = Flipped(image)
        squash = round(farmer.squash * 8) / 8
        if squash:
            image = Scaled(image, 1 + squash * 0.6, 1 - squash * 0.5)
        renderer.sprite = image
        position = farmer.parentEntity.position
        position[0] = body.x
        position[1] = body.y + 1 - image.get_height() / 2 + (farmer.riseTime / 0.28) ** 2 * 16

        effects = self.field._effects
        if body.dash > 0 and dt:
            effects.Burst(body.x, body.y - 6, [ORANGE, YELLOW, (216, 69, 63)], 3, 35, -40, 0.35, 3, spread=3)
        elif body.grounded and abs(body.vx) > 100 and dt:
            farmer.stepDust += dt
            if farmer.stepDust > 0.13:
                farmer.stepDust = 0.0
                effects.Burst(body.x - body.facing * 4, body.y - 1, [BONE_DARK, EARTH], 1, 18, 30, 0.3, 2, up=12)

    def _MoveCarried(self, currentScene, dt):
        farmer = self.field.farmer
        for carried in currentScene.components[CarriedComponent][:]:
            position = carried.parentEntity.position
            carried.age += dt
            if carried.goal:
                if carried.age < 0:
                    continue
                pull = min(1.0, dt * 14)
                position[0] += (carried.goal[0] - position[0]) * pull
                position[1] += (carried.goal[1] - position[1]) * pull
                if abs(carried.goal[0] - position[0]) + abs(carried.goal[1] - position[1]) < 4:
                    SafeDelete(currentScene, carried.parentEntity)
            elif carried.parentEntity in farmer.carrying and farmer.trail:
                order = farmer.carrying.index(carried.parentEntity)
                x, y = farmer.trail[max(0, len(farmer.trail) - 1 - 7 * (order + 1))]
                side = -farmer.body.facing * (9 + 9 * order) if farmer.body.grounded and abs(farmer.body.vx) < 10 else 0
                pull = min(1.0, dt * 18)
                position[0] += (max(6, min(SCREEN_WIDTH - 6, x + side)) - position[0]) * pull
                position[1] += (y - HEIGHT / 2 - 3 - position[1]) * pull
