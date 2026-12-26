# todo asset manager
# Instead of storing raw assets (ie pygame.Surfaces) in components it would be better to save a reference
# to an asset here, that gets grabbed whenever it needs to be rendered.
# The current implementation just has things like datatypes.sprites.Sprite holding the surface itself.
# A asset manager instance should be created on start and loaded into the engine instance.
# Basically anything that cant be serialized should be in here (pygame.Surfaces) as then we can implement
# a way to fully serialize any entity into bytes and back for saving/loading easily.
from engine.constants import NET_HOST
from engine.ecs import Scene
from engine.logging import Log, LOG_ERRORS
from engine.networking.networkstate import NetworkState


class AssetManager:
    def __init__(self):
        self.prefabs = {}


    # prefab_name is the path of a prefab file made with the editor, or the name of a prefab registered in code.
    def GetPrefab(self, prefab_name : str):
        if prefab_name not in self.prefabs and prefab_name.endswith(".prefab"):
            from engine.datatypes.scenefile import CreatePrefabEntity # Imported here as it imports this file.
            return lambda entity, currentScene : CreatePrefabEntity(prefab_name, entity, currentScene)
        return self.prefabs[prefab_name]

    def Instantiate(self, prefab_name : str, currentScene : Scene, position=[0,0]):
        entity = currentScene.CreateEntity("",position,[])
        entity.prefabName = prefab_name
        return self.GetPrefab(prefab_name)(entity, currentScene)
    def FactoryInstantiate(self, prefab_name : str):
        def _Instantiate(_currentScene : Scene):
            return self.Instantiate(prefab_name, _currentScene)
        return _Instantiate
    def FactoryNetInstantiate(self, prefab_name : str, caller = NET_HOST):
        def _NetInstantiate(_currentScene : Scene):
            if not NetworkState.identity & caller:
                return None

            return self.NetInstantiate(prefab_name, _currentScene)
        return _NetInstantiate
    def NetInstantiate(self, prefab_name : str, currentScene : Scene, networkId = None, ownerId = -1, position=[0,0]):
        if ownerId == -1:
            ownerId = NetworkState.clientId

        entity = currentScene.CreateNetworkEntity(prefab_name,position,[], ownerId, networkId)#, Engine._instance.clientId)
        entity.prefabName = prefab_name

        return self.GetPrefab(prefab_name)(entity, currentScene)

def DefinePrefab(prefabName): # todo add "serverInstantiateOnly" as an option...
    def decorator(func):
        if prefabName in assets.prefabs:
            Log(f"Trying to define already existing prefab: {prefabName}", LOG_ERRORS)

        assets.prefabs[prefabName] = func
        Log(f"DefinePrefab({prefabName})")

    return decorator




assets = AssetManager()