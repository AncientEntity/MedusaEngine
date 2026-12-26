import math

from engine.components.rendering.spriterenderer import SpriteRenderer
from engine.ecs import EntitySystem, Scene
from game.assets import GetFrames
from game.components.stitchcomponents import PickupComponent
from game.constants import MAX_LIVES, PINK, SKY


class PickupSystem(EntitySystem):
    """Good dreams. Loop a fish for a life, or yarn for a much longer thread for a while."""
    def __init__(self):
        super().__init__([PickupComponent])
        self._scene = None

    def OnEnable(self, currentScene : Scene):
        self._scene = currentScene

    def Update(self, currentScene : Scene):
        currentScene.run.yarnTime = max(0, currentScene.run.yarnTime - currentScene.dt)
        for pickup in currentScene.components[PickupComponent][:]:
            pickup.timeLeft -= currentScene.dt
            if pickup.timeLeft <= 0:
                currentScene.fx.Burst(pickup.parentEntity.position, SKY, 6, 40)
                currentScene.DeleteEntity(pickup.parentEntity)
                continue
            renderer = pickup.parentEntity.GetComponent(SpriteRenderer)
            renderer.sprite = GetFrames(pickup.kind, 2)[int(pickup.timeLeft * 3) % 2]
            renderer.offset[1] = math.sin(pickup.timeLeft * 3) * 2
            renderer.enabled = pickup.timeLeft > 3 or int(pickup.timeLeft * 8) % 2 == 0

    def OnLooped(self, loopable, loop):
        scene, run = self._scene, self._scene.run
        kind = loopable.parentEntity.GetComponent(PickupComponent).kind
        position = loopable.parentEntity.position
        loop.touched = True
        if kind == "fish":
            run.lives = min(MAX_LIVES, run.lives + 1)
            scene.fx.Popup((position[0], position[1] - 8), "+1 LIFE", PINK)
        else:
            run.yarnTime = 9
            scene.fx.Popup((position[0], position[1] - 8), "MORE THREAD", PINK)
        scene.sound.Play("heal")
        scene.fx.Ring(position, PINK, 26)
        scene.fx.Ghost(GetFrames(kind, 2)[0], position, loop.center)
        scene.DeleteEntity(loopable.parentEntity)
