import math

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.assets import GetFrames
from game.components.stitchcomponents import CatComponent
from game.constants import CORAL, CREAM, LAVENDER, PINK, SKY
from game.geometry import DirectionTo

TUCK_COOLDOWN = 6.0


class CatSystem(EntitySystem):
    def __init__(self):
        super().__init__([CatComponent])
        self._scene = None
        self.onHurt = None          # function(), once a hit has landed
        self.invincible = False
        self.forceAwake = False     # For the morning after

    def OnEnable(self, currentScene : Scene):
        self._scene = currentScene

    def GetCat(self):
        cats = self._scene.components[CatComponent]
        return cats[0] if cats else None

    def Update(self, currentScene : Scene):
        dt = currentScene.dt
        for cat in currentScene.components[CatComponent]:
            cat.tuckCooldown = max(0, cat.tuckCooldown - dt)
            cat.awakeTime = max(0, cat.awakeTime - dt)
            before = cat.breath
            cat.breath += dt
            awake = cat.awakeTime > 0 or self.forceAwake
            if not awake and int(before / 1.6) != int(cat.breath / 1.6):
                x, y = cat.parentEntity.position
                currentScene.fx.Popup((x - 14, y - 14), "Z", LAVENDER, 8, 1.3)

            sprite, blanket = cat.parentEntity.GetComponents(SpriteRenderer)
            frame = 2 if awake else int(cat.breath * 1.25) % 2
            sprite.sprite = GetFrames("cat", 3)[frame]
            sprite.offset = [math.sin(cat.breath * 70) * 1.5 if cat.awakeTime > 0 else 0, 0]
            blanket.enabled = cat.blankets > 0
            blanket.offset = [0, -(int(cat.breath * 1.25) % 2)]

    def OnLooped(self, loopable, loop):
        """Circling the cat tucks it in, which takes the next hit for it."""
        scene, cat = self._scene, loopable.parentEntity.GetComponent(CatComponent)
        x, y = cat.parentEntity.position
        if cat.blankets < scene.run.maxBlankets and cat.tuckCooldown <= 0:
            cat.blankets += 1
            cat.tuckCooldown = TUCK_COOLDOWN
            loop.touched = True
            scene.fx.Popup((x, y - 26), "TUCKED IN", SKY)
            scene.fx.Ring((x, y), SKY, 34)
            scene.sound.Play("tuck")
        elif cat.blankets:
            scene.fx.Popup((x, y - 26), "PURR", PINK)

    def Hurt(self, scene, damage, source):
        cat = self.GetCat()
        if not cat or self.invincible or cat.awakeTime > 0:     # One hit at a time, however many arrive together
            return
        position = cat.parentEntity.position
        for nightmare in scene.nightmares.GetNightmares():      # Hiss: everything close by gets a fright
            x, y, distance = DirectionTo(position, nightmare.parentEntity.position)
            if distance < 62 and not nightmare.isBoss and nightmare.kind != "drop":
                nightmare.push = [x * 190, y * 190]
        if cat.blankets > 0:
            cat.blankets -= 1
            cat.tuckCooldown = TUCK_COOLDOWN
            cat.awakeTime = 0.35
            scene.fx.Popup((position[0], position[1] - 26), "BLANKET GONE", SKY)
            scene.fx.Burst(position, SKY, 22, 100)
            scene.fx.Shake(3)
            scene.sound.Play("block")
            return
        scene.run.lives = max(0, scene.run.lives - damage)
        cat.awakeTime = 0.9
        scene.clock.Freeze(0.1)
        scene.fx.Shake(6)
        scene.fx.Burst(position, CORAL, 20, 110)
        scene.fx.Popup((position[0], position[1] - 26), f"-{damage} {'LIFE' if damage == 1 else 'LIVES'}", CORAL, 16)
        scene.fx.Ring(position, CREAM, 44)
        scene.sound.Play("hurt")
        if self.onHurt:
            self.onHurt()
