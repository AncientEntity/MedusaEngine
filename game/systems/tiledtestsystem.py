import random

from engine.components.rendering.particlecomponent import ParticleEmitterComponent
from engine.datatypes.assetmanager import assets
from engine.ecs import EntitySystem, Scene, Component
from engine.tools.platform import IsPlatformWeb
from engine.tools.web import GetLocalStorage
from game.components.playercomponent import PlayerComponent


# Puts players and particles at random spawn points of the map, and spawns a skeleton when a player reaches the trigger.
class TiledTestSystem(EntitySystem):
    loadWebCookies = True

    def __init__(self):
        super().__init__([PlayerComponent])
        self._scene = None

    def OnEnable(self, currentScene : Scene):
        self._scene = currentScene
        for i in range(5):
            particle = assets.Instantiate("game/prefabs/particle.prefab", currentScene, position=self.GetSpawnPoint())
            color = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
            particle.GetComponent(ParticleEmitterComponent).sprite.SetColor(color)

        trigger = currentScene.GetTriggerByName("TEST TRIGGER")
        if trigger:
            trigger.onTriggerStart.append(self.SpawnEnemyAbovePlayer)

    def OnNewComponent(self, component : Component):
        component.parentEntity.position = self.GetSpawnPoint()
        if IsPlatformWeb() and TiledTestSystem.loadWebCookies:
            TiledTestSystem.loadWebCookies = False
            component.parentEntity.position = GetLocalStorage("me_tts_pos", component.parentEntity.position, "listfloat")

    def GetSpawnPoint(self):
        return self._scene.GetRandomTiledObjectByName("SPAWN")["position"][:]

    def SpawnEnemyAbovePlayer(self, trigger, other):
        if other.parentEntity.GetComponent(PlayerComponent):
            position = other.parentEntity.position
            assets.Instantiate("game/prefabs/skeleton.prefab", self._scene, position=[position[0], position[1] - 100])
