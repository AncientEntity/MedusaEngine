"""Example for nettest.py: each client spawns an entity, then everyone checks what they can see."""
import os

from engine.constants import NET_HOST
from engine.datatypes.assetmanager import assets
from engine.ecs import Component, EntitySystem, Scene
from engine.networking.networkstate import NetworkState
from engine.networking.rpc import RPC
from engine.networking.variables.networkvarint import NetworkVarInt

ROLE = os.environ["MEDUSA_ROLE"]  # host, client1, client2, ...
CLIENTS = 2


def Check(name, passed):
    print(f"CHECK {'ok' if passed else 'FAIL'} {name}", flush=True)


class ScoreComponent(Component):
    def __init__(self):
        super().__init__()
        self.score = NetworkVarInt(0)


def CreateProbe(entity, currentScene):
    currentScene.AddComponents([ScoreComponent()], entity)
    return entity

assets.prefabs["probe"] = CreateProbe


class ScenarioSystem(EntitySystem):
    def __init__(self):
        super().__init__([ScoreComponent])
        self.time = 0
        self.done = set()
        self.greetings = []

    def OnEnable(self, currentScene):
        NetworkState.onConnectSuccess["scenario"] = lambda: self.Spawn(currentScene)

    def Spawn(self, currentScene):
        self.mine = assets.NetInstantiate("probe", currentScene, position=[50, 60])
        self.mine.GetComponent(ScoreComponent).score.Set(7)
        self.Greet(NetworkState.clientId)

    @RPC(serverAuthorityRequired=False, targetCallers=NET_HOST)
    def Greet(self, clientId):
        self.greetings.append(clientId)

    def Once(self, name, seconds):
        if self.time < seconds or name in self.done:
            return False
        self.done.add(name)
        return True

    def Update(self, currentScene):
        self.time += self.game.deltaTime
        # The server starts first, so give the clients time to arrive.
        if self.Once("check", 6):
            scores = currentScene.components[ScoreComponent]
            Check("sees every client's entity", len(scores) == CLIENTS)
            Check("scores replicated", all(score.score.Get() == 7 for score in scores))
            if ROLE == "host":
                Check("each greeting ran once", sorted(self.greetings) == list(range(CLIENTS)))


class ScenarioScene(Scene):
    def __init__(self):
        super().__init__()
        self.systems = [ScenarioSystem()]

startingScene = ScenarioScene
