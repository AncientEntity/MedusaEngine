from engine.components.physicscomponent import PhysicsComponent
from engine.ecs import EntitySystem, Scene
from game.components.npccomponent import NPCComponent


class NPCSystem(EntitySystem):
    def __init__(self):
        super().__init__([NPCComponent])

    def Update(self, currentScene: Scene):
        for npc in currentScene.components[NPCComponent]:
            physics = npc.parentEntity.GetComponent(PhysicsComponent)
            if npc.speed > 0 and physics.IsTouchingDirection('right') or npc.speed < 0 and physics.IsTouchingDirection('left'):
                npc.speed = -npc.speed
            physics.Move((npc.speed * self.game.deltaTime, 0))
